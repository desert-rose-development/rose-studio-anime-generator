import re
"""Run: python3 -I tests/test_lint.py  (the example passes, and known mistakes are caught)"""
import copy, shutil, sys, tempfile
from pathlib import Path
import yaml as Y
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import takes as T, tuning, story
from PIL import Image

EX = ROOT / "examples" / "bog-and-tilly"
RULES = tuning.DEFAULT_RULES
tmp = Path(tempfile.mkdtemp())
spec = Y.safe_load((EX / "episodes/ep01/plateau-ambush/spec.yaml").read_text())
for i, p in enumerate(spec["sheet"]["panels"]):   # placeholder images so the fixture needs no art
    f = tmp / f"panel{i}.png"
    Image.new("RGB", (1400, 800), (120, 140, 160)).save(f)
    p["image"] = str(f)
    p.pop("crop", None)
fails = 0


def scene(mutate=None):   # the example predates one-action beats; it opts out (one_action: false)
    d = copy.deepcopy(spec)
    if mutate:
        mutate(d)
    f = tmp / "spec.yaml"
    f.write_text(Y.safe_dump(d, sort_keys=False, allow_unicode=True))
    return T.Scene(f)


def check(name, mutate, expect, level="ERROR"):
    global fails
    r = T.lint(scene(mutate), RULES)
    msgs = " | ".join(m for lvl, w, m in r.items if lvl == level)
    ok = (not r.errors) if expect == "" else expect in msgs
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"\n   got: {msgs}"))


P = lambda d, t, p: d["takes"][t]["parts"][p]
check("example has no errors", None, "")
check("banned word", lambda d: P(d, 0, 0)["shots"][0].update(action="motion blur everywhere"), "banned")
check("flash without allow", lambda d: P(d, 0, 0)["shots"][1].update(flash=True), "allow: [flash_frames]")
check("smear without allow", lambda d: (d["scene"].update(allow=[]), P(d, 0, 0)["shots"][0].update(action="a smear on the swing")), "needs scene.allow")
check("hit without a reaction", lambda d: P(d, 0, 0)["shots"][1].pop("reaction"), "missing ['reaction']")
check("block that stops dead", lambda d: P(d, 0, 0)["shots"][1].update(reaction="Bog holds firm"), "stop dead", "WARN")
check("rushed shot", lambda d: P(d, 1, 1)["shots"][0].update(dur=0.2), "minimum")
check("character acts but isn't in the part", lambda d: P(d, 1, 2)["shots"][0].update(action="Bog nods"), "isn't in in_frame")
check("action in a storyboard frame", lambda d: next(p for p in d["sheet"]["panels"] if p.get("make"))["make"].update(staging="Bog swings his dagger"), "static positioning")
check("unknown signature device", lambda d: P(d, 0, 0).update(devices=["nope", "pov-framing"]), "unknown")
check("scene that changes nothing", lambda d: d["scene"].update(value_shift={"from": "a", "to": "a"}), "changes nothing")
check("missing cut reason", lambda d: P(d, 0, 0).pop("cut_to_next"), "cut_to_next")
check("take too long", lambda d: [s.update(dur=6) for p in d["takes"][0]["parts"] for s in p["shots"]], "split it into two takes")
check("voice by someone absent", lambda d: P(d, 1, 0)["shots"][0].update(voice={"who": "bog", "how": "calm", "line": "Hi"}), "isn't in this part")
check("hit that doesn't touch the place", lambda d: P(d, 0, 0)["shots"][1].update(reaction="Bog is pushed back", follow_through="he resets", impact="steel meets steel", anticipation="he winds up"), "place doesn't react", "WARN")
check("weak cut (same angle, one size apart)", lambda d: P(d, 0, 1)["shots"][1].update(size="wide", angle="three-quarter"), "weak cut")
check("action shot without a camera move", lambda d: P(d, 0, 2)["shots"][1].pop("camera"), "no camera move", "WARN")
check("two bodies without blocking", lambda d: P(d, 0, 2)["shots"][1].pop("blocking"), "no blocking", "WARN")
check("filter word warns", lambda d: P(d, 0, 0)["shots"][0].update(action="a naked blade flashes"), "content filter", "WARN")
check("unknown particle", lambda d: d["scene"].update(particles=["glitter-bombs"]), "particle library")
check("unknown effect", lambda d: P(d, 1, 1).update(fx=["mega-laser"]), "effects library")
check("blood with damage none", lambda d: (d["scene"].update(damage="none"), P(d, 0, 2).update(wounds={"bog": "a cut that bleeds"})), "damage is none")
check("bad creature level", lambda d: d["characters"]["bald"].update(creature={"blood": "ink", "level": "extreme"}), "creature level")
check("wound on someone absent", lambda d: P(d, 1, 0)["shots"][0].update(wound={"who": "bald", "where": "chest"}), "isn't in this part")
check("no identity warns", lambda d: d["characters"]["bog"].pop("identity"), "no 'identity'", "WARN")
check("no body warns", lambda d: d["characters"]["bog"].pop("body"), "no 'body'", "WARN")
check("impact frame without allow", lambda d: P(d, 0, 0)["shots"][1].update(impact_frame=True), "allow: [impact_frames]")
check("unknown shot storyboard", lambda d: P(d, 0, 0)["shots"][0].update(storyboard="nope"), "not a sheet panel key")
check("no audience warns", lambda d: d["scene"].pop("audience"), "no 'audience'", "WARN")
check("no height warns", lambda d: d["characters"]["bog"].pop("height"), "no 'height'", "WARN")
check("no age warns", lambda d: d["characters"]["tilly"].pop("age"), "no 'age'", "WARN")

