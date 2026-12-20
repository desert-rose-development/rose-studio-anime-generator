"""Scene generator, take-based (the long-take method).

A scene is one or more TAKES. Each take is one Kling generation that starts from a numbered reference sheet
and holds several PARTS (hard cuts inside the take), each with timed SHOTS. Shots that must match go in one take,
because a new take never sees the last pose of the one before.

The prompt is assembled in a fixed order: sheet rule, faces, clock, hook, the whole-take rules (look, one hand,
world, fight staging, force, exaggeration, impacts, camera, rhythm, motion, signature devices, who each character
is, voices, audio, constraints), then every part (context, input map, bodies, positions, first frame, shots,
lighting, sound, rules for this part).
"""
import math
import re
from pathlib import Path

import copy
import yaml

ROOT = Path(__file__).resolve().parent.parent
BLOCKS = yaml.safe_load((ROOT / "rules" / "blocks.yaml").read_text())
CAMERA = yaml.safe_load((ROOT / "rules" / "camera.yaml").read_text())
FX = yaml.safe_load((ROOT / "rules" / "effects.yaml").read_text())
SETPIECES = yaml.safe_load((ROOT / "rules" / "setpieces.yaml").read_text())["setpieces"]
PATTERNS = yaml.safe_load((ROOT / "rules" / "patterns.yaml").read_text())["patterns"]
PROFILES = yaml.safe_load((ROOT / "rules" / "style_profiles.yaml").read_text())["profiles"]
SP_KEYS = ("setpiece", "slots", "sides", "variant", "overrides")
_BASE = {"blocks": copy.deepcopy(BLOCKS), "camera": copy.deepcopy(CAMERA)}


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


MAGIC = re.compile(r"\b(spells?|magic|energy|aura|psychic)\b", re.I)


def strip_magic(text):
    """For takes without effects: drop every clause about magic, keeping each section's label."""
    out = []
    for sec in re.split(r"(?<=\.)\s+(?=[A-Z][A-Z ]{2,}: )", text.strip()):
        m = re.match(r"([A-Z][A-Z ]{2,}: )(.*)", sec, re.S)
        label, body = (m.group(1), m.group(2)) if m else ("", sec)
        keep = []
        for sent_ in re.split(r"(?<=\.)\s+", body):
            cl = [c for c in re.split(r";\s*", sent_.rstrip(".")) if c and not MAGIC.search(c)]
            if cl:
                keep.append("; ".join(cl) + ".")
        if keep:
            out.append(label + " ".join(keep))
    return " ".join(out)


def character_card(sc, ck, speaks=False):
    """Everything about one character, once (card layout)."""
    c = sc.chars[ck]
    n = sc.char_panel(ck)
    fp = sc.face_panels(ck)
    refs = ([f"PANEL {n}"] if n else []) + ([f"face PANEL{'S' if len(fp) > 1 else ''} {' and '.join(map(str, fp))}"] if fp else [])
    bits = []
    if c.get("age"):
        bits.append(sent(cap(str(c["age"]))))
    for label, key in (("Height", "height"), ("Body", "body"), ("Face", "face"), ("Colours", "colors"),
                       ("Recognisable at any distance by", "identity"), ("Moves", "physicality"), ("Fights", "fighting_style"), ("Takes pain", "pain")):
        if c.get(key):
            bits.append(f"{label}: {sent(str(c[key]))}")
    wear = [f"{g['garment']}" + (f" ({g['material']})" if g.get("material") else (f" ({g['moves']})" if g.get("moves") else ""))
            for g in c.get("outfit", [])]
    if wear:
        bits.append("Wears: " + "; ".join(wear) + ".")
    who = c.get("who")
    if not who and isinstance(c.get("acting"), dict):
        a = c["acting"]
        who = " ".join(sent(x) for x in (a.get("posture"), a.get("moves"), a.get("never") and f"never {a['never']}") if x)
    if who:
        bits.append(f"Who: {sent(who)}")
    if c.get("silent"):
        bits.append(f"Voice: {sent(c['silent'])}")
    elif c.get("voice") and speaks:
        bits.append(f"Voice: {sent(c['voice'])}")
    return f"CARD {c.get('name', ck).upper()}" + (f" ({', '.join(refs)})" if refs else "") + ": " + " ".join(bits)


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


def active_patterns(sc):
    p = sc.scene.get("patterns")
    if p in (None, "none", []):
        return []
    if p == "style":
        look = (sc.scene.get("presets") or {}).get("action") or (sc.scene.get("presets") or {}).get("look")
        return list((PROFILES.get(look) or {}).get("patterns", []))
    return list(p)
CHAR_NOTES = {}
TUNING_EXTRAS = {}   # block -> sentence from logged fixes; the beats layout writes them as one "Keep in mind" line


def apply_tuning(rules):
    """Project/spec tuning that changes wording: blocks, block_extra, camera, character_notes. Starts from the baseline each time."""
    BLOCKS.clear(); BLOCKS.update(copy.deepcopy(_BASE["blocks"]))
    CAMERA.clear(); CAMERA.update(copy.deepcopy(_BASE["camera"]))
    for b, txt in (rules.get("blocks") or {}).items():
        BLOCKS[b] = txt
    for b, line in (rules.get("block_extra") or {}).items():
        cur = BLOCKS.get(b)
        if isinstance(cur, dict):
            for k in cur:
                cur[k] = cur[k].rstrip() + " " + line
        elif isinstance(cur, str):
            BLOCKS[b] = cur.rstrip() + " " + line
    CAMERA.update(rules.get("camera") or {})
    CHAR_NOTES.clear(); CHAR_NOTES.update(rules.get("character_notes") or {})
    TUNING_EXTRAS.clear(); TUNING_EXTRAS.update(rules.get("block_extra") or {})


def camera_text(sc, cam):
    """Expand a camera move key ("follow: the mercenary") into its full description."""
    if not cam:
        return ""
    key, _, subj = str(cam).partition(":")
    key = key.strip().lower()
    if key in CAMERA["moves"]:
        return CAMERA["moves"][key].format(subject=subj.strip() or "the action")
    return str(cam)


def framing_text(s):
    bits = []
    if s.get("size"):
        bits.append(s["size"].replace("-", " ") + " shot")
    if s.get("angle"):
        bits.append(s["angle"].replace("-", " ") + " angle")
    if s.get("_over"):
        bits.append(f"looking past {s['_over']}, the foreground figure with their back to us, who appears nowhere else in this shot")
    if s.get("framing"):
        bits.append(s["framing"].rstrip("."))
    return ", ".join(bits)
HIT_TYPES = None  # set from rules at lint/build time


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


# ---------------------------------------------------------------- spec
class Scene:
    def __init__(self, path, project_defaults=None):
        self.path = Path(path).resolve()
        self.dir = self.path.parent
        d = yaml.safe_load(self.path.read_text()) or {}
        self.raw = d
        self.scene = {**(project_defaults or {}), **(d.get("scene") or {})}
        self.places = d.get("places") or {}
        self.chars = d.get("characters") or {}
        for ck, note in CHAR_NOTES.items():
            if ck in self.chars and note not in str(self.chars[ck].get("face", "")):
                c = self.chars[ck]
                c["face"] = (str(c.get("face", "")).rstrip(". ") + ". " + note).strip(". ") if c.get("face") else note
        self.panels = ((d.get("sheet") or {}).get("panels")) or []
        self.takes = d.get("takes") or []
        self.sp_errors = []
        for ti, take in enumerate(self.takes):
            for pi, part in enumerate(take.get("parts", [])):
                if not any(isinstance(x, dict) and x.get("setpiece") for x in part.get("shots", [])):
                    continue
                new = []
                for si, sh in enumerate(part.get("shots", []), 1):
                    if isinstance(sh, dict) and sh.get("setpiece"):
                        where_ = f"take {ti + 1} part {part.get('id', pi + 1)} shot {si}"
                        got, fx, errs = expand_setpiece(sh, self.chars, self.name, where_)
                        self.sp_errors += errs
                        if not str(sh.get("why", "")).strip():
                            self.sp_errors.append(f"{where_}: set piece '{sh['setpiece']}' needs a `why:`: what it does for this story (a device has to earn its place)")
                        new += got
                        part["fx"] = list(dict.fromkeys(list(part.get("fx", [])) + fx))
                    else:
                        new.append(sh)
                part["shots"] = new
        self.presets = self.scene.get("presets") or {}
        self.active = None  # the panels of the take being built

    def use_take(self, ti):
        """Restrict panel numbering to the panels this take needs, in sheet order."""
        take = self.takes[ti]
        chars, boards, places = set(), set(), set()
        for p in take.get("parts", []):
            chars |= set(p.get("in_frame", []) + p.get("enters", []))
            ff = p.get("first_frame") or {}
            if ff.get("storyboard") and self.storyboards(take):
                boards.add(ff["storyboard"])
            boards |= set(p.get("extra_panels", []))
            if self.storyboards(take):
                boards |= {s["storyboard"] for s in p.get("shots", []) if s.get("storyboard")}
            places.add(p.get("place", self.scene.get("place")))
        self.active = [x for x in self.panels if (x.get("char") in chars) or (x.get("key") in boards)
                       or (x.get("kind") == "place" and x.get("place") in places) or x.get("always")
                       or x.get("kind") == "style"]
        return self.active

    def storyboards(self, take):
        return take.get("storyboards", self.scene.get("storyboards", True))

    @property
    def plist(self):
        return self.active if self.active is not None else self.panels

    def preset(self, role):
        return PRESETS.get(self.presets.get(role) or self.presets.get("look"))

    def look(self):
        return self.preset("look")

    def block(self, name):
        """A text block with preset and scene overrides."""
        b = BLOCKS.get(name)
        lp = self.look() or {}
        if name in (lp.get("blocks") or {}):
            b = lp["blocks"][name]
        if name in (self.scene.get("blocks") or {}):
            b = self.scene["blocks"][name]
        return b

    def panel_num(self, key):
        for i, p in enumerate(self.plist, 1):
            if p.get("key") == key:
                return i
        return None

    def char_panel(self, ck, kind="character"):
        for i, p in enumerate(self.plist, 1):
            if p.get("char") == ck and p.get("kind", "character") == kind:
                return i
        return None

    def face_panels(self, ck):
        return [i for i, p in enumerate(self.plist, 1) if p.get("char") == ck and p.get("kind") == "face"]

    def place_panel(self, pk):
        for i, p in enumerate(self.plist, 1):
            if p.get("kind") == "place" and p.get("place") == pk:
                return i
        return None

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
    return math.ceil(take_film(take) + handle + tail)


