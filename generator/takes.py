"""Scene generator: shot lists.

A scene's shotlist.yaml holds CLIPS -> SHOTS -> BEATS. Each clip is one Kling generation that starts from an
unnumbered reference sheet built from the character and place profiles; its shots are hard cuts, each shot holds
the camera, and each beat is one action.

Internally a shot list is read into the generator's scene form (`shotlist_to_spec`): a clip is a take, a shot is a
part, a beat is a shot. The prompt (`beats_prompt`) is the sheet opener, a panel map by position, one art-style
line, a short direction paragraph, the character locks and props, a "Keep in mind" line from logged fixes, every
shot with its timed beats, and a sound line.
"""
import math
import re
from pathlib import Path

import copy
import yaml

ROOT = Path(__file__).resolve().parent.parent
CAMERA = yaml.safe_load((ROOT / "rules" / "camera.yaml").read_text())
FX = yaml.safe_load((ROOT / "rules" / "effects.yaml").read_text())
SETPIECES = yaml.safe_load((ROOT / "rules" / "setpieces.yaml").read_text())["setpieces"]
PROFILES = yaml.safe_load((ROOT / "rules" / "style_profiles.yaml").read_text())["profiles"]
_BASE = {"camera": copy.deepcopy(CAMERA)}


class _Slots(dict):
    def __missing__(self, k):
        raise KeyError(k)


def _fill(v, slots):
    if isinstance(v, str):
        return v.format_map(slots)
    if isinstance(v, dict):
        return {k: _fill(x, slots) for k, x in v.items()}
    if isinstance(v, list):
        return [_fill(x, slots) for x in v]
    return v


def expand_setpiece(entry, chars, name, where):
    """Turn one `setpiece:` shot entry into normal shots. Returns (shots, fx, errors)."""
    sid = entry.get("setpiece")
    sp = SETPIECES.get(sid)
    if not sp:
        return [], [], [f"{where}: unknown set piece '{sid}' (see animegen.py setpieces)"]
    variant = entry.get("variant", "v1")
    shots = sp.get("shots") if variant == "v1" else ((sp.get("variants") or {}).get(variant) or {}).get("shots")
    if not shots:
        return [], [], [f"{where}: set piece '{sid}' has no variant '{variant}'"]
    given = dict(entry.get("slots") or {})
    cast = sp.get("cast", [])
    errs = [f"{where}: set piece '{sid}' needs slot '{c}' (a character key)" for c in cast if c not in given]
    errs += [f"{where}: slot '{c}' of set piece '{sid}' names '{given[c]}', which is not a character" for c in cast if c in given and given[c] not in chars]
    if errs:
        return [], [], errs
    sides = dict(entry.get("sides") or {})
    first = sides.get(cast[0], "left") if cast else "left"
    other = "right" if first == "left" else "left"
    slots = _Slots({k: str(v) for k, v in (sp.get("slots") or {}).items()})
    for c in cast:
        slots[c] = name(given[c])
        slots[c + "_side"] = sides.get(c, first if c == cast[0] else other)
    for k, v in given.items():
        if k not in cast:
            slots[k] = str(v)
    out = []
    try:
        for i, sh in enumerate(shots, 1):
            x = _fill(copy.deepcopy(sh), slots)
            if x.get("blocking"):
                x["blocking"] = {given.get(k, k): v for k, v in x["blocking"].items()}
            if x.get("over"):
                x["over"] = given.get(x["over"], x["over"])
            x.update((entry.get("overrides") or {}).get(i, {}))
            if x.pop("skip", False):
                continue
            x["from_setpiece"] = f"{sid}.{variant}"
            x["setpiece_shot"] = i
            x.setdefault("label", f"{sp['name']} {i}/{len(shots)}")
            out.append(x)
    except KeyError as e:
        return [], [], [f"{where}: set piece '{sid}' needs slot {e} (or the template has a typo)"]
    return out, list(sp.get("fx", [])), []


def scene_power(sc, rules):
    """The scene's power 0-100: its own `power:`, else the style profile's intensity, else the default."""
    if isinstance(sc.scene.get("power"), (int, float)):
        return int(sc.scene["power"])
    look = (sc.scene.get("presets") or {}).get("action") or (sc.scene.get("presets") or {}).get("look")
    return int((PROFILES.get(look) or {}).get("intensity", rules.get("power_default", 80)))


def style_profile(sc):
    look = (sc.scene.get("presets") or {}).get("action") or (sc.scene.get("presets") or {}).get("look")
    return PROFILES.get(look) or {}


def scene_allow(sc, rules):
    """Stylized effects: the scene's own `allow:` list, else the style profile's (from its studies), else the default."""
    a = sc.scene.get("allow", "style")
    if a == "style" or a is None:
        a = style_profile(sc).get("allow", rules.get("allow_default", []))
    return set(a)


def power_text(sc, rules):
    n = scene_power(sc, rules)
    band = [b for b in rules["power_bands"] if n >= b["min"]][-1]
    return band["text"].format(n=n)


CHAR_NOTES = {}
TUNING_EXTRAS = {}   # name -> sentence from logged fixes (tuning block_extra); written as one "Keep in mind" line


def apply_tuning(rules):
    """Project/spec tuning that changes wording: block_extra (logged fixes), camera, character_notes. Starts from the baseline each time."""
    CAMERA.clear(); CAMERA.update(copy.deepcopy(_BASE["camera"]))
    CAMERA.update(rules.get("camera") or {})
    CHAR_NOTES.clear(); CHAR_NOTES.update(rules.get("character_notes") or {})
    TUNING_EXTRAS.clear(); TUNING_EXTRAS.update(rules.get("block_extra") or {})


def presets():
    return {p.stem: yaml.safe_load(p.read_text()) for p in sorted((ROOT / "presets").glob("*.yaml"))}


PRESETS = presets()


def sent(t):
    t = (t or "").strip()
    return t.rstrip(".") + "." if t else ""


def cap(t):
    return t[:1].upper() + t[1:] if t else t


def fmt(x):
    return f"{x:.1f}"


# ---------------------------------------------------------------- shot lists and profiles
def project_dir_of(path):
    """The project folder (holds anime-project.yaml, characters/, places/), found by walking up."""
    p = Path(path).resolve()
    for d in [p] + list(p.parents):
        if (d / "anime-project.yaml").exists():
            return d
    for d in [p] + list(p.parents):
        if (d / "characters").is_dir():
            return d
    return p.parent