scc = scene(lambda d: d["characters"]["bald"].update(creature={"nature": "a demon made of paper and ink", "material": "thick paper", "blood": "black ink", "damage": "it tears like thick paper", "level": "light"}))
ok = "CREATURE DAMAGE: the bald mercenary is not human" in T.take_prompt(scc, 0, RULES)
fails += not ok
print(("PASS" if ok else "FAIL") + " creature damage block")
scw = scene(lambda d: P(d, 0, 2)["shots"][1].update(wound={"who": "bog", "where": "shoulder", "shows": "his padded undershirt", "post": ["paint the wound"]}))
pw_ = T.take_prompt(scw, 0, RULES)
ok = "WOUNDS THROUGH CLOTHES" in pw_ and "showing the his padded undershirt" not in pw_ and "tears open along the line of the cut" in pw_
fails += not ok
print(("PASS" if ok else "FAIL") + " wound through clothes")
scb = scene(lambda d: d["characters"]["bog"]["outfit"].append({"garment": "fitted undershirt", "material": "light-cotton", "layer": "base", "colour": "pale grey"}))
ok = "BASE LAYER: Bog's fitted undershirt in flat pale grey" in T.take_prompt(scb, 0, RULES)
fails += not ok
print(("PASS" if ok else "FAIL") + " base layer")
scs = scene(lambda d: d["sheet"]["panels"].append({"kind": "style", "key": "style", "image": d["sheet"]["panels"][0]["image"]}))
ok = "STYLE REFERENCE: PANEL" in T.take_prompt(scs, 0, RULES)
fails += not ok
print(("PASS" if ok else "FAIL") + " style reference panel")
sc0 = scene()
p0 = T.take_prompt(sc0, 0, RULES)
ok = p0.count("Close-up detail: Tilly") == 1 and "Close-up detail: Bog" in p0 and "spells erupt" not in p0 and "barrier" not in p0
fails += not ok
print(("PASS" if ok else "FAIL") + " close-up locks hit the right faces; no magic text in a take without effects")
scn = scene(lambda d: d["takes"][0].update(storyboards=False))
pn = T.take_prompt(scn, 0, RULES)
ok = "STORYBOARD PANELS" not in pn and len(scn.use_take(0)) == 8 and "IDENTITY AT EVERY DISTANCE" in pn
fails += not ok
print(("PASS" if ok else "FAIL") + " take without storyboards: no storyboard panels, identity markers present")
sc = scene(lambda d: d["takes"][0].pop("storyboards", None))   # the full feature set, storyboards on
import copy as _copy
_big = _copy.deepcopy(RULES); _big["prompt"]["budget_chars"] = 10 ** 6   # every block present; dropping is tested on its own
p1 = T.take_prompt(sc, 0, _big)
for must in ("DAMAGE", "CLOTH:", "BODY FORM", "PARTICLES:", "OVERALL:", "Device:", "STORYBOARD PANELS:", "ACTING: the performances of film actors", "COMPOSITION:", "This part exists for one thing", "take the design only", "SIZE LINE-UP", "COLOUR UNDER LIGHT", "HOLDS AND SMALL MOTION", "multiplane", "never flickering", "CUTS: every hard cut", "POSITIONING:", "The camera rides in with", "POSITIONS: Bog", "START FRAME = REFERENCE SHEET", "FORCE AND WEIGHT", "PHYSICALITY", "POWER 80/100", "FACES IN THIS PART", "feet skidding",
             "Storyboard panels show framing", "=== PART 3 of 3", "NOT used in this part", "VOICE, BOG"):
    ok = must in p1
    fails += not ok
    print(("PASS" if ok else "FAIL") + f" take prompt contains '{must}'")