def shot_text(sc, s, rules):
    """The action of one shot, with the four parts of weight and a hit-stop for hits."""
    bits = []
    if s.get("action"):
        bits.append(s["action"].strip().rstrip("."))
    hit = s.get("type") in rules["hit_types"]
    if hit and s.get("strike") in rules.get("strike_types", {}):
        bits.append("THE STRIKE: " + rules["strike_types"][s["strike"]])
    for f in rules["hit_fields"]:
        if s.get(f):
            bits.append(s[f].strip().rstrip("."))
            if f == "impact" and hit and not s.get("no_hitstop"):
                tk = s.get("_trick") or ""
                if tk.startswith("size:") and tk[5:] in rules.get("hit_sizes", {}):
                    bits.append(rules["hit_sizes"][tk[5:]])
                elif tk in rules.get("hit_tricks", {}):
                    bits.append(rules["hit_tricks"][tk])
    txt = "; ".join(bits) + "." if bits else ""
    w = s.get("wound")
    if w:
        who = sc.name(w.get("who", ""))
        outfit = sc.chars.get(w.get("who"), {}).get("outfit", [])
        outer = w.get("outer") or next((g["garment"] for g in outfit if g.get("layer") == "outer"), "outer garment")
        under = w.get("shows") or next(("the " + g["garment"] for g in outfit if g.get("layer") in ("base", "under")), "the layer beneath")
        txt += (f" The cut lands across {who}'s {w.get('where', 'body').rstrip('.')}: the {outer} tears open along the line of the cut,"
                f" showing {under} beneath; {who} clutches it and staggers.")
    if s.get("flash"):
        txt += " FLASH: one single flash frame of flat colour exactly as the blow lands."
    if s.get("impact_frame"):
        txt += " IMPACT: one stark two-tone impact frame exactly as the blow lands."
    if s.get("blocking"):
        txt += " POSITIONS: " + "; ".join(f"{sc.name(k)} {v.rstrip('.')}" for k, v in s["blocking"].items()) + "."
    if s.get("camera"):
        txt += " " + cap(sent(camera_text(sc, s["camera"])))
    v = s.get("voice")
    if v:
        who = sc.name(v.get("who", "")).upper()
        txt += f' VOICE, {who}, {v.get("how", "").rstrip(".")}: "{v.get("line", "")}"'
    return txt


def all_part_text(part):
    out = [str(part.get(k, "")) for k in ("context", "positions", "camera_rule", "lighting")]
    ff = part.get("first_frame") or {}
    out += [str(ff.get("text", "")), str(ff.get("meaning", ""))]
    out += [str(x) for x in part.get("sound", []) + part.get("rules", []) + part.get("order_of_events", [])]
    for s in part.get("shots", []):
        out += [str(v) for k, v in s.items() if k not in ("dur", "type", "voice", "label", "from_setpiece", "setpiece_shot", "cutaway", "_trick", "trick", "hit_size", "_over", "over", "strike", "why")]
        if s.get("voice"):
            out.append(str(s["voice"].get("how", "")))
    return [x for x in out if x and x != "None"]


# ---------------------------------------------------------------- state across parts and takes
def states(sc):
    """Map (take_index, part_index) -> {char: (before, during)} with wounds carried forward."""
    acc = {ck: [] for ck in sc.chars}
    out = {}
    for ti, take in enumerate(sc.takes):
        for pi, part in enumerate(take.get("parts", [])):
            cur = {}
            for ck in sc.chars:
                before = "; ".join(acc[ck]) if acc[ck] else sc.chars[ck].get("start_state", "unhurt")
                during = (part.get("wounds") or {}).get(ck, "")
                cur[ck] = (before, during)
            out[(ti, pi)] = cur
            for ck, w in (part.get("wounds") or {}).items():
                if ck in acc:
                    acc[ck].append(w)
    return out


# ---------------------------------------------------------------- prompt
def assign_tricks(take, rules, sc=None):
    """How each hit sells its weight: its own `trick:`, else by its `size:` (small, medium, big; default medium)."""
    for p in take.get("parts", []):
        for s in p.get("shots", []):
            if sc is not None and s.get("over"):
                s["_over"] = sc.name(s["over"])
            if s.get("type") in rules["hit_types"]:
                s["_trick"] = s.get("trick") or "size:" + s.get("size_of_hit", s.get("hit_size", "medium"))


def take_prompt(sc, ti, rules):
    take_ = sc.takes[ti]
    if (take_.get("layout") or sc.scene.get("layout")) == "beats":
        return beats_prompt(sc, ti, rules)
    return take_prompt_long(sc, ti, rules)