def load_profile(kind, key, base):
    """characters/<key>.yaml or places/<key>.yaml; image paths in it resolve from its own folder."""
    f = project_dir_of(base) / kind / f"{key}.yaml"
    if not f.exists():
        return None, f
    d = yaml.safe_load(f.read_text()) or {}
    d = d.get("character") or d.get("place") or d
    return d, f


def _panel(entry, base, **kw):
    if isinstance(entry, str):
        entry = {"image": entry}
    p = dict(kw)
    p["image"] = str((base / entry["image"]).resolve())
    for k in ("crop", "big"):
        if k in entry:
            p[k] = entry[k]
    return p


def shotlist_to_spec(d, path):
    """A shot list (clips -> shots -> beats, cast and place by profile) as the generator's internal scene spec.
    Each shot holds the camera; its beats share it. Planning (story, moment labels) stays in the scene plan."""
    path = Path(path).resolve()
    sl = dict(d.get("shotlist") or {})
    errs = []
    plan_f = path.parent / "scene.yaml"
    plan = ((yaml.safe_load(plan_f.read_text()) or {}).get("scene_plan") or {}) if plan_f.exists() else {}
    pre = sl.pop("presets", None)
    if isinstance(pre, str):
        pre = {"look": pre, "quiet": pre, "action": pre, "effects": pre}
    scene = {k: v for k, v in sl.items() if k not in ("cast", "scene")}
    scene.update({"id": sl.get("scene") or plan.get("id") or path.parent.name,
                  "title": plan.get("title") or sl.get("title") or path.parent.name.replace("-", " ").title(),
                  "_shotlist": True})
    if pre:
        scene["presets"] = pre
    for k in ("logline", "goal", "conflict", "turn", "outcome", "hook", "value_shift"):
        if plan.get(k):
            scene[k] = plan[k]
    chars, panels, places = {}, [], {}
    for ck in sl.get("cast", []):
        c, f = load_profile("characters", ck, path)
        if c is None:
            errs.append(f"cast: no profile {f}")
            chars[ck] = {"name": ck}
            continue
        c = dict(c)
        sh = c.pop("sheet", None) or {}
        chars[ck] = c
        for e in ([sh["full"]] if isinstance(sh.get("full"), (str, dict)) else sh.get("full", [])):
            panels.append(_panel(e, f.parent, kind="character", char=ck))
        for e in ([sh["face"]] if isinstance(sh.get("face"), (str, dict)) else sh.get("face", [])):
            panels.append(_panel(e, f.parent, kind="face", char=ck))
    pk = sl.get("place")
    if pk:
        pl, f = load_profile("places", pk, path)
        if pl is None:
            errs.append(f"place: no profile {f}")
        else:
            pl = dict(pl)
            img = pl.pop("sheet", None) or pl.pop("image", None)
            places[pk] = pl
            if img:
                panels.append(_panel(img, f.parent, kind="place", place=pk, style=True))
    takes = []
    namefn = lambda ck: chars.get(ck, {}).get("name", ck)
    for ci, clip in enumerate(d.get("clips") or [], 1):
        parts = []
        shots_in = []
        for si0, shot in enumerate(clip.get("shots") or [], 1):
            if isinstance(shot, dict) and shot.get("setpiece"):   # a set piece is several cuts: one shot per cut
                got, fx, e2 = expand_setpiece(shot, chars, namefn, f"clip {ci} shot {si0}")
                errs += e2
                if not str(shot.get("why", "")).strip():
                    errs.append(f"clip {ci} shot {si0}: set piece '{shot['setpiece']}' needs a `why:`")
                for g in got:
                    g = dict(g)
                    cam = beat_framing(g) or "Hard cut"
                    for k in ("shot", "camera"):
                        g.pop(k, None)
                    shots_in.append({"camera": cam, "size": g.pop("size", None), "angle": g.pop("angle", None), "over": g.pop("over", None),
                                     "in_frame": shot.get("in_frame"), "sound": shot.get("sound") if not shots_in else [],
                                     "fx": fx or None, "beats": [g], "_from_setpiece": shot["setpiece"]})
            else:
                shots_in.append(shot)
        for si, shot in enumerate(shots_in, 1):
            beats = []
            for bi, b in enumerate(shot.get("beats") or []):
                b = dict(b)
                b.setdefault("type", "simple")
                own = b.pop("camera", None)
                if bi == 0:
                    b["shot"] = shot.get("camera", "")
                    for k in ("size", "angle", "over"):
                        if shot.get(k):
                            b[k] = shot[k]
                else:
                    b["continues"] = True
                if own:
                    b["beat_camera"] = own
                beats.append(b)
            parts.append({"id": si, "title": shot.get("camera", ""), "register": "action", "camera_line": shot.get("camera", ""),
                          **({"setpiece": shot["_from_setpiece"]} if shot.get("_from_setpiece") else {}),
                          "in_frame": list(shot.get("in_frame") or sl.get("cast", [])), "sound": list(shot.get("sound") or []),
                          "shots": beats, **({"fx": shot["fx"]} if shot.get("fx") else {})})
            if not shot.get("camera"):
                errs.append(f"clip {ci} shot {si}: every shot needs its `camera:` (framing, angle, whose shoulder, any move)")
            if not shot.get("beats"):
                errs.append(f"clip {ci} shot {si}: no beats")
        takes.append({"id": clip.get("id", ci), "title": clip.get("title", f"Clip {ci}"), "watch": clip.get("watch", []),
                      "parts": parts})
    return {"scene": scene, "characters": chars, "places": places, "sheet": {"panels": panels}, "takes": takes}, errs, plan