ok = "Tilly's face is drawn with full detail exactly as PANEL" in p1 and "DETAIL BY DISTANCE" in p1
import yaml as _y
ok = ok and not any("noses" in _y.safe_load(open(f))[r]["style_detail"] for f in (ROOT / "presets").glob("*.yaml") for r in ("quiet", "action"))
fails += not ok
print(("PASS" if ok else "FAIL") + " close-ups point at the face panel")
ok = ("COMPOSITING" in p1) or ("COMPOSITING" in sc.dropped.get(0, []))
fails += not ok
print(("PASS" if ok else "FAIL") + " optional blocks are kept or reported as dropped")
p1b = T.take_prompt(sc, 0, RULES)
ok = len(p1b) <= RULES["prompt"]["max_chars"]
fails += not ok
print(("PASS" if ok else "FAIL") + f" take prompt under the limit ({len(p1b)} chars)")
st = T.states(sc)
ok = "scarf torn" in st[(1, 1)]["bog"][0]
fails += not ok
print(("PASS" if ok else "FAIL") + " wounds carry forward into the next take")

_, season = story.load(EX / "season.yaml")
assert not story.lint_season(season).errors, story.lint_season(season).text()
p, ep = story.load(EX / "episodes" / "ep01" / "episode.yaml")
assert not story.lint_episode(ep, p.parent).errors
bad = copy.deepcopy(ep); bad["beats"] = [b for b in bad["beats"] if b["part"] != "turn"]
ok = any("turn" in m for _, _, m in story.lint_episode(bad, p.parent).errors)
fails += not ok
print(("PASS" if ok else "FAIL") + " episode without a turn")

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "anime-project.yaml").write_text(Y.safe_dump({"tuning": {"beat_minimums": {"exchange": 3}, "tail": 1}}))
    (d / "s").mkdir()
    s2 = copy.deepcopy(spec); s2["tuning"] = {"tail": 2}
    (d / "s/spec.yaml").write_text(Y.safe_dump(s2))
    eff = tuning.effective(d / "s/spec.yaml")
    ok = eff.rules["beat_minimums"]["exchange"] == 3 and eff.rules["tail"] == 2
    fails += not ok
    print(("PASS" if ok else "FAIL") + " project and spec tuning layer in order")

# tuning: wording overrides, character notes and scores
import tuning as TU
T.apply_tuning({"block_extra": {"faces": "EXTRA-FACES-LINE."}, "character_notes": {"tilly": "NOTE-TILLY."}})
scx = scene()
px = T.take_prompt(scx, 0, RULES)
ok = "EXTRA-FACES-LINE." in px and "NOTE-TILLY." in px
T.apply_tuning({})
ok = ok and "EXTRA-FACES-LINE." not in T.take_prompt(scene(), 0, RULES)
fails += not ok
print(("PASS" if ok else "FAIL") + " tuning: block_extra and character_notes reach the prompt and reset")
try:
    sc_ok = TU.parse_scores(["faces=7", "weight=10"]) == {"faces": 7, "weight": 10}
    try:
        TU.parse_scores(["faces=11"]); sc_ok = False
    except SystemExit:
        pass
except SystemExit:
    sc_ok = False
fails += not sc_ok
print(("PASS" if sc_ok else "FAIL") + " scores parse 1-10 and reject others")
ok = all(i in TU.ISSUES for v in TU.FIXES["scores"].values() for i in v)
fails += not ok
print(("PASS" if ok else "FAIL") + " every score points at known issues")