def take_prompt_long(sc, ti, rules):
    sc.use_take(ti)
    take = sc.takes[ti]
    assign_tricks(take, rules, sc)
    parts = take.get("parts", [])
    look = sc.look()
    regs = {p.get("register", "action") for p in parts}
    action = "action" in regs
    present = []
    for p in parts:
        for ck in p.get("in_frame", []) + p.get("enters", []):
            if ck not in present:
                present.append(ck)
    film = take_film(take)
    aspect = sc.scene.get("format", {}).get("aspect", "16:9")
    allow = scene_allow(sc, rules)
    cards = (take.get("layout") or sc.scene.get("layout")) == "cards"
    out = []

    out.append(sc.block("sheet").format(n_panels=len(sc.plist), aspect=aspect))
    ov = []
    if sc.scene.get("genre"):
        ov.append(f"Genre: {sc.scene['genre'].rstrip('.')}.")
    if sc.scene.get("audience"):
        ov.append(f"Made for {sc.scene['audience'].rstrip('.')}.")
    if take.get("context") or sc.scene.get("logline"):
        ov.append(sent(take.get("context") or sc.scene["logline"]))
    dev = take.get("device") or sc.scene.get("device")
    if dev:
        ov.append(f"Device: {sent(dev)}")
    if ov:
        out.append(sc.block("overall").format(overall=" ".join(ov)))
    places_style = [i for i, x in enumerate(sc.plist, 1) if x.get("kind") == "place" and x.get("style")]
    if places_style:
        out.append(f"STYLE REFERENCE: PANEL {' and '.join(map(str, places_style))} is the place and the target look of the whole film: "
                   "draw every shot in exactly its line, colour, texture, shading and background painting, characters included.")
    styles = [i for i, x in enumerate(sc.plist, 1) if x.get("kind") == "style"]
    if styles:
        out.append(f"STYLE REFERENCE: PANEL{'S' if len(styles) > 1 else ''} {' and '.join(map(str, styles))} "
                   f"{'are' if len(styles) > 1 else 'is'} the target look of the whole film: draw every shot in exactly its line, "
                   "colour, shading and background painting. Nothing and nobody in it appears in the film.")
    boards_used = [i for i, x in enumerate(sc.plist, 1) if x.get("kind") == "storyboard"]
    if boards_used:
        names = ", ".join(map(str, boards_used))
        names = names if len(boards_used) == 1 else ", ".join(map(str, boards_used[:-1])) + " and " + str(boards_used[-1])
        out.append(sc.block("storyboards").format(panels=("PANEL " if len(boards_used) == 1 else "PANELS ") + names))
    faces = [(ck, sc.face_panels(ck)) for ck in present if sc.face_panels(ck) and sc.chars[ck].get("face")]
    if faces and cards:
        out.append(sc.block("faces_cards").format(face_list="; ".join(
            (f"PANEL {ns[0]} is" if len(ns) == 1 else "PANELS " + " and ".join(map(str, ns)) + " are") + f" {sc.name(ck)}'s face" for ck, ns in faces)))
    elif faces:
        def pl(ns):
            return f"PANEL {ns[0]} is" if len(ns) == 1 else "PANELS " + " and ".join(map(str, ns)) + " are"
        out.append(sc.block("faces").format(
            face_list="; ".join(f"{pl(ns)} {sc.name(ck)}'s face" for ck, ns in faces),
            face_descriptions="; ".join(f"{sc.name(ck)}: " + (f"{sc.chars[ck]['age']}, " if sc.chars[ck].get('age') else "")
                                        + sc.chars[ck]['face'].rstrip('.') for ck, _ in faces)))
    t, plist, plen = 0.0, [], []
    for i, p in enumerate(parts, 1):
        d = part_film(p)
        plist.append(f"PART {i} {p.get('title', '').upper()} {fmt(t)}-{fmt(t + d)}")
        plen.append(f"part {i} is {d:g} s")
        t += d
    out.append(sc.block("clock").format(film=film, n_parts=len(parts), part_list="; ".join(plist), part_lengths=", ".join(plen)))
    hook = take.get("hook") or (sc.scene.get("hook") if ti == 0 else "")
    if hook:
        out.append(sc.block("hook").format(hook=sent(hook)))
    if cards:
        out.append(sc.block("cards_header"))
        talk = {s_["voice"]["who"] for p_ in parts for s_ in p_.get("shots", []) if s_.get("voice")}
        for ck in present:
            out.append(character_card(sc, ck, ck in talk))

    style_reg = "action" if action else "quiet"
    style = look[style_reg]["kling_style"]
    if not any(p.get("effects") or any("spell" in str(s).lower() for s in p.get("shots", [])) for p in parts):
        mark = f"reminiscent of {look['reminiscent_of']}."
        if mark in style:
            style = style[: style.index(mark) + len(mark)]
    place = sc.places.get(parts[0].get("place", sc.scene.get("place")) if parts else sc.scene.get("place"), {})
    has_fx = any(p.get("fx") or p.get("effects") for p in parts)
    detail = look[style_reg].get("style_detail", "")
    if not has_fx:
        detail = re.sub(r"\s*EFFECTS: .*?(?= [A-Z][A-Z ]+:|$)", "", detail)
        detail = re.sub(r";?\s*when magic appears[^.]*\.", ".", detail)
        detail = strip_magic(detail)
    if detail:
        style = f"Reminiscent of {look['reminiscent_of']}."
    if action and "quiet" in regs and look["quiet"].get("style_detail"):
        detail += " IN THE QUIET PARTS: " + look["quiet"]["style_detail"]
    out.append(sc.block("look").format(style=style, detail=detail, grain="" if look.get("film_grain") else ", no film grain",
                                       light=place.get("light", "clear light").rstrip(".")))
    palette = [sc.chars[ck].get("colors") for ck in present if sc.chars[ck].get("colors")]
    palette += [pl.get("colors") for pl in sc.places.values() if pl.get("colors")]
    if cards:
        pls = [pl.get("colors") for pl in sc.places.values() if pl.get("colors")]
        out.append(sc.block("on_model").format(places=(", and the place in " + "; ".join(pls)) if pls else ""))
    elif palette:
        out.append(sc.block("one_hand").format(palette="; ".join(palette)))
    out.append(sc.block("detail"))
    mk = [] if cards else [f"{sc.name(ck)}: {sc.chars[ck]['identity'].rstrip('.')}" for ck in present if sc.chars[ck].get("identity")]
    if mk:
        out.append(sc.block("identity").format(markers="; ".join(mk)))
    out.append(sc.block("acting")[look.get("acting_style", "film")])
    out.append(sc.block("composition"))
    hts = [] if cards else [f"{sc.name(ck)}: {sc.chars[ck]['height'].rstrip('.')}" for ck in present if sc.chars[ck].get("height")]
    if hts:
        out.append(sc.block("sizes").format(heights="; ".join(hts)))
    out.append(sc.block("colour_light").format(light=place.get("light", "the scene light").rstrip(".")))
    if look.get("compositing"):
        out.append(sc.block("compositing").format(compositing=look["compositing"]))
    if "quiet" in regs or any(s.get("voice") or s.get("label") == "HELD" for p in parts for s in p.get("shots", [])):
        out.append(sc.block("holds"))
    world = sc.scene.get("world") or (place.get("line") and f"{place['line']}.")
    if world and place.get("weather") and str(place["weather"]).strip().lower() not in ("none", "still"):
        world = sent(world) + " WEATHER, never still: " + sent(place["weather"])
    if world:
        pn = [str(n) for n in (sc.place_panel(p.get("place", sc.scene.get("place"))) for p in parts) if n]
        out.append(sc.block("world").format(world=sent(world) + (f" The place looks exactly like PANEL {pn[0]}." if pn else "")))
    sides = sc.scene.get("sides", {})
    side_txt = f"{sides.get('left', '')} on the LEFT, {sides.get('right', '')} on the RIGHT"
    if action:
        rules_list = list(sc.block("fight_staging")) + list(sc.scene.get("fight_rules", []))
        out.append("HOW THE FIGHT IS STAGED: " + " ".join(f"{i}. {r.format(sides=side_txt)}" for i, r in enumerate(rules_list, 1)))
    pats = [PATTERNS[k] for k in active_patterns(sc) if k in PATTERNS]
    regs = {p.get("register", "action") for p in parts}
    pats = [x for x in pats if x.get("register") == "all" or x.get("register") in regs][:rules.get("max_patterns", 8)]
    if pats:
        out.append("FIGHT GRAMMAR (how the action reads, from the anime this film is reminiscent of): "
                   + " ".join(f"{i}. {x['rule']}" for i, x in enumerate(pats, 1)))
    hits = any(s.get("type") in rules["hit_types"] for p in parts for s in p.get("shots", []))
    if hits:
        out.append("FORCE AND WEIGHT (every attack and every block): " + " ".join(f"{i}. {r}" for i, r in enumerate(sc.block("force"), 1)))
        arcs = sc.scene.get("swing_arcs", style_profile(sc).get("swing_arcs"))
        if arcs:
            out.append(f"SWING ARCS: {sent(str(arcs))}")
    styles = [f"{sc.name(ck)}: {str(sc.chars[ck]['fighting_style']).rstrip('.')}" for ck in present if sc.chars[ck].get("fighting_style")]
    if hits and styles and not cards:   # cards carry it per character
        out.append("FIGHTING STYLES (each fighter keeps their own in every exchange): " + "; ".join(styles) + ".")
    masses = [f"{sc.name(ck)}: {sc.chars[ck]['physicality'].rstrip('.')}" for ck in present if sc.chars[ck].get("physicality")]
    if action or masses:
        phys = list(sc.block("physicality"))
        mass_line = phys.pop(0).format(masses="; ".join(masses)) if masses else phys.pop(0) and None
        if cards:   # masses live in the cards; secondary motion, breath and contact are said by CLOTH and FORCE
            mass_line = None
            phys = [x for x in phys if not x.startswith(("SECONDARY MOTION", "BREATH", "CONTACT"))]
        out.append("PHYSICALITY: " + " ".join(f"{i}. {r}" for i, r in enumerate(([mass_line] if mass_line else []) + phys, 1)))
    ex = sc.scene.get("exaggeration") or ("extreme" if look.get("exaggerated") else rules.get("exaggeration_default", "strong"))
    if action:
        exa = sc.block("exaggeration")[ex]
        if cards:
            exa = re.sub(r"\s*Faces and designs stay[^.]*\.(\s*only the bodies and the motion are pushed\.)?|;\s*only the bodies and the motion are pushed", "", exa, flags=re.I)
        out.append(exa)
    if hits:
        out.append(sc.block("impacts"))
    # damage, cloth, skin, particles, effects
    dmg = sc.scene.get("damage") or ("stylized" if "power_bands" in rules and scene_power(sc, rules) >= 70
                                     else rules.get("damage_default", "light"))
    if action:
        dm = FX["damage"]["levels"].get(dmg, FX["damage"]["levels"]["light"]) + " " + FX["damage"]["persist"]
        mats = sc.scene.get("damage_materials", [])
        if mats:
            dm += " " + cap("; ".join(FX["damage"]["materials"][m] for m in mats if m in FX["damage"]["materials"])) + "."
        out.append(dm)
        for ck in present:
            cr = sc.chars[ck].get("creature")
            if cr:
                lvl = cr.get("level", sc.scene.get("creature_damage", "stylized"))
                blood = cr.get("blood", "dark ichor")
                out.append(FX["damage"]["creature_levels"].get(lvl, FX["damage"]["creature_levels"]["stylized"]).format(
                    name=sc.name(ck), nature=cr.get("nature", "a creature").rstrip("."),
                    damage=cr.get("damage", "it tears, cracks or splits").rstrip("."),
                    blood=blood, blood_cap=cap(blood), material=cr.get("material", "its body")))
    garments, mats_used = [], []
    for ck in present:
        for g in sc.chars[ck].get("outfit", []):
            m = g.get("material") or ""
            garments.append(f"{sc.name(ck)}'s {g['garment']}" + (f" ({m})" if m else f" ({g.get('moves', '')})"))
            if m in FX["cloth"]["materials"] and m not in mats_used:
                mats_used.append(m)
    cl = FX["cloth"]["rule"]
    if mats_used:
        cl += " Materials: " + "; ".join(f"{m}: {FX['cloth']['materials'][m]}" for m in mats_used) + "."
    if garments and not cards:
        cl += " Garments: " + "; ".join(garments) + "."
    out.append(cl)
    bl = [f"{sc.name(ck)}'s {g['garment']}" + (f" in flat {g['colour']}" if g.get("colour") else "")
          for ck in present for g in sc.chars[ck].get("outfit", []) if g.get("layer") == "base"]
    if bl:
        out.append(FX["base_layer"].format(list="; ".join(bl)))
    if any(s_.get("wound") for p_ in parts for s_ in p_.get("shots", [])):
        out.append(FX["wound"]["rule"])
    out.append(FX["cloth"]["hair"])
    out.append(FX["skin"]["rule"])
    bodies_ = [f"{sc.name(ck)}: {sc.chars[ck]['body'].rstrip('.')}" for ck in present if sc.chars[ck].get("body")]
    out.append(FX["body"]["rule"] + (" " + "; ".join(bodies_) + "." if bodies_ and not cards else ""))
    pts = sc.scene.get("particles", [])
    if pts:
        out.append("PARTICLES: " + "; ".join(f"{p_}: {FX['particles'][p_]}" for p_ in pts if p_ in FX["particles"]) + ". " + FX["particles"]["variety"])
    custom = sc.scene.get("effects_custom") or {}
    used_fx = []
    for p_ in parts:
        for k in p_.get("fx", []):
            if k not in used_fx:
                used_fx.append(k)
    if used_fx:
        out.append("EFFECTS (exactly as described, at the size written in the shot): " + "; ".join(
            f"{k.upper().replace('-', ' ')}: {custom.get(k) or FX['effects'].get(k, '')}" for k in used_fx) + ".")
    if action:
        out.append(power_text(sc, rules) if "power_bands" in rules else
                   sc.block("epic")[sc.scene.get("intensity", rules.get("intensity_default", "epic"))])
    out.append(sc.block("cuts_short" if cards else "cuts"))
    if action:
        out.append(sc.block("positioning_short" if cards else "positioning"))
    for reg in ("action", "quiet"):
        if reg in regs:
            cam = sc.block("camera")[reg]
            if cards:
                cam = cam.replace(" It always stays on one side of the line between the sides.", "")
            out.append(cam if len(regs) == 1 else f"In the {reg} parts, " + cam[0].lower() + cam[1:])
    rh = [sc.block("rhythm")[r] for r in ("action", "quiet") if r in regs]
    cats = ("impact_frames", "smears", "speed_lines", "flash_frames", "silhouettes")
    motion_bits = [sc.block("allow")[k] for k in cats if k in allow]
    motion_bits += [sc.block("disallowed")[k] for k in cats if k not in allow]
    out.append(" ".join(rh + motion_bits))
    if action:
        out.append(sc.block("motion"))
    devs = []
    for p in parts:
        pre = sc.preset(p.get("register", "action"))
        for d in p.get("devices", []):
            dev = next((x for x in pre[p.get("register", "action")]["devices"] if x["id"] == d), None)
            if dev and dev["name"] not in [x[0] for x in devs]:
                devs.append((dev["name"], re.split(r"[;:]", dev["how"])[0].rstrip(".")))
    for reg in sorted(regs):
        flow = sc.preset(reg)[reg]["kling_flow"]
        if not has_fx:
            flow = "; ".join(c for c in re.split(r";\s*", flow.rstrip(".")) if not re.search(r"spell|magic|energy|aura|psychic", c, re.I)) + "."
        out.append(f"DIRECTION ({reg}): " + flow)
    if devs:
        out.append("SIGNATURE DEVICES: " + "; ".join(f"{n}: {h}" for n, h in devs) + ".")
    if not cards:
        out.append("CHARACTERS: each character's own acting below overrides the show's general acting.")
    for ck in ([] if cards else present):
        c = sc.chars[ck]
        who = c.get("who")
        if not who and isinstance(c.get("acting"), dict):
            a = c["acting"]
            who = " ".join(sent(x) for x in (a.get("posture"), a.get("moves"), a.get("emotion") and f"emotion shows as {a['emotion']}",
                                                a.get("effort") and f"effort shows in {a['effort']}", a.get("never") and f"never {a['never']}") if x)
        if who:
            out.append(f"WHO {c['name'].upper()} IS: {who}")
    speakers = {s["voice"]["who"] for p in parts for s in p.get("shots", []) if s.get("voice")}
    if speakers or (not cards and any(sc.chars[ck].get("silent") for ck in present)):
        vl = " ".join(f"{sc.name(ck).upper()}: {sc.chars[ck].get('voice', 'a clear natural voice').rstrip('.')}." for ck in speakers if ck in sc.chars)
        silent = "; ".join(f"{sc.name(ck)} ({sc.chars[ck]['silent'].rstrip('.')})" for ck in present if ck not in speakers and sc.chars[ck].get("silent"))
        out.append(sc.block("voices").format(voice_list=vl, silent=silent or "no one").strip())
    if not speakers:
        out.append(sc.block("no_dialogue"))
    out.append(sc.block("audio").format(music="" if sc.scene.get("music") else "; no music", audio_extra=(" " + sent(sc.scene["audio"])) if sc.scene.get("audio") else ""))
    for r in sc.scene.get("extra_rules", []):
        out.append(f"{r['title'].upper()}: {r['text']}")
    con = sc.block("constraints").format(props="; ".join(sc.scene.get("props", [])) or "every object keeps its count")
    if cards:
        con = re.sub(r" the camera is 30 degrees or more off the line of the action;| things of one kind differ in size, spacing and direction \([^)]*\);", "", con)
    out.append(con)

    st = states(sc)
    t = 0.0
    for pi, p in enumerate(parts):
        d = part_film(p)
        L = [f"=== PART {pi + 1} of {len(parts)}: {p.get('title', '').upper()}, {fmt(t)}-{fmt(t + d)} s ==="]
        ctx = sent(p.get("context", ""))
        if p.get("purpose"):
            ctx += " " + sent(re.sub(r"^This part exists to show", "This part exists for one thing:", p["purpose"]))
        if ctx.strip():
            L.append("CONTEXT: " + ctx.strip())
        if p.get("composition"):
            L.append("COMPOSITION: " + sent(p["composition"]))
        here = p.get("in_frame", []) + p.get("enters", [])
        im = []
        for ck in here:
            n = sc.char_panel(ck)
            if n:
                im.append(f"PANEL {n} is {sc.name(ck)}" + (", who enters during this part" if ck in p.get("enters", []) else ""))
        ff = p.get("first_frame") or {}
        if ff.get("storyboard") and sc.panel_num(ff["storyboard"]):
            im.append(f"PANEL {sc.panel_num(ff['storyboard'])} is the storyboard frame for the first frame of this part")
        pn = sc.place_panel(p.get("place", sc.scene.get("place")))
        if pn:
            im.append(f"PANEL {pn} is the place: take the place only, no figures from it")
        absent = [str(sc.char_panel(ck)) for ck in sc.chars if ck not in here and sc.char_panel(ck)]
        shot_boards = {s.get("storyboard") for s in p.get("shots", []) if s.get("storyboard")}
        for kk in sorted(shot_boards - {ff.get("storyboard")}):
            if sc.panel_num(kk):
                im.append(f"PANEL {sc.panel_num(kk)} is a storyboard frame for a shot in this part")
        absent += [str(i) for i, x in enumerate(sc.plist, 1) if x.get("kind") == "storyboard"
                   and x.get("key") != ff.get("storyboard") and x.get("key") not in p.get("extra_panels", [])
                   and x.get("key") not in shot_boards]
        txt = "INPUT MAP: " + ". ".join(im) + "."
        if absent:
            al = absent[0] if len(absent) == 1 else ", ".join(absent[:-1]) + " and " + absent[-1]
            txt += f" PANEL{'S' if len(absent) > 1 else ''} {al} {'are' if len(absent) > 1 else 'is'} NOT used in this part."
        L.append(txt)
        fl = [f"{sc.name(ck)} exactly as PANEL{'S' if len(sc.face_panels(ck)) > 1 else ''} {' and '.join(map(str, sc.face_panels(ck)))}"
              for ck in here if sc.face_panels(ck)]
        if fl:
            L.append("FACES IN THIS PART: " + "; ".join(fl) + ", in every shot, at every distance.")
        bodies = []
        for ck in here:
            before, during = st[(ti, pi)][ck]
            hold = (p.get("holding") or {}).get(ck)
            if not sc.chars[ck].get("main", True) and before == sc.chars[ck].get("start_state", "unhurt") and not hold and not during:
                continue
            b = f"{sc.name(ck)}: {before}" + (f", {hold}" if hold else "") + (f"; during this part: {during}" if during else "")
            bodies.append(b)
        L.append("BODIES IN THIS PART: " + "; ".join(bodies) + ".")
        if p.get("positions"):
            L.append("POSITIONS: " + sent(p["positions"]))
        if p.get("camera_rule"):
            L.append("CAMERA RULE: " + sent(p["camera_rule"]))
        if ff:
            fft = (f"exactly PANEL {sc.panel_num(ff['storyboard'])}" if ff.get("storyboard") and sc.panel_num(ff["storyboard"]) else "")
            if ff.get("text"):
                fft = (fft + ": " if fft else "") + ff["text"].rstrip(".")
            L.append("FIRST FRAME: " + sent(fft) + (f" Meaning: {sent(ff['meaning'])}" if ff.get("meaning") else ""))
        shots = []
        tt = t
        for s in p.get("shots", []):
            dd = float(s.get("dur", 0))
            label = (s.get("label", "") + ". ") if s.get("label") else ""
            if s.get("storyboard") and sc.panel_num(s["storyboard"]):
                label = f"Storyboard PANEL {sc.panel_num(s['storyboard'])}. " + label
            ft = framing_text(s)
            framing = (cap(ft) + ": ") if ft else ""
            body = shot_text(sc, s, rules)
            if "close" in ft.lower():   # close-ups drift to generic faces: point at the face panel
                for ck in here:
                    fp = sc.face_panels(ck)
                    n = " and ".join(map(str, fp))
                    blk = str((s.get("blocking") or {}).get(ck, "")).lower()
                    hidden = any(x in blk for x in ("back to us", "out of frame", "from behind", "back to the camera"))
                    if fp and not hidden and re.search(r"\b" + re.escape(sc.name(ck)) + r"\b", ft, re.I):
                        body += (f" Close-up detail: {sc.name(ck)}'s face is drawn with full detail exactly as PANEL{'S' if len(fp) > 1 else ''} {n}: "
                                 "the same proportions, eye shape and size, every feature and mark.")
            shots.append(f"{fmt(tt)}-{fmt(tt + dd)} | {label}{framing}{body}")
            tt += dd
        L.append("SHOTS: " + " ".join(shots))
        if p.get("order_of_events"):
            L.append("ORDER OF EVENTS, strict: " + " ".join(f"{i}. {sent(e)}" for i, e in enumerate(p["order_of_events"], 1)))
        light = place.get("light", "")
        pl = sc.places.get(p.get("place", sc.scene.get("place")), {})
        if p.get("lighting") or pl.get("light", light) != light:
            L.append("LIGHTING: Lock: " + sent("; ".join(x for x in (pl.get("light", light).rstrip("."), p.get("lighting", "").rstrip(".")) if x)))
        else:
            L.append("LIGHTING: Lock: as in the LOOK block.")
        if p.get("sound"):
            L.append("SOUND WAVE: " + sent("; ".join(p["sound"])))
        rr = list(p.get("rules", []))
        rr.insert(0, f"{len(here)} character{'s' if len(here) != 1 else ''}, each once per shot")
        if d:
            rr.append(f"this part gets its full {d:g} seconds and is never shortened")
        L.append("IN THIS PART: " + " ".join(sent(cap(x)) for x in rr))
        out.append("\n".join(L))
        t += d
    dropped = []
    budget = rules["prompt"].get("budget_chars", rules["prompt"]["max_chars"])
    for prefix in rules["prompt"].get("drop_order", []):
        if len("\n\n".join(out)) <= budget:
            break
        keep = [b for b in out if not b.startswith(prefix)]
        if len(keep) < len(out):
            dropped.append(prefix)
            out = keep
    sc.dropped = getattr(sc, "dropped", {})
    sc.dropped[ti] = dropped
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- lint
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
    if "windup_words" not in rules:
        return
    W, D, L, S = (re.compile(rules[k], re.I) for k in ("windup_words", "dodge_words", "lands_words", "slowmo_words"))
    def text(x):
        return " ".join(str(v) for k, v in x.items() if isinstance(v, str) and k not in ("camera", "label", "from_setpiece"))
    for ti, take in enumerate(sc.takes):
        tw = f"take {take.get('id', ti + 1)}"
        shots = [(p, si, x) for p in take.get("parts", []) for si, x in enumerate(p.get("shots", []), 1)]
        if (take.get("layout") or sc.scene.get("layout")) == "beats":
            for p, si, x in shots:
                sw = f"{tw} part {p.get('id', '?')} shot {si}"
                if not x.get("action"):
                    r.err(sw, "the beats layout writes each sub-beat from its `action:`; this one has none")
                if x.get("type") in rules["hit_types"] and not re.search(rules["beats"].get("impact_words", "x^"), str(x.get("action", "")) + " " + str(x.get("effect", "")), re.I):
                    r.warn(sw, "a hit with no stylized impact: give it one sized to the blow (a spray of sparks, a ring of dust snapping out, a wave of air through the grass)")
                if not (x.get("shot") or x.get("size")):
                    r.err(sw, "say the framing: `size:` and `angle:` (or a free `shot:` line like 'Hard cut on the swing, low angle')")
        slow = []
        for k, (p, si, x) in enumerate(shots):
            sw = f"{tw} part {p.get('id', '?')} shot {si}"
            t = text(x)
            big = x.get("type") == "release" or x.get("hit_size") == "big"
            if x.get("type") in rules["hit_types"] and big:
                before = text(shots[k - 1][2]) if k else ""
                if not (W.search(t) or W.search(before)):
                    r.err(sw, "a big blow with no load: write it (weight back, weapon cocked; it can be quick) in this shot or the one before (test v2: a chop came from nowhere)")
            if D.search(t) and not L.search(t):
                r.err(sw, "something dodges or misses here but the shot doesn't say where the blow ends up (into the ground, past a face, through a boulder)")
            if S.search(t):
                slow.append(sw)
        allow_ = scene_allow(sc, rules)
        big_ = [x for _, _, x in shots if x.get("type") in rules["hit_types"] and (x.get("hit_size") == "big" or x.get("type") == "release")]
        if big_ and ("flash_frames" in allow_ or "impact_frames" in allow_) and not any(x.get("flash") or x.get("impact_frame") for _, _, x in shots):
            r.warn(tw, "flash or impact frames are allowed for this style but no shot uses one: mark the biggest blow with `flash: true` or `impact_frame: true`, or they never appear")
        cap = rules.get("max_slowmo_per_take", 1)
        if len(slow) > cap and not take.get("earned_slowmo"):
            r.err(tw, f"{len(slow)} slow-motion moments ({', '.join(slow)}); each has to be earned: keep {cap}, or say why in the take's `earned_slowmo:`")
    if "power_bands" in rules and scene_power(sc, rules) >= 70:
        soft = re.compile(rules["power_soft_words"], re.I)
        sc0 = sc.scene
        for k in ("genre", "logline", "device", "conflict", "fight_rules"):
            m = soft.search(str(sc0.get(k, "")))
            if m:
                r.warn(f"scene.{k}", f"'{m.group(0)}' pulls the fights down, but power is {scene_power(sc, rules)} (test v2: a 'grounded' genre line gave a real-life sword fight)")
        if sc0.get("damage") in ("none", "light"):
            r.warn("scene.damage", f"'{sc0['damage']}' at power {scene_power(sc, rules)}: big blows that leave no marks read weak; stylized fits this power")