class Scene:
    def __init__(self, path, project_defaults=None):
        self.path = Path(path).resolve()
        self.dir = self.path.parent
        d = yaml.safe_load(self.path.read_text()) or {}
        if "shotlist" not in d:
            raise SystemExit(f"{self.path}: not a shot list (no top-level `shotlist:`). Older spec.yaml scenes are no longer "
                             "supported; rewrite the scene as shotlist.yaml (animegen.py new scene ID).")
        d, self.load_errors, self.plan = shotlist_to_spec(d, self.path)
        self.raw = d
        self.scene = {**(project_defaults or {}), **(d.get("scene") or {})}
        self.places = d.get("places") or {}
        self.chars = d.get("characters") or {}
        self.panels = ((d.get("sheet") or {}).get("panels")) or []
        self.takes = d.get("takes") or []
        self.sp_errors = list(self.load_errors)
        self.presets = self.scene.get("presets") or {}

    def use_take(self, ti):
        """The panels this clip needs (its cast and place), in sheet order."""
        take = self.takes[ti]
        chars, places = set(), set()
        for p in take.get("parts", []):
            chars |= set(p.get("in_frame", []) + p.get("enters", []))
            places.add(p.get("place", self.scene.get("place")))
        return [x for x in self.panels if (x.get("char") in chars) or (x.get("kind") == "place" and x.get("place") in places)
                or x.get("always") or x.get("kind") == "style"]

    def preset(self, role):
        return PRESETS.get(self.presets.get(role) or self.presets.get("look"))

    def look(self):
        return self.preset("look")

    def name(self, ck):
        return self.chars.get(ck, {}).get("name", ck)

    def resolve(self, p):
        return (self.dir / p) if p and not Path(p).is_absolute() else Path(p) if p else None


def part_film(part):
    return sum(float(s.get("dur", 0)) for s in part.get("shots", []))


def take_film(take):
    return sum(part_film(p) for p in take.get("parts", []))


def take_seconds(take, rules):
    t = take.get("tuning") or {}
    handle = t.get("sheet_handle", rules["sheet_handle"])
    tail = t.get("tail", rules["tail"])
    return math.ceil(round(take_film(take) + handle + tail, 3))   # round first: 11.5 s of beats can add up to 11.500000000000002


def all_part_text(part):
    """Every written word of a shot and its beats (for the banned-word and allowed-effect checks)."""
    out = [str(x) for x in part.get("sound", [])] + [str(part.get("camera_line", ""))]
    for s in part.get("shots", []):
        out += [str(v) for k, v in s.items() if k not in ("dur", "type", "voice", "label", "from_setpiece", "setpiece_shot", "cutaway", "hit_size", "over", "strike", "why")]
        if s.get("voice"):
            out.append(str(s["voice"].get("how", "")))
    return [x for x in out if x and x != "None"]


def take_prompt(sc, ti, rules):
    return beats_prompt(sc, ti, rules)


class Report:
    def __init__(self):
        self.items = []

    def err(self, w, m):
        self.items.append(("ERROR", w, m))

    def warn(self, w, m):
        self.items.append(("WARN", w, m))

    @property
    def errors(self):
        return [i for i in self.items if i[0] == "ERROR"]

    def text(self):
        return "\n".join(f"{a:5} {b}: {c}" for a, b, c in self.items) or "All checks passed."


