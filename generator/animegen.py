#!/usr/bin/env python3
"""animegen: turns a scene spec (YAML) into keyframe instructions, Kling prompts, a shot list and checks.

It never generates images or video. It writes drafts that a person runs in Flow and Kling.

Commands:
  presets                         list presets and their signature device ids
  new season|episode|scene ID [--dir DIR]   start a spec from its template
  lint SPEC                       check a season, episode or scene spec (detected from its top key)
  build SPEC [--out DIR] [--stubs]
                                  season  -> season.md (arcs, plot points, setups, episode list)
                                  episode -> episode.md (beat sheet, scenes) and, with --stubs, scene spec stubs
                                  scene   -> plan.md and per-shot keyframe, Kling and settings files
  sheet OUT IMG[@x0,y0,x1,y1]...  reference sheet: panels on a black 16:9 canvas, no labels
  tuning SPEC                     show the settings in effect for a spec (defaults < project < spec)
  log SPEC --shot N [--beat B] --verdict rushed|ok|slow|failed [--issue X] [--note TEXT] [--clip PATH]
                                  record how a generation came out
  suggest [SPEC_OR_DIR] [--apply] propose timing changes from the results log
  new project NAME [--dir DIR]    start a project repo (anime-project.yaml, folders, CLAUDE.md)
  intro-sheet OUT --main IMG[@box] --new IMG[@box] [--new ...]
                                  hybrid sheet: the real start frame large on the left, newcomers on the right
  numbered-sheet OUT --panel IMG[@box] ... [--storyboard IMG[@box] ...]
                                  numbered sheet: designs along the bottom, storyboard frames large on top
  crop-watermark IN OUT           crop Kling's corner badges off a frame
  last-frame CLIP OUT [--crop]    extract the last frame of a clip (optionally watermark-cropped)
  contact-sheet CLIP OUT [--fps N]  grid of frames for review
  stitch EDL OUT [args...]        join clips from an edit list (see generator/stitch.py)
"""
import argparse, math, os, re, shutil, subprocess, sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("animegen needs PyYAML: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import tuning
RULES = tuning.DEFAULT_RULES


def shot_rule(shot, key):
    """A rule value with the shot's own tuning applied on top."""
    t = (shot.get("tuning") or {})
    if key == "tail" and "tail" in shot:
        return shot["tail"]
    if isinstance(RULES[key], dict):
        return {**RULES[key], **(t.get(key) or {})}
    return t.get(key, RULES[key])


def configure(spec_path):
    """Apply project and spec tuning, and project defaults; call before lint or build."""
    global RULES
    eff = tuning.effective(spec_path)
    RULES = eff.rules
    import story
    story.STORY = eff.story
    return eff
TPL = {p.stem: p.read_text() for p in (ROOT / "templates").glob("*.txt")}
KLING_CROP = (0.06, 0.0, 0.0, 0.084)  # left, top, right, bottom fractions covering Kling's badges


def load_presets():
    return {p.stem: yaml.safe_load(p.read_text()) for p in sorted((ROOT / "presets").glob("*.yaml"))}


PRESETS = load_presets()


# ---------------------------------------------------------------- spec helpers
class Spec:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.dir = self.path.parent
        d = yaml.safe_load(self.path.read_text())
        self.scene = {**tuning.project_defaults(self.path), **d.get("scene", {})}
        self.places = d.get("places", {})
        self.chars = d.get("characters", {})
        self.shots = d.get("shots", [])
        self.presets = self.scene.get("presets", {})

    def preset(self, role):
        key = self.presets.get(role) or self.presets.get("look")
        return PRESETS.get(key)

    def look(self):
        return self.preset("look")

    def direction(self, register):
        return self.preset(register)

    def char_names(self, keys):
        return [self.chars[k]["name"] for k in keys if k in self.chars]

    def resolve(self, p):
        return str((self.dir / p).resolve()) if p and not os.path.isabs(p) else p


def beats_with_times(shot):
    t, out = 0.0, []
    for b in shot.get("beats", []):
        d = float(b.get("dur", 0))
        out.append((t, t + d, b))
        t += d
    return out


def handle(shot):
    m = (shot.get("start") or {}).get("method")
    return shot_rule(shot, "sheet_handle") if m in ("sheet", "intro-sheet") else 0.0


def gen_seconds(shot):
    used = sum(float(b.get("dur", 0)) for b in shot.get("beats", []))
    extra = shot_rule(shot, "tail")
    return max(3, math.ceil(used + handle(shot) + extra))


def fmt_t(x):
    return f"{x:g}"


def beat_text(b):
    parts = []
    if b.get("action"):
        parts.append(b["action"].rstrip("."))
    for f in RULES["hit_fields"]:
        if b.get(f):
            parts.append(b[f].rstrip("."))
    txt = "; ".join(parts) + "."
    if b.get("camera"):
        txt += " " + b["camera"].rstrip(".") + "."
    return txt


def all_text(shot):
    """Every free-text field of a shot that ends up in a prompt."""
    bits = [shot.get(k, "") for k in ("scene", "first_frame", "optics", "physics", "audio", "lighting_effects")]
    a = shot.get("acting", {})
    bits += list(a.values()) if isinstance(a, dict) else [a]
    for b in shot.get("beats", []):
        bits += [str(v) for k, v in b.items() if k not in ("dur", "type")]
    return [str(x) for x in bits if x]


def keyframe_text(shot):
    k = shot.get("keyframe") or {}
    bits = [k.get(x, "") for x in ("framing", "staging", "layers", "change")]
    p = k.get("pose", {})
    bits += list(p.values()) if isinstance(p, dict) else [p]
    return [str(x) for x in bits if x]


# ---------------------------------------------------------------- lint
class Report:
    def __init__(self):
        self.items = []

    def err(self, where, msg):
        self.items.append(("ERROR", where, msg))

    def warn(self, where, msg):
        self.items.append(("WARN", where, msg))

    @property
    def errors(self):
        return [i for i in self.items if i[0] == "ERROR"]

    def text(self):
        if not self.items:
            return "All checks passed."
        return "\n".join(f"{lvl:5} {where}: {msg}" for lvl, where, msg in self.items)


def find_nulls(x, path=""):
    out = []
    if isinstance(x, dict):
        for k, v in x.items():
            out += [f"{path}.{k}"] if v is None else find_nulls(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out += find_nulls(v, f"{path}[{i}]")
    return out


def lint(spec):
    r = Report()
    nulls = find_nulls({"scene": spec.scene, "places": spec.places, "characters": spec.chars, "shots": spec.shots})
    for n in nulls:
        r.err("yaml", f"empty value at {n}: usually an unquoted comma inside {{...}}; quote the text")
    if nulls:
        return r
    sc = spec.scene
    for k in ("id", "title", "format", "presets", "sides"):
        if k not in sc:
            r.err("scene", f"missing '{k}'")
    for role in ("look", "quiet", "action"):
        key = spec.presets.get(role) or spec.presets.get("look")
        if key not in PRESETS:
            r.err("scene.presets", f"{role} preset '{key}' not found (have: {', '.join(PRESETS)})")
    if r.errors:
        return r
    for ck, c in spec.chars.items():
        for f in ("name", "short", "look"):
            if f not in c:
                r.err(f"character {ck}", f"missing '{f}'")
        if "acting" not in c and c.get("main", True):
            r.warn(f"character {ck}", "no acting profile (posture, moves, effort, emotion, never, arc)")
    used_total = 0.0
    first_hit = None
    prev = None
    for i, s in enumerate(spec.shots):
        w = f"shot {s.get('id', i + 1)}"
        for f in ("id", "job", "register", "place", "mode", "size", "angle", "in_frame", "start", "beats", "devices"):
            if f not in s:
                r.err(w, f"missing '{f}'")
        if s.get("job") and s["job"] not in RULES["shot_jobs"]:
            r.err(w, f"job '{s['job']}' is not one of {RULES['shot_jobs']}")
        if not s.get("purpose"):
            r.warn(w, "no 'purpose' sentence ('This shot exists to show ...')")
        reg = s.get("register")
        if reg not in ("quiet", "action"):
            r.err(w, "register must be quiet or action")
            continue
        if s.get("place") not in spec.places:
            r.err(w, f"place '{s.get('place')}' not in places")
        # devices
        dpre = spec.direction(reg)
        ids = {d["id"] for d in dpre[reg]["devices"]}
        devs = s.get("devices", [])
        bad = [d for d in devs if d not in ids]
        if bad:
            r.err(w, f"unknown {reg} devices for {dpre['id']}: {bad} (have: {sorted(ids)})")
        if len(devs) < RULES["min_devices_per_shot"]:
            r.err(w, f"needs at least {RULES['min_devices_per_shot']} signature devices from the {reg} register")
        # characters
        for k in s.get("in_frame", []) + s.get("enters", []):
            if k not in spec.chars:
                r.err(w, f"character '{k}' not defined")
        start = s.get("start") or {}
        method = start.get("method")
        if method not in RULES["start_methods"]:
            r.err(w, f"start.method '{method}' not one of {RULES['start_methods']}")
        mode = s.get("mode")
        mrule = RULES["modes"].get(mode)
        if not mrule:
            r.err(w, f"mode '{mode}' not one of {list(RULES['modes'])}")
            mrule = RULES["modes"]["other"]
        if s.get("enters") and mode == "kling-4.5-preview" and method != "intro-sheet":
            r.err(w, "characters enter in a 4.5 Preview shot: use start.method intro-sheet, a cut to their own keyframe, or Omni-Ref")
        if mrule["needs_start_frame"] and method == "none":
            r.err(w, f"{mode} needs a start frame")
        if method == "intro-sheet" and not start.get("newcomers"):
            r.err(w, "intro-sheet needs start.newcomers")
        if mode == "kling-omni-ref" and len(s.get("elements", [])) > mrule["elements"]:
            r.err(w, f"Omni-Ref takes at most {mrule['elements']} elements")
        # keyframe rules
        if method in ("fresh", "edit", "crop", "insert"):
            kf = s.get("keyframe") or {}
            if not kf:
                r.err(w, f"start.method {method} needs a 'keyframe' block")
            if method in ("fresh", "edit") and len(s.get("in_frame", [])) > RULES["keyframe"]["max_characters"]:
                r.err(w, f"keyframe has {len(s['in_frame'])} characters; max {RULES['keyframe']['max_characters']} with one dominant")
            kt = " ".join(keyframe_text(s)).lower()
            verbs = [v for v in RULES["keyframe_action_verbs"] if re.search(r"\b" + re.escape(v) + r"\b", kt)]
            if verbs:
                r.err(w, f"keyframe describes action ({', '.join(verbs)}); keyframes are static positioning shots")
            for b in RULES["banned_keyframe"]:
                if b["pattern"].startswith("\\bgrain") and spec.look().get("film_grain"):
                    continue
                if re.search(b["pattern"], kt, re.I):
                    r.err(w, f"keyframe uses '{b['pattern']}': {b['why']}")
            if method == "fresh" and kf and not kf.get("dominant"):
                r.warn(w, "keyframe has no 'dominant' character")
        # banned words
        txt = " ".join(all_text(s))
        for b in RULES["banned_everywhere"]:
            m = re.search(b["pattern"], txt, re.I)
            if m:
                if s.get("final_fade") and any(f in m.group(0).lower() for f in RULES["fade_words"]):
                    continue
                r.err(w, f"banned '{m.group(0)}': {b['why']}")
        # beats
        beats = s.get("beats", [])
        cams = []
        for j, b in enumerate(beats):
            bw = f"{w} beat {j + 1}"
            bt = b.get("type", "simple")
            if bt not in RULES["beat_minimums"]:
                r.err(bw, f"type '{bt}' not one of {list(RULES['beat_minimums'])}")
                continue
            d = float(b.get("dur", 0))
            mn = shot_rule(s, "beat_minimums")[bt]
            if d < mn:
                r.err(bw, f"{d:g}s is under the {mn:g}s minimum for a '{bt}' beat; the model will rush it")
            if bt in RULES["hit_types"]:
                miss = [f for f in RULES["hit_fields"] if not b.get(f)]
                if miss:
                    r.err(bw, f"a '{bt}' beat needs weight: missing {miss}")
            cam = b.get("camera", "")
            if not cam:
                r.err(bw, "no camera sentence")
            else:
                if not cam.startswith("The camera"):
                    r.warn(bw, "camera sentence should start 'The camera'")
                if len(cam.split()) > RULES["prompt"]["camera_sentence_max_words"]:
                    r.warn(bw, f"camera sentence over {RULES['prompt']['camera_sentence_max_words']} words")
                if cam in cams:
                    r.warn(bw, "same camera sentence as an earlier beat; vary the move")
                cams.append(cam)
            for q in re.findall(r'"([^"]+)"', " ".join(str(v) for v in b.values())):
                if len(q.split()) > RULES["prompt"]["dialogue_max_words"]:
                    r.warn(bw, f'dialogue "{q}" is long; 1-2 words hold best')
            if bt in RULES["hit_types"] and first_hit is None:
                first_hit = used_total + sum(float(x.get("dur", 0)) for x in beats[:j])
        used = sum(float(b.get("dur", 0)) for b in beats)
        used_total += used
        # duration
        g = gen_seconds(s)
        if g < mrule["min"] or g > mrule["max"]:
            r.err(w, f"{g}s is outside {mode}'s {mrule['min']}-{mrule['max']}s")
        if g > RULES["max_clip_seconds_recommended"]:
            r.warn(w, f"{g}s clip; colors drift past {RULES['max_clip_seconds_recommended']}s, consider splitting")
        # characters mentioned but absent
        present = s.get("in_frame", []) + s.get("enters", [])
        btxt = " ".join(" ".join(str(v) for v in b.values()) for b in beats)
        for ck, c in spec.chars.items():
            if ck not in present and re.search(r"\b" + re.escape(c["name"]) + r"\b", btxt):
                r.err(w, f"{c['name']} acts in the beats but isn't in in_frame or enters")
        # continuity
        if i < len(spec.shots) - 1:
            cut = s.get("cut_to_next") or {}
            if cut.get("reason") not in RULES["cut_reasons"]:
                r.err(w, f"cut_to_next.reason must be one of {RULES['cut_reasons']}")
            if not s.get("end_state"):
                r.warn(w, "no end_state; the next shot must start from it")
        else:
            if beats and beats[-1].get("type") != "hold":
                r.warn(w, "the last shot usually ends on a 'hold' beat (a face, a figure or a result)")
        if prev and prev.get("size") == s.get("size") and prev.get("angle") == s.get("angle"):
            r.warn(w, f"same size and angle as the shot before ({s.get('size')}, {s.get('angle')}); change size hard across cuts")
        # prompt length
        p = kling_prompt(spec, s)
        n = len(p)
        if n > RULES["prompt"]["max_chars"]:
            r.err(w, f"Kling prompt is {n} characters; max {RULES['prompt']['max_chars']}")
        elif n > RULES["prompt"]["warn_chars"]:
            r.warn(w, f"Kling prompt is {n} characters; under {RULES['prompt']['warn_chars']} follows best")
        prev = s
    fh = RULES["rhythm"]["first_hit_by"]
    if first_hit is not None and first_hit > fh:
        r.warn("rhythm", f"first hit lands at about {first_hit:.1f}s; aim for {fh:g}s or less")
    for f, why in (("goal", "what someone wants in this scene"), ("conflict", "what's in the way"),
                   ("turn", "the moment the scene changes direction"), ("outcome", "how it ends"),
                   ("hook", "what grabs the viewer in the first 1-3 seconds")):
        if not sc.get(f):
            r.warn("engagement", f"scene has no '{f}' ({why}); see fundamentals/scene-engagement.md")
    vs = sc.get("value_shift") or {}
    if not vs:
        r.warn("engagement", "scene has no value_shift {from, to}")
    elif vs.get("from") == vs.get("to"):
        r.err("engagement", "value_shift starts and ends in the same place: the scene changes nothing")
    if spec.shots:
        s0 = spec.shots[0]
        b0 = (s0.get("beats") or [{}])[0]
        if s0.get("job") in ("establish", "pillow") and float(b0.get("dur", 0)) > 3 and sc.get("position", "") != "quiet-open":
            r.warn("engagement", "the scene opens on a slow establishing shot; open on motion, an image or a question")
        if b0.get("type") in ("pause", "hold"):
            r.warn("engagement", "the first beat is a pause; hooks need motion or a question")
    act = [s for s in spec.shots if s.get("register") == "action"]
    if act and not any(s.get("job") == "pause" or s.get("register") == "quiet" for s in spec.shots):
        r.warn("rhythm", "no pause or quiet shot; the stillest shot should come just before the climax")
    fresh = sum(1 for s in spec.shots if (s.get("start") or {}).get("method") == "fresh")
    if fresh > RULES["keyframe"]["fresh_budget"]:
        r.warn("keyframes", f"{fresh} fresh generations; aim for {RULES['keyframe']['fresh_budget']} or fewer and chain, crop or edit the rest")
    return r


# ---------------------------------------------------------------- builders
def kling_prompt(spec, s):
    look = spec.look()
    reg = s["register"]
    direc = spec.direction(reg)
    place = spec.places.get(s["place"], {})
    start = s.get("start") or {}
    method = start.get("method")
    present = s.get("in_frame", []) + s.get("enters", [])
    def cdesc(k):
        c = spec.chars[k]
        st = f" ({s['state'][k]})" if s.get("state", {}).get(k) else ""
        if method == "intro-sheet":
            return c["name"] + st
        return c["short"] + st
    chars = "; ".join(cdesc(k) for k in present if k in spec.chars)
    sides = spec.scene["sides"]
    loc = f"{sides['left']} on the LEFT; {sides['right']} on the RIGHT."
    if s.get("location_extra"):
        loc += " " + s["location_extra"].rstrip(".") + "."
    sheet_block = ""
    first_frame_line = f"FIRST FRAME: matches the start image: {s['first_frame'].rstrip('.')}.\n" if s.get("first_frame") else ""
    if method in ("sheet", "intro-sheet"):
        sheet_block = TPL["sheet_prefix"].strip() + "\n\n"
        if method == "intro-sheet":
            nm = "; ".join(f"the {pos} panel is {spec.chars[n['char']]['short']}"
                           for pos, n in zip(panel_positions(len(start["newcomers"])), start["newcomers"]))
            sheet_block += (f"Panel map: the large left panel is the film's first frame; the film opens exactly on its composition: "
                            f"{start.get('main_desc', s.get('first_frame', 'the scene'))}. {cap(nm)}; "
                            f"{'they enter' if len(start['newcomers']) > 1 else 'they enter'} during the shot.\n\n")
        else:
            sheet_block += f"Panel map: {start.get('panel_map', '')}\n\n"
        first_frame_line = ""
    beats = " ".join(f"{fmt_t(a + 0)}-{fmt_t(b)}s {beat_text(x)}" for a, b, x in beats_with_times(s))
    acting = s.get("acting", {})
    if isinstance(acting, dict):
        acting = "; ".join(f"{spec.chars[k]['name'] if k in spec.chars else k} {v.rstrip('.')}" for k, v in acting.items()) + "."
    lighting = place.get("light", "").rstrip(".")
    if s.get("lighting_effects"):
        lighting += "; " + s["lighting_effects"].rstrip(".")
    lighting += "; faces stay readable."
    style, fx = split_style(look, reg)
    if s.get("lighting_effects") or s.get("effects"):
        style += " " + fx if fx else ""
    if spec.presets.get("effects") and spec.presets["effects"] != look["id"] and spec.scene.get("effects_note"):
        style += " " + spec.scene["effects_note"]
    cons = ["same faces and outfits as the " + ("panels" if method in ("sheet", "intro-sheet") else "start frame"),
            "no text or watermarks", "no morphing", "no 3D look", "no white flash frames"]
    if s.get("state"):
        cons.append("damage persists")
    if look.get("exaggerated"):
        cons.insert(1, "faces and bodies may stretch and distort but colors, outfits and identity never change")
    for c in s.get("constraints_extra", []):
        cons.append(c)
    return TPL["kling_prompt"].format(
        sheet_block=sheet_block, scene=s.get("scene", s.get("purpose", "")).rstrip(".") + ".",
        characters=chars + (", exactly as in the panels." if method == "intro-sheet" else "."), location_map=loc, first_frame_line=first_frame_line,
        optics=s.get("optics", f"{s.get('lens', '35mm')} {s.get('angle', '')}").rstrip(".") + ".",
        beats=beats, acting=acting, physics=s.get("physics", "").rstrip(".") + ".", lighting=lighting,
        audio=s.get("audio", "").rstrip(".") + ".", style=style, flow=direc[reg]["kling_flow"],
        constraints="; ".join(cons) + ".").strip() + "\n"


def sent(t):
    t = (t or "").strip()
    return t.rstrip(".") + "." if t else ""


def cap(t):
    return t[:1].upper() + t[1:]


def split_style(preset, reg):
    """Split a STYLE line into rendering and its effects sentence (used only in shots with effects)."""
    st = preset[reg]["kling_style"]
    mark = f"reminiscent of {preset['reminiscent_of']}."
    i = st.find(mark)
    if i < 0:
        return st, ""
    return st[: i + len(mark)], st[i + len(mark):].strip()


def panel_positions(n):
    return {1: ["right"], 2: ["top-right", "bottom-right"], 3: ["top-right", "middle-right", "bottom-right"]}.get(
        n, [f"right #{i + 1}" for i in range(n)])


def join_names(ns):
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1] if ns else ""


def keyframe_doc(spec, s, prev):
    look = spec.look()
    reg = s["register"]
    start = s.get("start") or {}
    m = start.get("method")
    kf = s.get("keyframe") or {}
    tool = spec.scene.get("keyframe_tool", "flow")
    lines = [f"# Shot {s['id']} start frame: {m}", ""]
    if m == "chain":
        src = start.get("from_clip", f"shot-{prev['id'] if prev else '?'}.mp4")
        lines += ["Use the last good frame of the previous approved clip. No image generation.", "",
                  "```", f"python3 generator/animegen.py last-frame {src} shot-{s['id']}-start.png --crop", "```",
                  "(`--crop` removes Kling's corner badges; skip it for a watermark-free download.)"]
    elif m == "intro-sheet":
        args = f"--main {start.get('main', 'PREVIOUS_LAST_FRAME.png')}"
        for n in start["newcomers"]:
            args += f" --new {n['image']}" + (f"@{','.join(map(str, n['crop']))}" if n.get("crop") else "")
        lines += ["Hybrid introduction sheet: the real start frame large on the left, newcomers on the right.", "",
                  "```", f"python3 generator/animegen.py intro-sheet shot-{s['id']}-sheet.png {args}", "```",
                  "Trim the first frames (the sheet) in the edit."]
    elif m == "sheet":
        lines += ["Reference sheet (panels on black, no labels):", "", "```",
                  f"python3 generator/animegen.py sheet shot-{s['id']}-sheet.png " + " ".join(start.get("panels", [])), "```"]
    elif m == "crop":
        lines += [f"Crop the master plate `{start.get('from', 'MASTER.png')}` to box {start.get('box', '?')} (keep 16:9, short side 720 px or more).",
                  "If soft, one light edit: \"Upscale and sharpen this image; keep everything identical.\""]
    elif m in ("fresh", "insert", "edit"):
        refs = start.get("refs") or [r for k in s.get("in_frame", []) for r in spec.chars[k].get("refs", [])]
        anchor = spec.scene.get("style_anchor")
        tool_name = "Google Flow (free)" if tool == "flow" else "Kling image (uses credits)"
        lines += [f"Make it in {tool_name}. Ingredients, in this order:"]
        if anchor:
            lines.append(f"1. Style anchor: `{anchor}`")
        if m == "edit":
            lines.append(f"{2 if anchor else 1}. The image to edit: `{start.get('from', 'APPROVED_KEYFRAME.png')}`")
        for j, ref in enumerate(refs):
            lines.append(f"{j + (3 if anchor else 2) if m == 'edit' else j + (2 if anchor else 1)}. `{ref}`")
        lines += ["", "Prompt:", "```"]
        if m == "edit":
            lines.append(TPL["keyframe_edit"].format(change=kf.get("change", "")).strip())
        else:
            pose = kf.get("pose", {})
            staging = sent(kf.get("staging", ""))
            if isinstance(pose, dict) and pose:
                staging += (" " if staging else "") + " ".join(
                    sent(f"{spec.chars[k]['name']} {v}") for k, v in pose.items() if k in spec.chars)
            chars = "; ".join(spec.chars[k]["look"] for k in s.get("in_frame", []))
            place = spec.places[s["place"]]
            lines.append(TPL["keyframe_fresh"].format(
                aspect=spec.scene["format"].get("aspect", "16:9"),
                framing=cap(kf.get("framing", f"{s['size']} shot, {s['angle']} angle")), staging=staging.strip(),
                layers=sent(cap(kf.get("layers", ""))), characters=chars, place=place["line"], light=place["light"],
                keyframe_style=re.sub(r"^Style:\s*", "", look[reg]["keyframe_style"]),
                grain_clause="" if look.get("film_grain") else ", no film grain").strip())
        lines += ["```", "", "Review before use: colors match the bible, no extra limbs, no text, screen sides right, "
                  "damage present, poses readable, style matches the anchor. Fix small things with the lasso tool instead of regenerating."]
    else:
        lines.append("No start frame.")
    return "\n".join(lines) + "\n"


def settings_doc(spec, s):
    fmt = spec.scene["format"]
    m = (s.get("start") or {}).get("method")
    out = [f"Mode: {s['mode']}", f"Start frame: shot-{s['id']}-{'sheet' if m in ('sheet', 'intro-sheet') else 'start'}.png",
           f"End frame: {s.get('end_frame', 'none')}", f"Duration: {gen_seconds(s)}s (set it explicitly; 4.5 Preview defaults to 30s)",
           f"Resolution: {fmt.get('resolution', '480p')} draft; upgrade the approved take to 1080p",
           f"Aspect ratio: {fmt.get('aspect', '16:9')}"]
    if s.get("elements"):
        out.append("Elements: " + ", ".join(f"{spec.chars[e]['name']} ({spec.chars[e].get('element_id', '?')})" for e in s["elements"]))
    if m in ("sheet", "intro-sheet"):
        out.append(f"Trim: cut the first ~{RULES['sheet_handle']:g}s (the sheet) in the edit")
    return "\n".join(out) + "\n"


def plan_md(spec, report):
    sc = spec.scene
    L = [f"# {sc['title']}", "", sc.get("logline", ""), "",
         "Drafts only: run keyframes in Flow and video in Kling yourself.", "", "## Story bible", ""]
    pr = spec.presets
    L.append(f"- **Look:** {PRESETS[pr['look']]['reminiscent_of']}; **quiet direction:** {PRESETS[pr.get('quiet', pr['look'])]['reminiscent_of']}; "
             f"**action direction:** {PRESETS[pr.get('action', pr['look'])]['reminiscent_of']}; **effects:** {PRESETS[pr.get('effects', pr['look'])]['reminiscent_of']}")
    L.append(f"- **Format:** {sc['format'].get('aspect')} for {sc['format'].get('device', 'the chosen screen')}, {sc['format'].get('resolution', '480p')} drafts")
    L.append(f"- **Screen sides:** {sc['sides']['left']} LEFT; {sc['sides']['right']} RIGHT")
    for k, p in spec.places.items():
        L.append(f"- **Place `{k}`:** {p['line']}. **Light:** {p['light']}.")
    L += ["", "### Characters", ""]
    for k, c in spec.chars.items():
        L.append(f"- **{c['name']}:** {c['look']}")
        a = c.get("acting")
        if isinstance(a, dict):
            L.append("  - Acting: " + "; ".join(f"{x}: {y}" for x, y in a.items()))
    L += ["", "## Keyframe plan", "", "| Shot | Method | Notes |", "|---|---|---|"]
    for s in spec.shots:
        st = s.get("start") or {}
        L.append(f"| {s['id']} | {st.get('method')} | {st.get('note', '')} |")
    fresh = sum(1 for s in spec.shots if (s.get('start') or {}).get('method') == 'fresh')
    L += ["", f"Fresh generations: {fresh} (aim for 2-4).", "", "## Shot list", "",
          "| # | Job | Purpose | Size / angle | Register / devices | Mode | Seconds (used / gen) | Cut to next |", "|---|---|---|---|---|---|---|---|"]
    for s in spec.shots:
        used = sum(float(b.get('dur', 0)) for b in s.get('beats', []))
        cut = s.get("cut_to_next") or {}
        L.append(f"| {s['id']} | {s['job']} | {s.get('purpose', '')} | {s['size']}, {s['angle']} | {s['register']}: {', '.join(s.get('devices', []))} | "
                 f"{s['mode']} | {used:g} / {gen_seconds(s)} | {cut.get('reason', 'end')}{': ' + cut['why'] if cut.get('why') else ''} |")
    L += ["", "## Generation order", "",
          "1. Make the fresh keyframes first and approve them; they become masters and style anchors.",
          "2. Generate each shot in order, since chained shots need the previous clip.",
          "3. Review every clip with a contact sheet before moving on, then log it: "
          "`animegen.py log spec.yaml --shot N --beat B --verdict rushed|ok|slow|failed`.", "",
          "## Tuning in effect", "", "```", tuning.describe(tuning.effective(spec.path)), "```", "",
          "## Checks", "", "```", report.text(), "```", ""]
    return "\n".join(L)


def build(spec_path, out=None):
    spec = Spec(spec_path)
    rep = lint(spec)
    out = Path(out or spec.dir / "out")
    print(rep.text())
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s): fix the spec before building.")
        return 1
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "plan.md").write_text(plan_md(spec, rep))
    prev = None
    for s in spec.shots:
        d = out / f"shot-{s['id']:02d}" if isinstance(s["id"], int) else out / f"shot-{s['id']}"
        d.mkdir()
        (d / "kling_prompt.txt").write_text(kling_prompt(spec, s))
        (d / "start_frame.md").write_text(keyframe_doc(spec, s, prev))
        (d / "settings.txt").write_text(settings_doc(spec, s))
        prev = s
    print(f"\nWrote {out}")
    return 0