def lint(sc, rules):
    r = Report()
    for n in nulls(sc.raw):
        r.err("yaml", f"empty value at {n}: usually an unquoted comma inside {{...}}; quote the text")
    if r.errors:
        return r
    for e in sc.sp_errors:
        r.err("setpiece", e)
    for ti_, tk_ in enumerate(sc.takes, 1):
        hits_ = [s_ for p_ in tk_.get("parts", []) for s_ in p_.get("shots", []) if s_.get("type") in rules["hit_types"]]
        for s_ in hits_:
            if s_.get("hit_size") and s_["hit_size"] not in rules.get("hit_sizes", {}):
                r.err(f"take {ti_}", f"hit_size '{s_['hit_size']}' must be one of {list(rules.get('hit_sizes', {}))}")
            if s_.get("trick") and s_["trick"] not in rules.get("hit_tricks", {}):
                r.err(f"take {ti_}", f"trick '{s_['trick']}' must be one of {list(rules.get('hit_tricks', {}))}")
        sizes_ = [s_.get("hit_size", "medium") for s_ in hits_]
        if len(hits_) >= 3 and len(set(sizes_)) == 1:
            r.warn(f"take {ti_}", f"all {len(hits_)} hits are '{sizes_[0]}': fights read best as flurries of small hits around one or two big ones (hit_size)")
        if sizes_.count("big") > 2:
            r.warn(f"take {ti_}", f"{sizes_.count('big')} big hits: keep 'big' for the one or two that matter")
    pv = sc.scene.get("patterns")
    if isinstance(pv, list):
        for k in pv:
            if k not in PATTERNS:
                r.err("scene.patterns", f"unknown pattern '{k}' (see animegen.py patterns)")
    if isinstance(pv, list) and len(pv) > rules.get('max_patterns', 8):
        r.warn("scene.patterns", f"{len(pv)} patterns; only the first {rules.get('max_patterns', 8)} go into the prompt")
    elif pv == "style":
        look = (sc.scene.get("presets") or {}).get("action") or (sc.scene.get("presets") or {}).get("look")
        if look not in PROFILES:
            r.warn("scene.patterns", f"'style' but there is no style profile for '{look}' in rules/style_profiles.yaml")
    if "power_bands" in rules and sc.scene.get("intensity"):
        r.warn("scene.intensity", "replaced by power: 0-100; intensity is ignored")
    if "power" in sc.scene and not (isinstance(sc.scene["power"], (int, float)) and 0 <= sc.scene["power"] <= 100):
        r.err("scene.power", "must be a number from 0 to 100")
    if "power_bands" in rules and scene_power(sc, rules) >= 70:
        ww = re.compile(rules["power_world_words"], re.I)
        for ti_, tk in enumerate(sc.takes):
            shots_ = [x for p_ in tk.get("parts", []) for x in p_.get("shots", [])]
            hits_ = [x for x in shots_ if x.get("type") in rules["hit_types"] or x.get("setpiece")]
            if hits_ and not any(ww.search(" ".join(str(v) for v in x.values() if isinstance(v, str)) +
                                           " " + str(x.get("overrides", ""))) for x in shots_):
                r.err(f"take {ti_ + 1}", f"power {scene_power(sc, rules)}: at least one blow must break the place (a boulder bursts, the ground craters, a trench opens)")
    s0 = sc.scene
    for k in ("id", "title", "format", "presets", "sides"):
        if k not in s0:
            r.err("scene", f"missing '{k}'")
    for role in ("look", "quiet", "action"):
        key = sc.presets.get(role) or sc.presets.get("look")
        if key not in PRESETS:
            r.err("scene.presets", f"{role} preset '{key}' not found (have: {', '.join(PRESETS)})")
    if r.errors:
        return r
    allow = scene_allow(sc, rules)
    for a in allow:
        if a not in rules["restricted"]:
            r.err("scene.allow", f"'{a}' is not one of {list(rules['restricted'])}")
    if s0.get("creature_damage") and s0["creature_damage"] not in FX["damage"]["creature_levels"]:
        r.err("scene.creature_damage", f"must be one of {list(FX['damage']['creature_levels'])}")
    for ck_, c_ in sc.chars.items():
        lv = (c_.get("creature") or {}).get("level")
        if lv and lv not in FX["damage"]["creature_levels"]:
            r.err(f"character {ck_}", f"creature level must be one of {list(FX['damage']['creature_levels'])}")
    if s0.get("damage") and s0["damage"] not in FX["damage"]["levels"]:
        r.err("scene.damage", f"must be one of {list(FX['damage']['levels'])}")
    for pk_ in s0.get("particles", []):
        if pk_ not in FX["particles"]:
            r.err("scene.particles", f"'{pk_}' not in the particle library: {', '.join(k for k in FX['particles'] if k != 'variety')}")
    for mk_ in s0.get("damage_materials", []):
        if mk_ not in FX["damage"]["materials"]:
            r.err("scene.damage_materials", f"'{mk_}' not one of {list(FX['damage']['materials'])}")
    if s0.get("intensity") and s0["intensity"] not in BLOCKS["epic"]:
        r.err("scene.intensity", f"must be one of {list(BLOCKS['epic'])}")
    if s0.get("exaggeration") and s0["exaggeration"] not in BLOCKS["exaggeration"]:
        r.err("scene.exaggeration", f"must be one of {list(BLOCKS['exaggeration'])}")
    for ck, c in sc.chars.items():
        for f in ("name", "short", "look"):
            if f not in c:
                r.err(f"character {ck}", f"missing '{f}'")
        if c.get("main", True):
            if not c.get("colors"):
                r.warn(f"character {ck}", "no 'colors' (the plain colour list that keeps one hand, one line)")
            for g in c.get("outfit", []):
                if g.get("layer") and g["layer"] not in ("outer", "mid", "under", "base"):
                    r.warn(f"character {ck}", f"outfit layer '{g['layer']}' should be outer, mid, under or base")
            if c.get("creature") and not c["creature"].get("blood"):
                r.warn(f"character {ck}", "creature has no 'blood' (ink, ichor, sap, sparks...); say what runs out of it")
            if not c.get("identity"):
                r.warn(f"character {ck}", "no 'identity' (silhouette and markers that read at any distance: hair shape, a cloak, a weapon); wide shots lose characters without it")
            if not c.get("body"):
                r.warn(f"character {ck}", "no 'body' (build, proportions, head-to-body ratio); bodies drift between shots without it")
            if not c.get("outfit"):
                r.warn(f"character {ck}", "no 'outfit' (garments and materials); cloth moves generically without it")
            for g in c.get("outfit", []):
                if g.get("material") not in FX["cloth"]["materials"] and not g.get("moves"):
                    r.warn(f"character {ck}", f"outfit material '{g.get('material')}' isn't in the cloth library; add 'moves' to describe it")
            if not c.get("height"):
                r.warn(f"character {ck}", "no 'height' relative to the others (e.g. 'reaches Tilly's waist'); without a size line-up, scale drifts between shots")
            if not c.get("physicality"):
                r.warn(f"character {ck}", "no 'physicality' (weight, build, how they move and land); it drives how epic the motion feels")
            if not (c.get("who") or c.get("acting")):
                r.warn(f"character {ck}", "no 'who' or acting profile")
            fights = any(ck in (p.get("in_frame", []) + p.get("enters", [])) and p.get("register") == "action"
                         for t in sc.takes for p in t.get("parts", []))
            for key in ("face", "identity", "body", "height"):
                if re.search(r"\bPANEL\s*\d", str(c.get(key, "")), re.I):
                    r.err(f"character {ck}", f"'{key}' names a panel number; panel numbers change from take to take (the card points to the right panels itself)")
            if fights and not c.get("fighting_style"):
                r.err(f"character {ck}", "fights but has no 'fighting_style' (pace, weight of blows, how they defend: e.g. big lumbering two-handed swings vs fast, jumpy, many small strikes); without it everyone fights the same")
            if not any(x.get("char") == ck and x.get("kind", "character") == "character" for x in sc.panels):
                r.err(f"character {ck}", "no character panel on the sheet")
            if not any(x.get("char") == ck and x.get("kind") == "face" for x in sc.panels):
                r.warn(f"character {ck}", "no face panel; face close-ups lock the face in close shots")
            elif not c.get("face"):
                r.warn(f"character {ck}", "face panel but no 'face' description")
            if not c.get("age"):
                r.warn(f"character {ck}", "no 'age' (e.g. 'a young woman in her early twenties'); without it faces drift younger and more generic")
    # sheet
    keys = set()
    for i, p in enumerate(sc.panels, 1):
        w = f"sheet panel {i}"
        if p.get("kind", "character") not in ("character", "face", "place", "storyboard", "prop", "style"):
            r.err(w, f"kind '{p.get('kind')}' not one of character, face, place, storyboard, prop, style")
        if p.get("char") and p["char"] not in sc.chars:
            r.err(w, f"char '{p['char']}' not defined")
        if p.get("key"):
            if p["key"] in keys:
                r.err(w, f"duplicate key '{p['key']}'")
            keys.add(p["key"])
        img = sc.resolve(p.get("image"))
        if not img or not img.exists():
            if p.get("make"):
                r.warn(w, "image not made yet: storyboard_frames.md has its Flow prompt")
            else:
                r.err(w, f"image {p.get('image')} not found and no 'make' block")
        mk = p.get("make") or {}
        if mk:
            kt = " ".join(str(v) for v in mk.values()).lower()
            verbs = [v for v in rules["keyframe_action_verbs"] if re.search(r"\b" + re.escape(v) + r"\b", kt)]
            if verbs:
                r.err(w, f"storyboard frame describes action ({', '.join(verbs)}); frames are static positioning shots")
            if len(mk.get("in_frame", [])) > rules["keyframe"]["max_characters"]:
                r.err(w, f"storyboard frame has more than {rules['keyframe']['max_characters']} characters")
    if not any(p.get("kind") == "style" or (p.get("kind") == "place" and p.get("style")) for p in sc.panels):
        boards_on = any(sc.storyboards(t) for t in sc.takes) and any(p.get("kind") == "storyboard" for p in sc.panels)
        msg = ("no style panel: the sheet has no picture of the film's look (a `kind: style` frame, or a place panel with `style: true`). "
               "Test A: with storyboards off and no style panel, Kling drew a different show.")
        (r.warn if boards_on else r.err)("sheet", msg)
    if not sc.takes:
        r.err("takes", "no takes")
    first_hit, film_so_far, prev_part = None, 0.0, None
    prev_shot = None
    sizes = CAMERA["sizes"]
    st = states(sc)
    for ti, take in enumerate(sc.takes):
        tw = f"take {take.get('id', ti + 1)}"
        mode = take.get("mode", s0.get("mode", "kling-4.5-preview"))
        mr = rules["modes"].get(mode)
        if not mr:
            r.err(tw, f"mode '{mode}' not one of {list(rules['modes'])}")
            mr = rules["modes"]["other"]
        tp = sc.use_take(ti)
        if len(tp) > 16:
            r.warn(tw, f"its sheet has {len(tp)} panels; past about 16 they get too small to read")
        sc.active = None
        secs = take_seconds(take, rules)
        if secs > min(mr["max"], rules["take_max_seconds"]):
            r.err(tw, f"{secs}s with the sheet handle; the limit is {min(mr['max'], rules['take_max_seconds'])}s: split it into two takes")
        parts = take.get("parts", [])
        if not parts:
            r.err(tw, "no parts")
        for pi, p in enumerate(parts):
            pw = f"{tw} part {p.get('id', pi + 1)}"
            for f in ("title", "job", "register", "in_frame", "shots", "devices", "first_frame"):
                if f not in p:
                    r.err(pw, f"missing '{f}'")
            if p.get("job") and p["job"] not in rules["shot_jobs"]:
                r.err(pw, f"job '{p['job']}' is not one of {rules['shot_jobs']}")
            if not p.get("purpose"):
                r.warn(pw, "no 'purpose' ('This part exists to show ...')")
            reg = p.get("register")
            if reg not in ("quiet", "action"):
                r.err(pw, "register must be quiet or action")
                continue
            for k in p.get("fx", []):
                if k not in FX["effects"] and k not in (s0.get("effects_custom") or {}):
                    r.err(pw, f"effect '{k}' isn't in the effects library or scene.effects_custom")
            if s0.get("damage", rules.get("damage_default", "light")) == "none":
                wt = " ".join(str(v) for v in (p.get("wounds") or {}).values()) + " " + " ".join(all_part_text(p))
                if re.search(r"\bblood|bleed", wt, re.I):
                    r.err(pw, "blood is written but scene.damage is none")
            pk = p.get("place", s0.get("place"))
            if pk not in sc.places:
                r.err(pw, f"place '{pk}' not in places")
            elif not sc.places[pk].get("weather"):
                r.err(pw, f"place '{pk}' has no 'weather': give it some (a mild wind, drifting cloud, mist, rain), or `weather: none` for a deliberately still place; a still sky by accident reads flat")
            dpre = sc.preset(reg)
            ids = {d["id"] for d in dpre[reg]["devices"]}
            bad = [d for d in p.get("devices", []) if d not in ids]
            if bad:
                r.err(pw, f"unknown {reg} devices for {dpre['id']}: {bad} (have: {sorted(ids)})")
            if len(p.get("devices", [])) < rules["min_devices_per_shot"]:
                r.err(pw, f"needs at least {rules['min_devices_per_shot']} signature devices from the {reg} register")
            here = p.get("in_frame", []) + p.get("enters", [])
            for ck in here:
                if ck not in sc.chars:
                    r.err(pw, f"character '{ck}' not defined")
                elif not any(x.get("char") == ck for x in sc.panels):
                    r.err(pw, f"{sc.name(ck)} has no panel on the sheet")
            ff = p.get("first_frame") or {}
            if ff.get("storyboard") and not any(x.get("key") == ff["storyboard"] for x in sc.panels):
                r.err(pw, f"first_frame.storyboard '{ff['storyboard']}' is not a sheet panel key")
            if not ff.get("meaning"):
                r.warn(pw, "first frame has no 'meaning' (what the opening image says)")
            if d := part_film(p):
                if d > rules["part_max_seconds"]:
                    r.warn(pw, f"{d:g}s part; past {rules['part_max_seconds']}s consider splitting it")
            txt = " ".join(all_part_text(p))
            for b in rules["banned_everywhere"]:
                m = re.search(b["pattern"], txt, re.I)
                if m:
                    r.err(pw, f"banned '{m.group(0)}': {b['why']}")
            for cat, pat in rules["restricted"].items():
                m = re.search(pat, txt, re.I)
                if m and cat not in allow:
                    r.err(pw, f"'{m.group(0)}' needs scene.allow: [{cat}] (it is limited to exact moments when allowed)")
            prev_framing = None
            for si, s in enumerate(p.get("shots", [])):
                sw = f"{pw} shot {si + 1}"
                for f, allowed in (("size", sizes), ("angle", CAMERA["angles"])):
                    if s.get(f) and s[f] not in allowed:
                        r.err(sw, f"{f} '{s[f]}' not one of {allowed}")
                if prev_shot is not None and s.get("size") in sizes and prev_shot.get("size") in sizes:
                    jump = abs(sizes.index(s["size"]) - sizes.index(prev_shot["size"]))
                    same_angle = s.get("angle") and s.get("angle") == prev_shot.get("angle")
                    if (same_angle or not s.get("angle")) and jump < CAMERA["min_size_jump"] and not s.get("continues"):
                        r.err(sw, f"weak cut: {prev_shot['size']} to {s['size']} at the same angle; jump {CAMERA['min_size_jump']}+ sizes or move the camera 45 degrees or more")
                elif prev_shot is not None and not (s.get("size") and s.get("angle")):
                    r.warn(sw, "no size and angle: the checker can't confirm the cut changes perspective")
                if reg == "action" and not s.get("camera") and s.get("label") != "HELD":
                    r.warn(sw, "no camera move in an action shot (follow, track, ride-in, orbit...); the camera will sit still")
                if s.get("camera"):
                    ck_ = str(s["camera"]).partition(":")[0].strip().lower()
                    if ":" in str(s["camera"]) and ck_ not in CAMERA["moves"]:
                        r.warn(sw, f"camera '{ck_}' isn't in the move library: {', '.join(CAMERA['moves'])}")
                if reg == "action" and len(here) >= 2 and not s.get("blocking") and not s.get("cutaway") and s.get("type") != "insert" and s.get("size") not in ("close", "extreme-close", "insert"):
                    r.warn(sw, "no blocking: say where each body is (third, depth, facing, distance, stance)")
                prev_shot = s
                bt = s.get("type", "simple")
                if bt not in rules["beat_minimums"]:
                    r.err(sw, f"type '{bt}' not one of {list(rules['beat_minimums'])}")
                    continue
                dd = float(s.get("dur", 0))
                mn = {**rules["beat_minimums"], **((p.get("tuning") or {}).get("beat_minimums") or {})}[bt]
                if dd < mn:
                    r.err(sw, f"{dd:g}s is under the {mn:g}s minimum for a '{bt}' shot; the model will rush it")
                if s.get("size") in ("close", "extreme-close", "medium-close") and float(s.get("dur", 0)) >= 1.5 and \
                        not re.search(r"breath|blink|eye|wind|cloth|cloak|scarf|hair|shift|tighten|trembl|heav|sway|drift|flutter|flick|lift", " ".join(str(s.get(f, "")) for f in ("action", "anticipation", "impact", "reaction", "follow_through")).lower()):
                    r.warn(sw, "a held close-up with nothing moving (breath, eyes, cloth, wind): it will sit dead still")
                if not (s.get("framing") or s.get("size")):
                    r.err(sw, "no framing (size, angle, degrees off the line, which third)")
                elif s.get("framing") and s["framing"] == prev_framing:
                    r.warn(sw, "same framing as the shot before; never the same angle twice in a row")
                prev_framing = s.get("framing")
                if bt in rules["hit_types"]:
                    if s.get("strike") not in rules.get("strike_types", {}):
                        r.err(sw, f"a hit needs its strike named (strike: one of {', '.join(rules.get('strike_types', {}))}) so the blow matches its wind-up")
                if s.get("angle") in rules.get("pov_angles", []):
                    ov = s.get("over")
                    if not ov:
                        r.err(sw, f"a {s['angle']} shot must name whose shoulder or eyes it looks through (over: a character key)")
                    elif ov not in sc.chars:
                        r.err(sw, f"over: '{ov}' is not a character")
                    else:
                        bl = str((s.get("blocking") or {}).get(ov, "")).lower()
                        if bl and "foreground" not in bl:
                            r.err(sw, f"{sc.name(ov)} is the over-the-shoulder figure, so their blocking must put them in the foreground, back to us (it says: {bl})")
                        if prev_shot is not None and prev_shot is not s:
                            pb = str((prev_shot.get("blocking") or {}).get(ov, "")).lower()
                            if pb and re.search(r"facing (us|the camera)|centre|center|midground|background", pb) and "foreground" not in pb:
                                r.warn(sw, f"{sc.name(ov)} was {pb!r} a cut ago; putting the camera over their shoulder now moves them (test v2: the same man appeared twice)")
                if bt in rules["hit_types"]:
                    miss = [f for f in rules["hit_fields"] if not s.get(f)]
                    one_beat = s.get("action") and len(miss) == len(rules["hit_fields"])
                    if not one_beat and len(miss) < len(rules["hit_fields"]) - 1:
                        r.warn(sw, "this hit packs several actions into one shot (load, impact, reaction, follow-through); write it as one beat (`action:`) and give a real reaction its own beat")
                    if miss and not one_beat:
                        r.err(sw, f"a '{bt}' shot needs either one `action:` (one beat) or all of {rules['hit_fields']}: missing {miss}")
                    elif not one_beat and not any(re.search(r"\b" + w + r"\b", s["reaction"].lower()) for w in rules["force_words"]):
                        r.warn(sw, "the reaction doesn't move anyone (pushed, skids, thrown, buckles...): the hit will stop dead")
                    hit_txt = " ".join(str(s.get(f, "")) for f in rules["hit_fields"] + ["action"]).lower()
                    if not any(re.search(r"\b" + w + r"\b", hit_txt) for w in rules.get("place_words", [])):
                        r.warn(sw, "the place doesn't react to this hit (gravel, dust, grass, stones...): it will feel small")
                    if first_hit is None:
                        first_hit = film_so_far + sum(float(x.get("dur", 0)) for x in p["shots"][:si])
                act = str(s.get("action", ""))
                if act and bt not in ("hold", "pause", "insert"):
                    lim_ = 2 if (take.get("layout") or s0.get("layout")) == "beats" else 1   # beats: one action, its consequence clauses after ';'
                    if act.count(";") > lim_ or re.search(r"\bthen\b", act, re.I):
                        (r.err if s0.get("one_action", True) else r.warn)(sw, "one action per beat: this shot chains several ('then' or more than one ';'); split it into beats")
                    first = re.split(r";", act, 1)[0].lower()
                    names = [ck.lower() for ck in sc.chars] + [sc.name(ck).lower().replace("the ", "") for ck in sc.chars]
                    names += [str(sc.chars[ck].get("name", "")).lower() for ck in sc.chars]
                    if not any(n and n in first for n in names) and not s.get("cutaway"):
                        r.warn(sw, "the beat's first clause doesn't name who acts: say who does what, then what it does")
                bl_ = s.get("blocking") or {}
                for ck_ in bl_:
                    fs_ = str(sc.chars.get(ck_, {}).get("fighting_style", "")).lower()
                    if "head-on" in fs_ and "never" in fs_ and re.search(r"\bclash|\bblocks?\b|\btrade", act, re.I):
                        r.warn(sw, f"{sc.name(ck_)} never meets a blow head-on, but this beat says clash/block/trade: say how they deflect or slip it (test v4: the dagger blocked the sword)")
                    side_ = next((k for k, v in (s0.get("sides") or {}).items() if sc.name(ck_).lower().replace("the ", "") in str(v).lower()), None)
                    trav_ = str(bl_[ck_]).lower()
                    if re.search(r"thrown|blasted|launched|tumbl|flies|flying", act + " " + trav_, re.I) and side_:
                        wrong_ = "left to right" if side_ == "left" else "right to left"
                        if wrong_ in trav_:
                            r.err(sw, f"{sc.name(ck_)} fights from the {side_} and is thrown, but travels {wrong_}: thrown bodies fly away from whoever hit them (test v4: the kick and the flight went opposite ways)")
                w_ = s.get("wound")
                if w_:
                    if w_.get("who") not in here:
                        r.err(sw, f"wound on '{w_.get('who')}' who isn't in this part")
                    elif not (w_.get("shows") or any(g.get("layer") in ("under", "base") for g in sc.chars[w_["who"]].get("outfit", []))):
                        r.warn(sw, f"wound but {sc.name(w_['who'])} has no 'under' layer and no 'shows': say what the tear reveals")
                if s.get("storyboard") and not any(x.get("key") == s["storyboard"] for x in sc.panels):
                    r.err(sw, f"storyboard '{s['storyboard']}' is not a sheet panel key")
                if s.get("impact_frame") and "impact_frames" not in allow:
                    r.err(sw, "impact_frame: true needs scene.allow: [impact_frames]")
                if s.get("flash") and "flash_frames" not in allow:
                    r.err(sw, "flash: true needs scene.allow: [flash_frames]")
                v = s.get("voice")
                if v:
                    if v.get("who") not in here:
                        r.err(sw, f"VOICE by '{v.get('who')}' who isn't in this part")
                    if len(str(v.get("line", "")).split()) > rules["prompt"]["dialogue_max_words"]:
                        r.warn(sw, "long line; it may not fit the shot")
            film_so_far += part_film(p)
            btxt = " ".join(" ".join(str(v) for v in s.values()) for s in p.get("shots", []))
            for ck, c in sc.chars.items():
                if ck not in here and re.search(r"\b" + re.escape(c["name"]) + r"\b", btxt, re.I):
                    r.err(pw, f"{c['name']} acts in the shots but isn't in in_frame or enters")
            for ck in p.get("enters", []):
                if not re.search(r"\b" + re.escape(sc.name(ck)) + r"\b", btxt, re.I):
                    r.warn(pw, f"{sc.name(ck)} enters but no shot says when")
            last = (ti == len(sc.takes) - 1 and pi == len(parts) - 1)
            if not last:
                cut = p.get("cut_to_next") or {}
                if cut.get("reason") not in rules["cut_reasons"]:
                    r.err(pw, f"cut_to_next.reason must be one of {rules['cut_reasons']}")
            elif p.get("shots") and p["shots"][-1].get("type") != "hold":
                r.warn(pw, "the last shot usually ends on a 'hold' (a face, a figure or a result)")
            prev_part = p
        if not any(p.get("fx") or p.get("effects") for p in parts):
            mt = " ".join(" ".join(all_part_text(p)) for p in parts)
            mm = re.search(r"\b(spell|magic|aura|beam|barrier)\b", mt, re.I)
            if mm:
                r.warn(tw, f"shots mention '{mm.group(0)}' but no part has fx or effects: set them so the effect is described")
        ptxt = take_prompt(sc, ti, rules)
        for w_ in rules.get("filter_words", []):
            m = re.search(w_["pattern"], ptxt, re.I)
            if m:
                r.warn(tw, f"'{m.group(0)}' may trip Kling's content filter ({w_['why']})")
        n = len(ptxt)
        if n > rules["prompt"]["max_chars"]:
            r.err(tw, f"prompt is {n} characters; max {rules['prompt']['max_chars']}: split the take")
        elif n > rules["prompt"]["warn_chars"]:
            r.warn(tw, f"prompt is {n} characters; close to the limit")
    for f, why in (("genre", "e.g. 'grounded fantasy adventure'; tells the model what kind of film this is"),
                   ("audience", "e.g. 'adults; not a children's cartoon'; generic cute faces creep in without it"),
                   ("device", "the scene's one directing idea in a few words")):
        if not s0.get(f):
            r.warn("scene", f"no '{f}' ({why})")
    for f, why in (("goal", "what someone wants"), ("conflict", "what's in the way"), ("turn", "where it changes direction"),
                   ("outcome", "how it ends"), ("hook", "what grabs the viewer in the first seconds")):
        if not s0.get(f):
            r.warn("engagement", f"scene has no '{f}' ({why})")
    vs = s0.get("value_shift") or {}
    if vs and vs.get("from") == vs.get("to"):
        r.err("engagement", "value_shift starts and ends in the same place: the scene changes nothing")
    fh = rules["rhythm"]["first_hit_by"]
    if first_hit is not None and first_hit > fh:
        r.warn("rhythm", f"first hit at about {first_hit:.1f}s of film; aim for {fh:g}s or less")
    if not any(p.get("job") == "pause" or p.get("register") == "quiet" for t in sc.takes for p in t.get("parts", [])):
        r.warn("rhythm", "no pause or quiet part; the stillest moment should come right before the climax")
    story_checks(sc, rules, r)
    return r