def nulls(x, p=""):
    out = []
    if isinstance(x, dict):
        for k, v in x.items():
            out += [f"{p}.{k}"] if v is None else nulls(v, f"{p}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out += nulls(v, f"{p}[{i}]")
    return out


def story_checks(sc, rules, r):
    """Fail-first checks on the physics and story of the fight (plateau review, 2026-12-19)."""
    W, D, L, S = (re.compile(rules[k], re.I) for k in ("windup_words", "dodge_words", "lands_words", "slowmo_words"))
    def text(x):
        return " ".join(str(v) for k, v in x.items() if isinstance(v, str) and k not in ("camera", "label", "from_setpiece"))
    for ti, take in enumerate(sc.takes):
        tw = f"clip {take.get('id', ti + 1)}"
        shots = [(p, si, x) for p in take.get("parts", []) for si, x in enumerate(p.get("shots", []), 1)]
        for p, si, x in shots:
            sw = f"{tw} shot {p.get('id', '?')} beat {si}"
            if not x.get("action"):
                r.err(sw, "every beat is written from its `action:`; this one has none")
            if x.get("type") in rules["hit_types"] and not re.search(rules["beats"].get("impact_words", "x^"), str(x.get("action", "")) + " " + str(x.get("effect", "")), re.I):
                r.warn(sw, "a hit with no stylized impact: give it one sized to the blow (a spray of sparks, a ring of dust snapping out, a wave of air through the grass)")
        slow = []
        for k, (p, si, x) in enumerate(shots):
            sw = f"{tw} shot {p.get('id', '?')} beat {si}"
            t = text(x)
            big = x.get("type") == "release" or x.get("hit_size") == "big"
            if x.get("type") in rules["hit_types"] and big:
                before = text(shots[k - 1][2]) if k else ""
                if not (W.search(t) or W.search(before)):
                    r.err(sw, "a big blow with no load: write it (weight back, weapon cocked; it can be quick) in this beat or the one before (test v2: a chop came from nowhere)")
            if D.search(t) and not L.search(t):
                r.err(sw, "something dodges or misses here but the beat doesn't say where the blow ends up (into the ground, past a face, through a boulder)")
            if S.search(t):
                slow.append(sw)
        allow_ = scene_allow(sc, rules)
        big_ = [x for _, _, x in shots if x.get("type") in rules["hit_types"] and (x.get("hit_size") == "big" or x.get("type") == "release")]
        if big_ and ("flash_frames" in allow_ or "impact_frames" in allow_) and not any(x.get("flash") or x.get("impact_frame") for _, _, x in shots):
            r.warn(tw, "flash or impact frames are allowed for this style but no beat uses one: mark the biggest blow with `flash: true` or `impact_frame: true`, or they never appear")
        cap_ = rules.get("max_slowmo_per_take", 1)
        if len(slow) > cap_ and not take.get("earned_slowmo"):
            r.err(tw, f"{len(slow)} slow-motion moments ({', '.join(slow)}); each has to be earned: keep {cap_}, or say why in the clip's `earned_slowmo:`")
    if scene_power(sc, rules) >= 70:
        soft = re.compile(rules["power_soft_words"], re.I)
        for k in ("logline", "conflict", "fight_rules", "direction"):
            m = soft.search(str(sc.scene.get(k, "")))
            if m:
                r.warn(f"shotlist.{k}", f"'{m.group(0)}' pulls the fights down, but power is {scene_power(sc, rules)} (test v2: a 'grounded' genre line gave a real-life sword fight)")


def lint(sc, rules):
    r = Report()
    for n in nulls(sc.raw):
        r.err("yaml", f"empty value at {n}: usually an unquoted comma inside {{...}}; quote the text")
    if r.errors:
        return r
    for e in sc.sp_errors:
        r.err("shotlist", e)
    s0 = sc.scene
    for ti_, tk_ in enumerate(sc.takes, 1):
        hits_ = [s_ for p_ in tk_.get("parts", []) for s_ in p_.get("shots", []) if s_.get("type") in rules["hit_types"]]
        for s_ in hits_:
            if s_.get("hit_size") and s_["hit_size"] not in rules["hit_sizes"]:
                r.err(f"clip {ti_}", f"hit_size '{s_['hit_size']}' must be one of {rules['hit_sizes']}")
        sizes_ = [s_.get("hit_size", "medium") for s_ in hits_]
        if len(hits_) >= 3 and len(set(sizes_)) == 1:
            r.warn(f"clip {ti_}", f"all {len(hits_)} hits are '{sizes_[0]}': fights read best as flurries of small hits around one or two big ones (hit_size)")
        if sizes_.count("big") > 2:
            r.warn(f"clip {ti_}", f"{sizes_.count('big')} big hits: keep 'big' for the one or two that matter")
    if "power" in s0 and not (isinstance(s0["power"], (int, float)) and 0 <= s0["power"] <= 100):
        r.err("shotlist.power", "must be a number from 0 to 100")
    if scene_power(sc, rules) >= 70:
        ww = re.compile(rules["power_world_words"], re.I)
        for ti_, tk in enumerate(sc.takes):
            shots_ = [x for p_ in tk.get("parts", []) for x in p_.get("shots", [])]
            hits_ = [x for x in shots_ if x.get("type") in rules["hit_types"] or x.get("from_setpiece")]
            if hits_ and not any(ww.search(" ".join(str(v) for v in x.values() if isinstance(v, str))) for x in shots_):
                r.err(f"clip {ti_ + 1}", f"power {scene_power(sc, rules)}: at least one blow must break the place (a boulder bursts, the ground craters, a trench opens)")
    for k in ("format", "presets", "sides"):
        if k not in s0:
            r.err("shotlist", f"missing '{k}'")
    for role in ("look", "action"):
        key = sc.presets.get(role) or sc.presets.get("look")
        if key not in PRESETS:
            r.err("shotlist.presets", f"{role} preset '{key}' not found (have: {', '.join(PRESETS)})")
    if r.errors:
        return r
    allow = scene_allow(sc, rules)
    for a in allow:
        if a not in rules["restricted"]:
            r.err("shotlist.allow", f"'{a}' is not one of {list(rules['restricted'])}")
    if s0.get("exaggeration") and s0["exaggeration"] not in rules["beats"]["exaggeration"]:
        r.err("shotlist.exaggeration", f"must be one of {list(rules['beats']['exaggeration'])}")
    for ck, c in sc.chars.items():
        if "name" not in c:
            r.err(f"character {ck}", "missing 'name'")
        fights_ = any(ck in (p.get("in_frame", []) + p.get("enters", [])) for t in sc.takes for p in t.get("parts", []))
        if c.get("main", True) and not c.get("lock"):
            r.warn(f"character {ck}", "no `lock:` (one or two sentences: size against the others and anything the sheet can't show)")
        if fights_ and not c.get("fighting_style"):
            r.warn(f"character {ck}", "fights but has no 'fighting_style' (how they move and fight, pushed to the extreme); without it everyone fights the same")
        if not any(x.get("char") == ck and x.get("kind", "character") == "character" for x in sc.panels):
            r.err(f"character {ck}", "no full-body image on the sheet (its profile's `sheet: full:`)")
    # sheet
    for i, p in enumerate(sc.panels, 1):
        w = f"sheet panel {i} ({p.get('char') or p.get('place') or p.get('kind')})"
        img = sc.resolve(p.get("image"))
        if not img or not img.exists():
            r.err(w, f"image {p.get('image')} not found")
    if not any(p.get("kind") == "style" or (p.get("kind") == "place" and p.get("style")) for p in sc.panels):
        r.err("sheet", "no picture of the look: give the place profile a `sheet:` image (test A: with no style picture, Kling drew a different show)")
    if not sc.takes:
        r.err("clips", "no clips")
    first_hit, film_so_far = None, 0.0
    prev_shot = None
    sizes = CAMERA["sizes"]
    for ti, take in enumerate(sc.takes):
        tw = f"clip {take.get('id', ti + 1)}"
        mode = take.get("mode", s0.get("mode", "kling-4.5-preview"))
        mr = rules["modes"].get(mode)
        if not mr:
            r.err(tw, f"mode '{mode}' not one of {list(rules['modes'])}")
            mr = rules["modes"]["other"]
        tp = sc.use_take(ti)
        if len(tp) > 16:
            r.warn(tw, f"its sheet has {len(tp)} panels; past about 16 they get too small to read")
        secs = take_seconds(take, rules)
        if secs > min(mr["max"], rules["take_max_seconds"]):
            r.err(tw, f"{secs}s with the sheet handle; the limit is {min(mr['max'], rules['take_max_seconds'])}s: split it into two clips")
        parts = take.get("parts", [])
        if not parts:
            r.err(tw, "no shots")
        for pi, p in enumerate(parts):
            pw = f"{tw} shot {p.get('id', pi + 1)}"
            for k in p.get("fx", []):
                if k not in FX["effects"] and k not in (s0.get("effects_custom") or {}):
                    r.err(pw, f"effect '{k}' isn't in the effects library or effects_custom")
            pk = p.get("place", s0.get("place"))
            if pk not in sc.places:
                r.err(pw, f"place '{pk}' has no profile in places/")
            elif not sc.places[pk].get("weather"):
                r.err(pw, f"place '{pk}' has no 'weather': give it some (a mild wind, drifting cloud, mist, rain), or `weather: none` for a deliberately still place; a still sky by accident reads flat")
            here = p.get("in_frame", []) + p.get("enters", [])
            for ck in here:
                if ck not in sc.chars:
                    r.err(pw, f"character '{ck}' is not in the cast")
            if (d := part_film(p)) > rules["part_max_seconds"]:
                r.warn(pw, f"{d:g}s shot; past {rules['part_max_seconds']}s consider splitting it")
            txt = " ".join(all_part_text(p))
            for b in rules["banned_everywhere"]:
                m = re.search(b["pattern"], txt, re.I)
                if m:
                    r.err(pw, f"banned '{m.group(0)}': {b['why']}")
            for cat, pat in rules["restricted"].items():
                m = re.search(pat, txt, re.I)
                if m and cat not in allow:
                    r.err(pw, f"'{m.group(0)}' needs allow: [{cat}] (it is limited to exact moments when allowed)")
            for si, s in enumerate(p.get("shots", [])):
                sw = f"{pw} beat {si + 1}"
                for f, allowed in (("size", sizes), ("angle", CAMERA["angles"])):
                    if s.get(f) and s[f] not in allowed:
                        r.err(sw, f"{f} '{s[f]}' not one of {allowed}")
                if prev_shot is not None and s.get("size") in sizes and prev_shot.get("size") in sizes:
                    jump = abs(sizes.index(s["size"]) - sizes.index(prev_shot["size"]))
                    same_angle = s.get("angle") and s.get("angle") == prev_shot.get("angle")
                    if (same_angle or not s.get("angle")) and jump < CAMERA["min_size_jump"] and not s.get("continues"):
                        r.err(sw, f"weak cut: {prev_shot['size']} to {s['size']} at the same angle; jump {CAMERA['min_size_jump']}+ sizes or move the camera 45 degrees or more")
                elif prev_shot is not None and not (s.get("size") and s.get("angle")) and not s.get("continues"):
                    r.warn(sw, "no size and angle: the checker can't confirm the cut changes perspective")
                if not s.get("continues"):
                    prev_shot = s
                bt = s.get("type", "simple")
                if bt not in rules["beat_minimums"]:
                    r.err(sw, f"type '{bt}' not one of {list(rules['beat_minimums'])}")
                    continue
                dd = float(s.get("dur", 0))
                mn = rules["beat_minimums"][bt]
                if dd < mn:
                    r.err(sw, f"{dd:g}s is under the {mn:g}s minimum for a '{bt}' beat; the model will rush it")
                if s.get("size") in ("close", "extreme-close", "medium-close") and dd >= 1.5 and \
                        not re.search(r"breath|blink|eye|wind|cloth|cloak|scarf|hair|shift|tighten|trembl|heav|sway|drift|flutter|flick|lift", str(s.get("action", "")).lower()):
                    r.warn(sw, "a held close-up with nothing moving (breath, eyes, cloth, wind): it will sit dead still")
                if s.get("angle") in rules["pov_angles"]:
                    ov = s.get("over")
                    if not ov:
                        r.err(sw, f"a {s['angle']} shot must name whose shoulder or eyes it looks through (over: a character key)")
                    elif ov not in sc.chars:
                        r.err(sw, f"over: '{ov}' is not a character")
                act = str(s.get("action", ""))
                if bt in rules["hit_types"]:
                    if [f for f in rules["hit_fields"] if s.get(f)]:
                        r.warn(sw, "this hit packs several actions into one beat (load, impact, reaction, follow-through); write it as one `action:` and give a real reaction its own beat")
                    if not any(re.search(r"\b" + w + r"\b", (act + " " + str(s.get("effect", ""))).lower()) for w in rules["place_words"]):
                        r.warn(sw, "the place doesn't react to this hit (gravel, dust, grass, stones...): it will feel small")
                    if first_hit is None:
                        first_hit = film_so_far + sum(float(x.get("dur", 0)) for x in p["shots"][:si])
                if act and bt not in ("hold", "pause", "insert"):
                    if act.count(";") > 2 or re.search(r"\bthen\b", act, re.I):
                        r.err(sw, "one action per beat: this beat chains several ('then' or more than two ';'); split it into beats")
                    first = re.split(r";", act, 1)[0].lower()
                    names = [ck.lower() for ck in sc.chars] + [sc.name(ck).lower().replace("the ", "") for ck in sc.chars]
                    if not any(n and n in first for n in names) and not s.get("cutaway"):
                        r.warn(sw, "the beat's first clause doesn't name who acts: say who does what, then what it does")
                for ck_, trav_ in (s.get("blocking") or {}).items():
                    fs_ = str(sc.chars.get(ck_, {}).get("fighting_style", "")).lower()
                    if "head-on" in fs_ and "never" in fs_ and re.search(r"\bclash|(?<!rock )(?<!stone )(?<!chunky )\bblocks?\b(?! of)|\btrade", act, re.I):
                        r.warn(sw, f"{sc.name(ck_)} never meets a blow head-on, but this beat says clash/block/trade: say how they deflect or slip it (test v4: the dagger blocked the sword)")
                    side_ = next((k for k, v in (s0.get("sides") or {}).items() if sc.name(ck_).lower().replace("the ", "") in str(v).lower()), None)
                    trav_ = str(trav_).lower()
                    if re.search(r"thrown|blasted|launched|tumbl|flies|flying", act + " " + trav_, re.I) and side_:
                        wrong_ = "left to right" if side_ == "left" else "right to left"
                        if wrong_ in trav_:
                            r.err(sw, f"{sc.name(ck_)} fights from the {side_} and is thrown, but travels {wrong_}: thrown bodies fly away from whoever hit them (test v4: the kick and the flight went opposite ways)")
                if s.get("impact_frame") and "impact_frames" not in allow:
                    r.err(sw, "impact_frame: true needs allow: [impact_frames]")
                if s.get("flash") and "flash_frames" not in allow:
                    r.err(sw, "flash: true needs allow: [flash_frames]")
                v = s.get("voice")
                if v:
                    if v.get("who") not in here:
                        r.err(sw, f"a line by '{v.get('who')}', who isn't in this shot")
                    if len(str(v.get("line", "")).split()) > rules["prompt"]["dialogue_max_words"]:
                        r.warn(sw, "long line; it may not fit the beat")
            film_so_far += part_film(p)
            btxt = " ".join(" ".join(str(v) for v in s.values()) for s in p.get("shots", []))
            for ck, c in sc.chars.items():
                if ck not in here and re.search(r"\b" + re.escape(str(c.get("name", ck))) + r"\b", btxt, re.I):
                    r.err(pw, f"{c.get('name', ck)} acts in this shot but isn't in its in_frame")
            if ti == len(sc.takes) - 1 and pi == len(parts) - 1 and p.get("shots") and p["shots"][-1].get("type") != "hold":
                r.warn(pw, "the last beat usually ends on a 'hold' (a face, a figure or a result)")
        if not any(p.get("fx") for p in parts):
            mt = " ".join(" ".join(all_part_text(p)) for p in parts)
            mm = re.search(r"\b(spell|magic|aura|beam|barrier)\b", mt, re.I)
            if mm:
                r.warn(tw, f"beats mention '{mm.group(0)}' but no shot has fx: set them so the effect is described")
        ptxt = take_prompt(sc, ti, rules)
        for w_ in rules.get("filter_words", []):
            m = re.search(w_["pattern"], ptxt, re.I)
            if m:
                r.warn(tw, f"'{m.group(0)}' may trip Kling's content filter ({w_['why']})")
        n = len(ptxt)
        if n > rules["prompt"]["max_chars"]:
            r.err(tw, f"prompt is {n} characters; max {rules['prompt']['max_chars']}: split the clip")
        elif n > rules["prompt"]["warn_chars"]:
            r.warn(tw, f"prompt is {n} characters; past {rules['prompt']['warn_chars']} focus slips (every word should describe what's on screen)")
    vs = s0.get("value_shift") or {}
    if vs and vs.get("from") == vs.get("to"):
        r.err("scene plan", "value_shift starts and ends in the same place: the scene changes nothing")
    fh = rules["rhythm"]["first_hit_by"]
    if first_hit is not None and first_hit > fh:
        r.warn("rhythm", f"first hit at about {first_hit:.1f}s of film; aim for {fh:g}s or less")
    if not any(x.get("type") in ("hold", "pause") or re.search(r"\bholds?\b[^;]*\bstill\b", str(x.get("action", "")))
               for t in sc.takes for p in t.get("parts", []) for x in p.get("shots", [])):
        r.warn("rhythm", "no hold or pause; the stillest moment should come right before the climax")
    story_checks(sc, rules, r)
    return r


# ---------------------------------------------------------------- outputs
def sheet_args(sc, ti):
    args = []
    for p in sc.use_take(ti):
        img = sc.resolve(p.get("image"))
        box = f"@{','.join(map(str, p['crop']))}" if p.get("crop") else ""
        big = p.get("big", p.get("kind") in ("place", "style"))
        args.append((str(img) + box if img else "MISSING", big))
    return args


def plan_md(sc, rep, rules, tuning_text):
    s0 = sc.scene
    L = [f"# {s0.get('title', s0.get('id', ''))}", "", s0.get("logline", "") or sc.plan.get("purpose", ""), "",
         "Drafts only: you run every clip in Kling yourself.", "", "## Scene", ""]
    for f in ("goal", "conflict", "hook", "turn", "outcome"):
        if s0.get(f):
            L.append(f"- **{cap(f)}:** {s0[f]}")
    vs = s0.get("value_shift") or {}
    if vs:
        L.append(f"- **Value shift:** {vs.get('from')} → {vs.get('to')}")
    pr = sc.presets
    L += [f"- **Look:** {PRESETS[pr['look']]['reminiscent_of']}; power {scene_power(sc, rules)}; "
          f"exaggeration: {s0.get('exaggeration', rules.get('exaggeration_default'))}; allowed: {', '.join(sorted(scene_allow(sc, rules))) or 'none'}",
          f"- **Screen sides:** {s0['sides'].get('left')} LEFT; {s0['sides'].get('right')} RIGHT", "", "## Sheet", "",
          "| Panel | Kind | What | Image |", "|---|---|---|---|"]
    for i, p in enumerate(sc.panels, 1):
        what = sc.name(p["char"]) if p.get("char") else p.get("place", "")
        L.append(f"| {i} | {p.get('kind', 'character')} | {what} | {p.get('image')} |")
    L += ["", "## Clips", ""]
    for ti, take in enumerate(sc.takes):
        watch = list(take.get("watch", [])) + [
            "the sheet is gone within the first second and each shot starts on time",
            "faces and designs match the sheet in every shot",
            "every cut changes perspective decisively; screen sides never flip",
            "every hit moves someone and the place reacts",
            "the look stays on style from first frame to last"]
        L += [f"### Clip {take.get('id', ti + 1)}: {take.get('title', '')}", "",
              f"Film {take_film(take):g}s; generate **{take_seconds(take, rules)}s** (sheet handle and tail included).", "",
              "What to look at when it comes back:", ""] + [f"- [ ] {w}" for w in watch] + ["",
              "| Shot | Camera | Beats | Seconds |", "|---|---|---|---|"]
        for p in take.get("parts", []):
            L.append(f"| {p.get('id')} | {p.get('camera_line', '')} | {len(p.get('shots', []))} | {part_film(p):g} |")
        L.append("")
    L += ["## Generation order", "", "1. Generate the clip; review its contact sheet (`animegen.py contact-sheet`).",
          "2. Log it: `animegen.py log shotlist.yaml --take N [--part SHOT --shot BEAT] --verdict rushed|ok|slow|failed`.", "",
          "## Tuning in effect", "", "```", tuning_text, "```", "", "## Checks", "", "```", rep.text(), "```", ""]
    return "\n".join(L)


def manifest(sc, ti, rules, prompt=""):
    """What went into a clip: set pieces with their times, power. Reviews score these."""
    take = sc.takes[ti]
    t = float(take.get("sheet_handle", rules["sheet_handle"]))
    items, cur = [], None
    for pi, part in enumerate(take.get("parts", [])):
        for si, s in enumerate(part.get("shots", []), 1):
            d = float(s.get("dur", 0))
            sp = s.get("from_setpiece")
            if sp and cur and cur["id"] == sp and s.get("setpiece_shot", 1) > 1:
                cur["end"] = round(t + d, 2)
                cur["shots"].append(part.get("id", pi + 1))
            elif sp:
                cur = {"id": sp, "part": part.get("id", pi + 1), "start": round(t, 2), "end": round(t + d, 2), "shots": [part.get("id", pi + 1)]}
                items.append(cur)
            else:
                cur = None
            t += d
    return {"take": take.get("id", ti + 1), "layout": "shotlist", "power": scene_power(sc, rules), "setpieces": items,
            "hand_written_beats": sum(1 for p in take.get("parts", []) for s in p.get("shots", []) if not s.get("from_setpiece"))}


# ---------------------------------------------------------------- the prompt (modeled on the known-good owlbear prompt)
ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"]


def panel_positions(sc, ti, vertical=False):
    """Where each panel sits on the unlabelled sheet, in words, using the same layout as the sheet builder."""
    panels = sc.use_take(ti)
    big = [p.get("big", p.get("kind") in ("place", "style")) for p in panels]
    bigs = [i for i, b in enumerate(big) if b]
    smalls = [i for i, b in enumerate(big) if not b]
    pos = {}

    def name_group(idx, cols, row_label):
        rows = max(1, -(-len(idx) // cols))
        for k, i in enumerate(idx):
            r, c = divmod(k, cols)
            n = min(cols, len(idx) - r * cols)
            where = ("" if n == 1 else ("left" if c == 0 and n == 2 else "right" if c == n - 1 and n == 2 else f"{ORD[c]} from left"))
            row = row_label(r, rows)
            pos[i] = ", ".join(x for x in (row, where) if x) or "the sheet"

    if bigs:
        cols = 1 if vertical else min(len(bigs), 3)
        name_group(bigs, cols, lambda r, n: ("Top row" if smalls else (f"Row {r + 1}" if n > 1 else "")) if n == 1 else f"Top section, row {r + 1}")
    if smalls:
        if vertical:
            cols = min(len(smalls), 4)
        elif not bigs and len(smalls) > 4:
            cols = -(-len(smalls) // 2)
        else:
            cols = min(len(smalls), 8)
        name_group(smalls, cols, lambda r, n: ("Bottom row" if bigs else (f"{'Top' if r == 0 else 'Bottom'} row" if n == 2 else (f"Row {r + 1}" if n > 1 else ""))) if (n == 1 or not bigs) else f"Bottom section, row {r + 1}")
    out = []
    for i, p in enumerate(panels):
        k = p.get("kind", "character")
        if k == "face":
            what = f"{sc.name(p['char'])}'s face"
        elif k == "character":
            what = f"{sc.name(p['char'])}, full body"
        elif k in ("place", "style"):
            pl = sc.places.get(p.get("place"), {})
            what = "the setting" + (f": {str(pl.get('line', '')).rstrip('.')}" if pl.get("line") else "")
        else:
            what = f"a reference picture ({k})"
        out.append(f"{pos[i]} is {what}")
    return out


def beat_framing(s):
    if s.get("shot"):
        return str(s["shot"]).rstrip(".:")
    bits = []
    if s.get("size"):
        bits.append(s["size"].replace("-", " ") + " shot")
    if s.get("angle"):
        bits.append({"profile": "side view", "over-shoulder": "over-the-shoulder", "pov": "point of view"}.get(s["angle"], s["angle"].replace("-", " ") + " angle"))
    cam = str(s.get("camera", ""))
    mv, _, subj = cam.partition(":")
    mv = mv.strip()
    short = {"follow": "the camera following", "track": "the camera tracking alongside", "lead": "the camera racing ahead", "orbit": "the camera orbiting",
             "crane-up": "the camera rising", "crane-down": "the camera sinking", "push-in": "a slow push-in", "crash-in": "a crash-in",
             "pull-out": "the camera pulling back", "whip": "a whip pan", "ride-in": "the camera riding in with the attack",
             "low-sweep": "the camera sweeping low", "jolt": "", "drift": "a slight drift", "locked": "held"}.get(mv, "")
    if short:
        bits.append(short)
    t = ", ".join(bits)
    return (t[0].upper() + t[1:]) if t else ""


def beats_guide(sc, rules):
    """Notes for WRITING the beats (not prompt text): what the style, power and exaggeration ask of each sub-beat,
    and how each fighter moves. Beats are king: this behaviour goes into the verbs, framings and consequences."""
    B = rules["beats"]
    look = sc.look() or {}
    prof = style_profile(sc)
    ex = sc.scene.get("exaggeration") or ("extreme" if look.get("exaggerated") else rules.get("exaggeration_default", "strong"))
    L = [f"# Beat-writing guide: {sc.scene.get('title', sc.scene.get('id', ''))}",
         "Write this into the sub-beats (verbs, framings, consequences). None of it is printed as a rule.", ""]
    L.append("## Style: " + str(look.get("reminiscent_of", "")))
    for k in ("direction", "rhythm", "palette", "effects"):
        if prof.get(k):
            L.append(f"- {k}: {prof[k]}")
    L.append(f"- stylized effects allowed: {', '.join(sorted(scene_allow(sc, rules))) or 'none'}")
    if prof.get("setpieces"):
        L.append(f"- favoured set pieces: {', '.join(prof['setpieces'])}")
    if "power_bands" in rules:
        L += ["", "## Power", "- " + power_text(sc, rules)]
    L += ["", f"## Exaggeration ({ex})", "- " + B.get("exaggeration", {}).get(ex, "")]
    L += ["", "## Weight in every hit beat", "- " + B["physical"], "- one stylized impact sized to the blow (sparks and grit; a ring of dust; a ring blasting out with a flash)"]
    L += ["", "## Camera language", "- " + B["camera"]]
    L += ["", "## How each fighter moves (write it into their verbs)"]
    for ck, c in sc.chars.items():
        bits = [f"{k}: {c[k]}" for k in ("moves_like", "fighting_style", "physicality", "height") if c.get(k)]
        if bits:
            L.append(f"- {c.get('name', ck)}")
            L += [f"  - {b}" for b in bits]
    return "\n".join(L) + "\n"


def beat_cards(sc, ti, rules):
    """Every sub-beat in full (time, framing, camera move, action, effects, sound), for reviewing beats one at a time."""
    take = sc.takes[ti]
    L = [f"# Take {take.get('id', ti + 1)}: {take.get('title', '')}"]
    t = 0.0
    for pi, p in enumerate(take.get("parts", []), 1):
        L += ["", f"## Shot {pi}" + (f": {p['camera_line']}" if p.get("camera_line") else (f": {p.get('title')}" if p.get("title") else ""))]
        if p.get("sound"):
            L.append("Sound: " + "; ".join(p["sound"]))
        for si, s in enumerate(p.get("shots", [])):
            a, b = t, t + float(s.get("dur", 0))
            t = b
            L += ["", f"### {pi}{'abcdefghijklmnopqrstuvwxyz'[si]}  ({fmt_t(a)}-{fmt_t(b)}s, {float(s.get('dur', 0)):g}s{', ' + s['type'] if s.get('type') else ''})"]
            fr = s.get("beat_camera") if "camera_line" in p else beat_framing(s)
            if fr and not (s.get("shot") and "camera_line" in p):
                L.append(f"- Framing: {fr}")
            elif s.get("beat_camera"):
                L.append(f"- Camera during this beat: {s['beat_camera']}")
            if s.get("size") or s.get("angle"):
                L.append(f"- Size / angle: {s.get('size', '-')} / {s.get('angle', '-')}" + (f" (over {sc.name(s['over'])})" if s.get("over") else ""))
            cam = str(s.get("camera", ""))
            mv, _, subj = cam.partition(":")
            if mv.strip() in CAMERA["moves"]:
                L.append("- Camera: " + CAMERA["moves"][mv.strip()].format(subject=subj.strip() or "the action"))
            L.append(f"- Action: {sent(str(s.get('action', '')).strip())}")
            extra = [str(s[k]) for k in ("effect", "light") if s.get(k)]
            if s.get("flash"):
                extra.append("white flash frame")
            if s.get("impact_frame"):
                extra.append("black-and-white impact frame")
            if s.get("hit_size"):
                extra.append(f"{s['hit_size']} hit")
            if extra:
                L.append("- Also: " + "; ".join(extra))
            if s.get("blocking"):
                L.append("- Where everyone is: " + "; ".join(f"{sc.name(k)}: {v}" for k, v in s["blocking"].items()))
    return "\n".join(L) + "\n"


def beats_prompt(sc, ti, rules):
    take = sc.takes[ti]
    B = rules["beats"]
    look = sc.look() or {}
    prof = style_profile(sc)
    present = []
    for p in take.get("parts", []):
        for ck in p.get("in_frame", []) + p.get("enters", []):
            if ck not in present:
                present.append(ck)
    fmt = sc.scene.get("format", {})
    out = [B["prefix"]]
    out.append("Panel Map: " + ". ".join(panel_positions(sc, ti, fmt.get("aspect") == "9:16")) +
               ". Every character must match their panels exactly in every shot; never redesign anyone.")
    place = sc.places.get(sc.scene.get("place"), {})
    art = look.get("art_style") or look.get("action", {}).get("kling_style", "")
    light = place.get("light")
    weather = place.get("weather")
    extra = []
    if light:
        extra.append(f"Light: {sent(light)}")
    if weather and str(weather).strip().lower() not in ("none", "still"):
        extra.append(f"Weather, never still: {sent(weather)}")
    out.append("Art style (never changes): " + sent(art) + ("" if not extra else " " + " ".join(extra)))
    allow = scene_allow(sc, rules)
    fx = [B["effects"][k] for k in ("smears", "speed_lines", "flash_frames", "impact_frames", "silhouettes") if k in allow]
    direction = sc.scene.get("direction") or prof.get("direction") or "high-end TV anime fight direction."
    d = "Direction (applies to every shot): " + sent(direction)
    if fx:
        d += " Effects: " + "; ".join(fx) + "."
    # Beats are king: power, weight, exaggeration and camera language are written into each sub-beat
    # (see `animegen.py guide`), not stated here as fight-wide rules. Only faces stay global.
    act_style = sc.scene.get("acting_style") or look.get("acting_style", "film")
    if B.get("acting", {}).get(act_style):
        d += " " + B["acting"][act_style]
    d += " " + B.get("continuity", "")
    if "power_bands" in rules:   # the one fight-wide line: how hard the world takes the blows (details go into the beats)
        d += " " + power_text(sc, rules).split(" THE AIR MOVES")[0].replace("POWER ", "Power ")
    if not any(p.get("fx") or p.get("effects") for p in take.get("parts", [])):
        d = re.sub(r"\s*[^.]*\b[Ss]pells?\b[^.]*\.", "", d)
    out.append(d)
    lock = ["Character lock:"]
    for ck in present:
        c = sc.chars[ck]
        note = CHAR_NOTES.get(ck)
        fs = (f" Moves like {str(c['moves_like']).strip().rstrip('.')}." if c.get("moves_like") else "") + \
             (f" Fights: {sent(c['fighting_style'])}" if c.get("fighting_style") else "")
        if c.get("lock"):
            lock.append(f"- {cap(c.get('name', ck))}: {sent(c['lock'])}" + fs + (f" {sent(note)}" if note else ""))
            continue
        bits = [str(x).rstrip(".") for x in (c.get("identity"), c.get("height")) if x]
        lock.append(f"- {cap(c.get('name', ck))}: " + "; ".join(bits) + "." + fs)
    for pr in sc.scene.get("props", []) or []:
        lock.append(f"- {cap(sent(pr))}")
    for fr in sc.scene.get("fight_rules", []) or []:
        lock.append(f"- {cap(sent(fr))}")
    out.append("\n".join(lock))
    extras = [x for x in dict.fromkeys(str(v).strip() for v in TUNING_EXTRAS.values()) if x]
    extras += [str(x).strip() for x in (sc.scene.get("keep_in_mind") or [])]
    if extras:
        out.append("Keep in mind: " + " ".join(sent(x) for x in extras))
    t = 0.0
    sounds = []
    for pi, p in enumerate(take.get("parts", []), 1):
        shots = p.get("shots", [])
        dur = sum(float(s.get("dur", 0)) for s in shots)
        sl_ = "camera_line" in p
        cam_ = str(p.get("camera_line", "")).strip().rstrip(".:")
        lines = [f"Shot {pi} ({fmt_t(t)}-{fmt_t(t + dur)}s):" + (f" {cap(cam_)}." if sl_ and cam_ and len(shots) > 1 else "")]
        for si, s in enumerate(shots):
            a, b = t, t + float(s.get("dur", 0))
            letter = "abcdefghijklmnopqrstuvwxyz"[si]
            fr = (cam_ if len(shots) == 1 else str(s.get("beat_camera", "")).rstrip(".:")) if sl_ else beat_framing(s)
            act = sent(str(s.get("action", "")).strip())
            tail = []
            for k in ("effect", "light"):
                if s.get(k):
                    tail.append(cap(sent(s[k])))
            if s.get("flash"):
                tail.append(B["flash"])
            if s.get("impact_frame"):
                tail.append(B["impact_frame"])
            if s.get("hold") or s.get("type") == "hold":
                tail.append("Hold.")
            v = s.get("voice")
            if v:
                tail.append(f'{sc.name(v.get("who", ""))} says: "{v.get("line", "")}"')
            body = (f"{cap(fr)}: " if fr else "") + act + ("" if not tail else " " + " ".join(tail))
            if sl_ and len(shots) == 1:
                lines[0] = lines[0] + " " + body
            else:
                lines.append(f"{pi}{letter} ({fmt_t(a)}-{fmt_t(b)}s): " + body)
            t = b
        out.append("\n".join(lines))
        sounds += [x for x in p.get("sound", []) if x not in sounds]
    if sounds:
        out.append("Sound: " + "; ".join(sounds) + ".")
    return "\n".join(out) + "\n"

def fmt_t(x):
    return f"{x:.1f}".rstrip("0").rstrip(".") if x % 1 else str(int(x))