# set pieces: every one expands into shots that pass the house rules, and reaches the prompt and manifest
CAST = ["bog", "tilly", "bald"]
bad = []
for sid, sp in T.SETPIECES.items():
    entry = {"setpiece": sid, "why": "test", "slots": {c: CAST[i] for i, c in enumerate(sp.get("cast", []))}}
    def mut(d, entry=entry):
        d["takes"][0]["parts"][0]["shots"] = [entry]
        d["takes"][0]["parts"][0]["in_frame"] = CAST
    scx = scene(mut)
    r = T.lint(scx, RULES)
    errs = [m for lvl, w, m in r.items if lvl == "ERROR" and (w.startswith("take 1 part 1 shot") or w == "setpiece")]
    if errs or not scx.takes[0]["parts"][0]["shots"]:
        bad.append(f"{sid}: {errs[:2]}")
ok = not bad
fails += not ok
print(("PASS" if ok else "FAIL") + f" all {len(T.SETPIECES)} set pieces expand into valid shots" + ("" if ok else ": " + "; ".join(bad[:5])))
scx = scene(lambda d: d["takes"][0]["parts"][0].update(shots=[{"setpiece": "x-block", "why": "test", "slots": {"attacker": "bald", "defender": "bog"}}]) or d["scene"].update(patterns=["wounds-build"]))
px = T.take_prompt(scx, 0, RULES)
mf = T.manifest(scx, 0, RULES, px)
ok = "is driven down" in px and "Bog" in px and "FIGHT GRAMMAR" in px and mf["setpieces"][0]["id"] == "x-block.v1"
fails += not ok
print(("PASS" if ok else "FAIL") + " set piece fills its slots, reaches the prompt and the manifest")
check("unknown set piece", lambda d: d["takes"][0]["parts"][0].update(shots=[{"setpiece": "nope"}]), "unknown set piece")
check("set piece missing cast", lambda d: d["takes"][0]["parts"][0].update(shots=[{"setpiece": "x-block", "slots": {"attacker": "bald"}}]), "needs slot 'defender'")
check("unknown pattern", lambda d: d["scene"].update(patterns=["nope"]), "unknown pattern")


# card layout: every character fact once, same story
scx = scene(lambda d: d["scene"].update(layout="cards"))
pc = T.take_prompt(scx, 0, RULES)
pt = T.take_prompt(scene(), 0, RULES)
ok = "CARD BOG" in pc and "WHO BOG IS" not in pc and "IDENTITY AT EVERY DISTANCE" not in pc and pt.split("=== PART")[1] == pc.split("=== PART")[1]
fails += not ok
print(("PASS" if ok else "FAIL") + " card layout: one card per character, parts unchanged")


# weight by hit size: small hits stay quick, no freeze by default
scx = scene(lambda d: d["takes"][0]["parts"][0]["shots"][1].update(hit_size="small"))
px = T.take_prompt(scx, 0, RULES)
ok = "the exchange flows straight on" in px and "both freeze" not in px.lower()
fails += not ok
print(("PASS" if ok else "FAIL") + " hit size sets the weight; no freeze by default")

check("power out of range is an error", lambda d: d["scene"].__setitem__("power", 150), "must be a number from 0 to 100")
def _nobreak(d):
    d["scene"]["power"] = 85
    for t in d["takes"]:
        for p in t["parts"]:
            for x in p.get("shots", []):
                for k, v in list(x.items()):
                    if isinstance(v, str):
                        x[k] = re.sub(r"(?i)break|broke|split|cleave|crater|trench|burst|shatter|crack|carve|gouge|smash|explod|collapse|tear|torn", "hit", v)
                x.pop("overrides", None)
check("high power with nothing breaking is an error", _nobreak, "must break the place")

check("set piece without a reason", lambda d: d["takes"][0]["parts"][0].update(shots=[{"setpiece": "x-block", "slots": {"attacker": "bald", "defender": "bog"}}]), "needs a `why:`")
def _nowind(d):
    sh = d["takes"][0]["parts"][0]["shots"]
    for x in sh:
        for k, v in list(x.items()):
            if isinstance(v, str):
                x[k] = re.sub(r"(?i)inhal|gathers?|wind|raise|draw|coil|cock|rear|haul|lift", "x", v)
    sh[1].update(type="release", hit_size="big")