# ---------------------------------------------------------------- outputs
def sheet_args(sc, ti):
    args = []
    for p in sc.use_take(ti):
        img = sc.resolve(p.get("image"))
        box = f"@{','.join(map(str, p['crop']))}" if p.get("crop") else ""
        big = p.get("big", p.get("kind") in ("storyboard", "place", "style"))
        args.append((str(img) + box if img else "MISSING", big))
    return args


def storyboard_md(sc, keyframe_tpl):
    look = sc.look()
    L = ["# Storyboard frames and panels to make", "",
         "Make each in Google Flow (free). They are static positioning frames: where everyone stands at a calm instant, never mid-action.", ""]
    n = 0
    for i, p in enumerate(sc.panels, 1):
        mk = p.get("make")
        if not mk:
            continue
        n += 1
        reg = mk.get("register", "action")
        place = sc.places.get(mk.get("place", sc.scene.get("place")), {})
        chars = "; ".join(sc.chars[ck]["look"] for ck in mk.get("in_frame", []) if ck in sc.chars)
        refs = list(dict.fromkeys(x.get("image") for x in sc.panels if x.get("char") in mk.get("in_frame", []) and x.get("image")))
        pose = " ".join(cap(sent(f"{sc.name(k)} {v}")) for k, v in (mk.get("pose") or {}).items())
        prompt = keyframe_tpl.format(
            aspect=sc.scene.get("format", {}).get("aspect", "16:9"), framing=cap(mk.get("framing", "")),
            staging=(sent(mk.get("staging", "")) + " " + pose).strip(), layers=sent(cap(mk.get("layers", ""))),
            characters=chars or "no people", place=place.get("line", ""), light=place.get("light", ""),
            keyframe_style=re.sub(r"^Style:\s*", "", look[reg]["keyframe_style"]),
            grain_clause="" if look.get("film_grain") else ", no film grain").strip()
        anchor = sc.scene.get("style_anchor")
        L += [f"## {p.get('key', f'panel {i}')}", "", "Ingredients, in this order: " + (", ".join(f"`{x}`" for x in [anchor] + refs if x) or "none")
              + ("" if anchor else " (no style anchor set: add scene.style_anchor, an approved frame, as the first ingredient)"),
              "", "```", prompt, "```", f"Save it as `{p.get('image', f'panel-{i}.png')}`.", ""]
    return "\n".join(L) + "\n" if n else ""