# ---------------------------------------------------------------- images and video
def open_img(arg, base=None):
    from PIL import Image
    path, _, box = arg.partition("@")
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(tuple(int(v) for v in box.split(",")))
    return im


def place(canvas, im, x, y, w, h, pad=24):
    from PIL import Image
    s = min((w - pad) / im.width, (h - pad) / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    canvas.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


def cmd_sheet(out, imgs, w=2560, h=1440):
    from PIL import Image
    c = Image.new("RGB", (w, h), "black")
    ims = [open_img(a) for a in imgs]
    n = len(ims)
    cols = {1: 1, 2: 2, 3: 3, 4: 2, 5: 3, 6: 3}.get(n, math.ceil(math.sqrt(n)))
    rows = math.ceil(n / cols)
    for i, im in enumerate(ims):
        place(c, im, (i % cols) * w // cols, (i // cols) * h // rows, w // cols, h // rows)
    c.save(out)
    print(f"Wrote {out} ({n} panels)")


def cmd_numbered_sheet(out, panels, boards, w=2560, h=1440):
    """Numbered reference sheet: design panels along the bottom, storyboard frames large on top.
    Panels are numbered in order (designs first, then storyboard frames), small in the corner."""
    from PIL import Image, ImageDraw, ImageFont
    c = Image.new("RGB", (w, h), (17, 17, 17))
    d = ImageDraw.Draw(c)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
    slots = []
    top_h = int(h * 0.5) if boards else 0
    for i in range(len(boards)):
        slots.append((i * w // len(boards), 0, w // len(boards), top_h))
    n = len(panels)
    bottom = [(i * w // n, top_h, w // n, h - top_h) for i in range(n)]
    order = [(a, sl) for a, sl in zip(panels, bottom)] + [(a, sl) for a, sl in zip(boards, slots)]
    for num, (a, (x, y, sw, sh)) in enumerate(order, 1):
        place(c, open_img(a), x, y, sw, sh, pad=28)
        d.text((x + 14, y + 10), str(num), fill="white", font=font, stroke_width=4, stroke_fill="black")
    c.save(out)
    print(f"Wrote {out}: panels 1-{n} designs" + (f", {n + 1}-{n + len(boards)} storyboard frames" if boards else ""))


def cmd_intro_sheet(out, main, news, w=2560, h=1440):
    from PIL import Image
    c = Image.new("RGB", (w, h), "black")
    mw = int(w * 0.70)
    place(c, open_img(main), 0, 0, mw, h)
    n = len(news)
    for i, a in enumerate(news):
        im = open_img(a)
        place(c, im, mw, i * h // n, w - mw, h // n)
        if min(im.size) < 256:
            print(f"warning: {a} is small ({im.size}); use a bigger crop", file=sys.stderr)
    c.save(out)
    print(f"Wrote {out} (main + {n} newcomers)")


def kling_crop(im):
    l, t, r, b = KLING_CROP
    W, H = im.size
    return im.crop((int(W * l), int(H * t), int(W * (1 - r)), int(H * (1 - b))))


def cmd_last_frame(clip, out, crop):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.5", "-i", clip, "-frames:v", "1", out], check=True)
    if crop:
        from PIL import Image
        kling_crop(Image.open(out).convert("RGB")).save(out)
    print(f"Wrote {out}")


def cmd_contact(clip, out, fps):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-vf", f"fps={fps},scale=480:-1,tile=7x4",
                    "-frames:v", "1", out], check=True)
    print(f"Wrote {out}")


def cmd_new(kind, sid, d):
    if kind == "project":
        return cmd_new_project(sid, d)
    d = Path(d or sid)
    d.mkdir(parents=True, exist_ok=True)
    name = {"scene": "spec.yaml", "episode": "episode.yaml", "season": "season.yaml"}[kind]
    txt = (ROOT / "schemas" / f"{kind}-template.yaml").read_text().replace(f"{kind.upper()}_ID", sid)
    (d / name).write_text(txt)
    print(f"Wrote {d / name}")


def cmd_new_project(name, d):
    d = Path(d or name)
    if (d / tuning.PROJECT_FILE).exists():
        sys.exit(f"{d / tuning.PROJECT_FILE} already exists")
    for sub in ("characters", "places", "seasons", "scenes", "tuning"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    txt = (ROOT / "schemas" / "project-template.yaml").read_text().replace("PROJECT_NAME", name)
    (d / tuning.PROJECT_FILE).write_text(txt)
    (d / "CLAUDE.md").write_text((ROOT / "schemas" / "project-CLAUDE.md").read_text().replace("PROJECT_NAME", name))
    (d / ".gitignore").write_text("out/\nclips/\n*.mp4\n")
    print(f"Wrote project {d}")


def spec_kind(path):
    d = yaml.safe_load(Path(path).read_text()) or {}
    for k in ("season", "episode", "scene"):
        if k in d:
            return k
    sys.exit(f"{path}: no top-level season, episode or scene key")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("presets")
    p = sp.add_parser("tuning"); p.add_argument("spec")
    p = sp.add_parser("log"); p.add_argument("spec"); p.add_argument("--shot", required=True); p.add_argument("--beat")
    p.add_argument("--verdict", required=True, choices=tuning.VERDICTS); p.add_argument("--issue", action="append", default=[])
    p.add_argument("--note"); p.add_argument("--clip")
    p = sp.add_parser("suggest"); p.add_argument("spec", nargs="?", default="."); p.add_argument("--apply", action="store_true")
    p = sp.add_parser("new"); p.add_argument("kind", choices=["season", "episode", "scene", "project"]); p.add_argument("id"); p.add_argument("--dir")
    p = sp.add_parser("lint"); p.add_argument("spec")
    p = sp.add_parser("build"); p.add_argument("spec"); p.add_argument("--out"); p.add_argument("--stubs", action="store_true")
    p = sp.add_parser("sheet"); p.add_argument("out"); p.add_argument("imgs", nargs="+")
    p = sp.add_parser("intro-sheet"); p.add_argument("out"); p.add_argument("--main", required=True); p.add_argument("--new", action="append", required=True)
    p = sp.add_parser("numbered-sheet"); p.add_argument("out"); p.add_argument("--panel", action="append", default=[]); p.add_argument("--storyboard", action="append", default=[])
    p = sp.add_parser("crop-watermark"); p.add_argument("inp"); p.add_argument("out")
    p = sp.add_parser("last-frame"); p.add_argument("clip"); p.add_argument("out"); p.add_argument("--crop", action="store_true")
    p = sp.add_parser("contact-sheet"); p.add_argument("clip"); p.add_argument("out"); p.add_argument("--fps", type=float, default=4)
    p = sp.add_parser("stitch"); p.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.cmd == "presets":
        for k, p in PRESETS.items():
            print(f"{k}: {p['reminiscent_of']}{' (exaggerated)' if p.get('exaggerated') else ''}")
            for r in ("quiet", "action"):
                print(f"  {r}: " + ", ".join(d["id"] for d in p[r]["devices"]))
    elif a.cmd == "new":
        cmd_new(a.kind, a.id, a.dir)
    elif a.cmd == "tuning":
        print(tuning.describe(configure(a.spec)))
    elif a.cmd == "log":
        path, e = tuning.log_result(a.spec, a.shot, a.beat, a.verdict, a.issue, a.note, a.clip)
        print(f"Logged to {path}: shot {e['shot']}" + (f" beat {e['beat']} ({e['type']}, {e['dur']:g}s)" if "beat" in e else "") + f": {e['verdict']}")
    elif a.cmd == "suggest":
        print(tuning.suggest(a.spec, a.apply))
    elif a.cmd == "lint":
        configure(a.spec)
        k = spec_kind(a.spec)
        if k == "scene":
            r = lint(Spec(a.spec))
        else:
            import story
            path, d = story.load(a.spec)
            r = story.lint_season(d) if k == "season" else story.lint_episode(d, path.parent)
        print(r.text())
        return 1 if r.errors else 0
    elif a.cmd == "build":
        configure(a.spec)
        k = spec_kind(a.spec)
        if k == "scene":
            return build(a.spec, a.out)
        import story
        return story.build_season(a.spec, a.out) if k == "season" else story.build_episode(a.spec, a.out, a.stubs)
    elif a.cmd == "sheet":
        cmd_sheet(a.out, a.imgs)
    elif a.cmd == "intro-sheet":
        cmd_intro_sheet(a.out, a.main, a.new)
    elif a.cmd == "numbered-sheet":
        cmd_numbered_sheet(a.out, a.panel, a.storyboard)
    elif a.cmd == "crop-watermark":
        from PIL import Image
        kling_crop(Image.open(a.inp).convert("RGB")).save(a.out)
        print(f"Wrote {a.out}")
    elif a.cmd == "last-frame":
        cmd_last_frame(a.clip, a.out, a.crop)
    elif a.cmd == "contact-sheet":
        cmd_contact(a.clip, a.out, a.fps)
    elif a.cmd == "stitch":
        return subprocess.call([sys.executable, "-I", str(ROOT / "generator" / "stitch.py")] + a.rest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