check("big blow without a load", _nowind, "no load")
def _dodge(d):
    x = d["takes"][0]["parts"][0]["shots"][0]
    for k in [k for k, v in x.items() if isinstance(v, str) and k not in ("camera", "size", "angle", "type")]:
        x.pop(k)
    x.pop("blocking", None)
    x["action"] = "Bog ducks"
check("a dodge that lands nowhere", _dodge, "where the blow ends up")
def _slow(d):
    sh = d["takes"][0]["parts"][0]["shots"]
    sh[0]["action"] = "in slow motion, " + str(sh[0].get("action", ""))
    sh[1]["action"] = "time slows; " + str(sh[1].get("action", ""))
check("two slow-motion moments in one take", _slow, "slow-motion moments")
check("weather: none is allowed", lambda d: [pl.__setitem__("weather", "none") for pl in d["places"].values()], "")
check("a place with no weather fails", lambda d: [pl.pop("weather", None) for pl in d["places"].values()], "has no 'weather'")
def _beats(d):
    d["scene"]["layout"] = "beats"
    for t in d["takes"]:
        for p in t["parts"]:
            for x in p.get("shots", []):
                x.setdefault("action", x.get("impact") or "Bog crouches")
scb = scene(_beats)
pb = T.take_prompt(scb, 0, RULES)
ok = all(k in pb for k in ("REFERENCE SHEET.", "Panel Map:", "Art style (never changes)", "Direction (applies to every shot)", "Character lock:", "1a (0-")) \
    and "PANEL " not in pb and "FORCE AND WEIGHT" not in pb and len(pb) < 12000
fails += not ok
print(("PASS" if ok else "FAIL") + f" beats layout: prefix, panel map by position, direction, locks, timed sub-beats ({len(pb)} chars)")
import copy as _c2
_r2 = _c2.deepcopy(RULES); _r2["block_extra"] = {"constraints": "Scenery is fixed: rocks never move."}
T.apply_tuning(_r2)
pk = T.take_prompt(scene(_beats), 0, _r2)
T.apply_tuning(RULES)
ok = "Keep in mind: Scenery is fixed: rocks never move." in pk
fails += not ok
print(("PASS" if ok else "FAIL") + " logged fixes reach beats prompts (Keep in mind line)")
bad = {}
for sid, sp in T.SETPIECES.items():
    def _m(d, sid=sid, sp=sp):
        d["scene"]["layout"] = "beats"; d["scene"]["one_action"] = True
        d["takes"][0]["parts"][0]["shots"] = [{"setpiece": sid, "why": "test", "slots": {c: CAST[i] for i, c in enumerate(sp.get("cast", []))}}]
    rr = T.lint(scene(_m), RULES)
    hit = [m for lvl, w, m in rr.items if (w.startswith("take 1 part 1 shot") or w == "setpiece")
           and any(x in m for x in ("one action", "who acts", "stylized impact", "has none", "framing", "no load", "blow ends up"))]
    if hit:
        bad[sid] = hit[:2]
ok = not bad
fails += not ok
print(("PASS" if ok else "FAIL") + f" every set piece passes the beats checks (one action, who acts, impact, load)" + ("" if ok else f": {bad}"))
ex_b = T.Scene(ROOT / "examples/bog-and-tilly/episodes/ep01/weight-test/spec.yaml")
rb = T.lint(ex_b, RULES)
errs_b = [m for lvl, w, m in rb.items if lvl == "ERROR" and "not found" not in m]
pbx = T.take_prompt(ex_b, 0, RULES)
ok = not errs_b and "Shot 4" in pbx and "Single-frame white impact flash." in pbx and "PANEL" not in pbx
fails += not ok
print(("PASS" if ok else "FAIL") + " beats example lints clean (bar missing images) and builds" + ("" if ok else f": {errs_b[:3]}"))
check("beats layout needs an action per sub-beat", lambda d: (_beats(d), d["takes"][0]["parts"][0]["shots"][0].pop("action")), "has none")
contact = scene(lambda d: d["takes"][0]["parts"][0]["shots"][1].update(type="contact", dur=0.4))
ok = not any("minimum" in m for lvl, w, m in T.lint(contact, RULES).items if lvl == "ERROR")
fails += not ok
print(("PASS" if ok else "FAIL") + " a 0.4 s contact cut is allowed")
shutil.rmtree(tmp)
sys.exit(1 if fails else 0)