def plan_md(sc, rep, rules, tuning_text):
    s0 = sc.scene
    L = [f"# {s0['title']}", "", s0.get("logline", ""), "", "Drafts only: run storyboard frames in Flow and takes in Kling yourself.", "",
         "## Scene", ""]
    for f in ("goal", "conflict", "hook", "turn", "climax", "outcome"):
        if s0.get(f):
            L.append(f"- **{cap(f)}:** {s0[f]}")
    vs = s0.get("value_shift") or {}
    if vs:
        L.append(f"- **Value shift:** {vs.get('from')} → {vs.get('to')}")
    pr = sc.presets
    L += [f"- **Look:** {PRESETS[pr['look']]['reminiscent_of']}; exaggeration: {s0.get('exaggeration', rules.get('exaggeration_default'))}; "
          f"allowed: {', '.join(sorted(scene_allow(sc, rules))) or 'none'}",
          f"- **Screen sides:** {s0['sides'].get('left')} LEFT; {s0['sides'].get('right')} RIGHT", "", "## Sheet", "",
          "| Panel | Kind | What | Image |", "|---|---|---|---|"]
    for i, p in enumerate(sc.panels, 1):
        what = sc.name(p["char"]) if p.get("char") else p.get("key", p.get("place", ""))
        L.append(f"| {i} | {p.get('kind', 'character')} | {what} | {p.get('image', '(to make)')} |")
    L += ["", "## Takes", ""]
    for ti, take in enumerate(sc.takes):
        watch = list(take.get("watch", [])) + [
            "the sheet is gone within the first second and each part starts on time",
            "faces match the face panels, especially in close-ups (age, eye size, marks)",
            "sizes match the size line-up; props keep their size",
            "every cut changes perspective decisively; screen sides never flip",
            "every hit moves someone and the place reacts; no fireballs where sparks were written",
            "the look stays on style from first frame to last"]
        L += [f"### Take {take.get('id', ti + 1)}: {take.get('title', '')}", "",
              f"Film {take_film(take):g}s; generate **{take_seconds(take, rules)}s** (sheet handle and tail included).", "",
              *( [f"Dropped to fit the prompt budget: {', '.join(sc.dropped.get(ti, []))}.", ""] if getattr(sc, "dropped", {}).get(ti) else [] ),
              "What to look at when it comes back:", ""] + [f"- [ ] {w}" for w in watch] + ["",
              "| Part | Job | Purpose | Register / devices | Seconds | Cut to next |", "|---|---|---|---|---|---|"]
        posts = [(p.get("id"), x) for p in take.get("parts", []) for x in p.get("post", [])]
        tt_ = 0.0
        for p in take.get("parts", []):
            for s_ in p.get("shots", []):
                w_ = s_.get("wound")
                if w_:
                    for x in w_.get("post", ["paint the wound along the cut, blood from the blade on the impact frame, blood spreading over the next shots"]):
                        posts.append((p.get("id"), f"{tt_:.1f}s ({sc.name(w_.get('who', ''))}'s {w_.get('where', 'wound')}): {x}"))
                tt_ += float(s_.get("dur", 0))
        for p in take.get("parts", []):
            cut = p.get("cut_to_next") or {}
            L.append(f"| {p.get('id')} {p.get('title', '')} | {p.get('job')} | {p.get('purpose', '')} | {p.get('register')}: {', '.join(p.get('devices', []))} | "
                     f"{part_film(p):g} | {cut.get('reason', 'end')}{': ' + cut['why'] if cut.get('why') else ''} |")
        L.append("")
        if posts:
            L += ["Added in post (not in the prompt):", ""] + [f"- Part {pid}: {x}" for pid, x in posts] + [""]
    L += ["## Generation order", "", "1. Make any storyboard frames still missing (storyboard_frames.md) and rebuild the sheet.",
          "2. Generate the hardest take first; review its contact sheet before the rest.",
          "3. Log every reviewed take: `animegen.py log spec.yaml --take N [--part P --shot S] --verdict rushed|ok|slow|failed`.", "",
          "## Tuning in effect", "", "```", tuning_text, "```", "", "## Checks", "", "```", rep.text(), "```", ""]
    return "\n".join(L)


def manifest(sc, ti, rules, prompt=""):
    """What went into a take: set pieces and variants with their times, patterns, wording changes. Reviews score these."""
    take = sc.takes[ti]
    t = float(take.get("sheet_handle", rules["sheet_handle"]))
    items, cur = [], None
    for pi, part in enumerate(take.get("parts", [])):
        for si, s in enumerate(part.get("shots", []), 1):
            d = float(s.get("dur", 0))
            sp = s.get("from_setpiece")
            if sp and cur and cur["id"] == sp and cur["part"] == part.get("id", pi + 1) and s.get("setpiece_shot", 1) > 1:
                cur["end"] = round(t + d, 2)
                cur["shots"].append(si)
            elif sp:
                cur = {"id": sp, "part": part.get("id", pi + 1), "start": round(t, 2), "end": round(t + d, 2), "shots": [si]}
                items.append(cur)
            else:
                cur = None
            t += d
    pats = active_patterns(sc)[:rules.get("max_patterns", 8)]
    if prompt and "FIGHT GRAMMAR" not in prompt:
        pats = []
    return {"take": take.get("id", ti + 1), "layout": take.get("layout") or sc.scene.get("layout") or "topics",
            "power": scene_power(sc, rules) if "power_bands" in rules else None,
            "setpieces": items, "patterns": pats,
            "hit_tricks": [s.get("_trick") for p in take.get("parts", []) for s in p.get("shots", []) if s.get("_trick")],
            "hand_written_shots": sum(1 for p in take.get("parts", []) for s in p.get("shots", []) if not s.get("from_setpiece"))}


# ---------------------------------------------------------------------------------------------
# Beats layout (2026-12-20). Modeled on the known-good owlbear prompt: the sheet prefix, a panel map by
# position on an unnumbered sheet, one art-style line, a short anime-grammar direction paragraph, short
# character locks, shots made of timed one-action sub-beats, and a sound line. Nothing else.

ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"]


def panel_positions(sc, ti, vertical=False):
    """Where each panel sits on the unlabelled sheet, in words, using the same layout as the sheet builder."""
    panels = sc.use_take(ti)
    big = [p.get("big", p.get("kind") in ("storyboard", "place", "style")) for p in panels]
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
            what = f"a storyboard frame for {p.get('key')}"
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
    d += " " + B["physical"] + " " + B.get("continuity", "") + " " + B["camera"]
    if "power_bands" in rules:
        d += " " + power_text(sc, rules).split(" THE AIR MOVES")[0].replace("POWER ", "Power ")
    if not any(p.get("fx") or p.get("effects") for p in take.get("parts", [])):
        d = re.sub(r"\s*[^.]*\b[Ss]pells?\b[^.]*\.", "", d)
    out.append(d)
    lock = ["Character lock:"]
    for ck in present:
        c = sc.chars[ck]
        note = CHAR_NOTES.get(ck)
        if c.get("lock"):
            lock.append(f"- {cap(c.get('name', ck))}: {sent(c['lock'])}" + (f" {sent(note)}" if note else ""))
            continue
        bits = [str(x).rstrip(".") for x in (c.get("identity"), c.get("height")) if x]
        line = f"- {cap(c.get('name', ck))}: " + "; ".join(bits) + "."
        if c.get("fighting_style"):
            line += f" Fights: {sent(c['fighting_style'])}"
        lock.append(line)
    for pr in sc.scene.get("props", []) or []:
        lock.append(f"- {cap(sent(pr))}")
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
        lines = [f"Shot {pi} ({fmt_t(t)}-{fmt_t(t + dur)}s):"]
        for si, s in enumerate(shots):
            a, b = t, t + float(s.get("dur", 0))
            letter = "abcdefghijklmnopqrstuvwxyz"[si]
            fr = beat_framing(s)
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
            lines.append(f"{pi}{letter} ({fmt_t(a)}-{fmt_t(b)}s): " + (f"{fr}: " if fr else "") + act + ("" if not tail else " " + " ".join(tail)))
            t = b
        out.append("\n".join(lines))
        sounds += [x for x in p.get("sound", []) if x not in sounds]
    if sounds:
        out.append("Sound: " + "; ".join(sounds) + ".")
    return "\n".join(out) + "\n"


def fmt_t(x):
    return f"{x:.1f}".rstrip("0").rstrip(".") if x % 1 else str(int(x))
