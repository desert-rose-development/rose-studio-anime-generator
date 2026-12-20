"""Run: python3 -I tests/test_lint.py  (the example shot list passes, and known mistakes are caught)"""
import copy, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import yaml as Y
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import takes as T, tuning, story

EX = ROOT / "examples" / "bog-and-tilly"
RULES = tuning.DEFAULT_RULES
tmp = Path(tempfile.mkdtemp())
PJ = tmp / "proj"
shutil.copytree(EX, PJ)        # a copy of the example project, so tests can write next to it
SD = PJ / "episodes/ep01/weight-test"
SL = Y.safe_load((SD / "shotlist.yaml").read_text())
CAST = ["bog", "tilly", "bald"]
fails = 0


def report(name, ok, extra=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"\n   {extra}"))


def scene(mutate=None, name="shotlist.yaml"):
    d = copy.deepcopy(SL)
    if mutate:
        mutate(d)
    f = SD / name
    f.write_text(Y.safe_dump(d, sort_keys=False, allow_unicode=True))
    return T.Scene(f)


def check(name, mutate, expect, level="ERROR"):
    r = T.lint(scene(mutate), RULES)
    msgs = " | ".join(m for lvl, w, m in r.items if lvl == level)
    ok = (not r.errors) if expect == "" else expect in msgs
    report(name, ok, f"got: {msgs[:600]}")


def shots(d):
    return d["clips"][0]["shots"]


def beat(d, si, bi=0):
    return shots(d)[si]["beats"][bi]


def first(d, pred):
    """The first (shot index, beat index) whose beat matches."""
    return next((si, bi) for si, s in enumerate(shots(d)) for bi, b in enumerate(s.get("beats", [])) if pred(b))


def contact(d):
    si, bi = first(d, lambda b: b.get("type") == "contact")
    return beat(d, si, bi)


# ---- the example
sc0 = scene()
r0 = T.lint(sc0, RULES)
report("example shot list has no errors", not r0.errors, r0.text())
p0 = T.take_prompt(sc0, 0, RULES)
ok = all(k in p0 for k in ("REFERENCE SHEET.", "Panel Map:", "Art style (never changes)", "Direction (applies to every shot)",
                           "Character lock:", "Shot 1 (0-", "Single-frame white impact flash.", "Sound:")) \
    and "PANEL" not in p0 and len(p0) < RULES["prompt"]["warn_chars"]
report(f"prompt: sheet opener, panel map, art style, direction, locks, timed shots, sound ({len(p0)} chars)", ok, p0[:400])
ok = "Moves like a frog: huge springing bounds" in p0 and "Fights: fast and jumpy" in p0 and "act like real human actors" in p0 \
    and "Power 80/100" in p0 and "THE AIR MOVES" not in p0 and "exaggerated anime" not in p0
report("prompt: moves_like, fighting_style, faces, one short power line; no fight-wide weight or exaggeration rules", ok)
ok = "Rush" not in p0 and "Flurry" not in p0
report("prompt: no moment labels from the scene plan", ok)
ok = len(sc0.panels) == 4 and len(T.sheet_args(sc0, 0)) == 4
report("sheet: the cast's full-body and face images and the place, from the profiles", ok, str(sc0.panels))

# ---- old scenes are refused with a clear message
old = SD / "spec.yaml"
old.write_text("scene: {id: x}\ntakes: []\n")
try:
    T.Scene(old)
    report("an old spec.yaml is refused", False, "no error")
except SystemExit as e:
    report("an old spec.yaml is refused", "no longer supported" in str(e), str(e))
old.unlink()

# ---- words and effects
check("banned word", lambda d: beat(d, 1).update(action="the bald mercenary charges in, motion blur everywhere"), "banned")
check("flash without allow", lambda d: (d["shotlist"].update(allow=["smears"])), "allow: [flash_frames]")
check("smear without allow", lambda d: (d["shotlist"].update(allow=["flash_frames", "impact_frames"]), beat(d, 1).update(action="the bald mercenary charges in, a smear on his boots")), "needs allow: [smears]")
check("unknown effect", lambda d: shots(d)[1].update(fx=["mega-laser"]), "effects library")
check("bad hit_size", lambda d: contact(d).update(hit_size="huge"), "hit_size 'huge'")
check("filter word warns", lambda d: beat(d, 1).update(action="the bald mercenary charges, a naked blade flashing"), "content filter", "WARN")

# ---- power
check("power out of range is an error", lambda d: d["shotlist"].update(power=150), "must be a number from 0 to 100")
def _nobreak(d):
    d["shotlist"]["power"] = 85
    for s in shots(d):
        for b in s["beats"]:
            b["action"] = re.sub(r"(?i)break|broke|split|cleave|crater|trench|burst|shatter|crack|carve|gouge|smash|explod|collapse|tear|torn", "hit", b["action"])
check("high power with nothing breaking is an error", _nobreak, "must break the place")

# ---- beats
check("a beat without an action", lambda d: beat(d, 1).pop("action"), "has none")
check("one action per beat", lambda d: beat(d, 1).update(action="the bald mercenary charges in, then swings, then kicks"), "one action per beat")
check("the beat names who acts", lambda d: beat(d, 1).update(action="a blade sweeps across the gravel; dust rises"), "doesn't name who acts", "WARN")
check("a shot without a camera", lambda d: shots(d)[1].pop("camera"), "needs its `camera:`")
check("a shot without beats", lambda d: shots(d)[1].update(beats=[]), "no beats")
check("rushed beat", lambda d: beat(d, 1).update(dur=0.1), "minimum")
ok = not any("minimum" in m for lvl, w, m in T.lint(scene(lambda d: contact(d).update(dur=0.4)), RULES).items if lvl == "ERROR")
report("a 0.4 s contact cut is allowed", ok)
def _wind(d):
    for s in shots(d):
        for b in s["beats"]:
            b["action"] = re.sub(r"(?i)inhal|gathers?|wind|raise|draw|coil|cock|rear|haul|lift", "x", b["action"])
    contact(d).update(hit_size="big")
check("big blow without a load", _wind, "no load")
check("a dodge that lands nowhere", lambda d: beat(d, 1).update(action="Bog ducks"), "where the blow ends up")
def _slow(d):
    beat(d, 1)["action"] = "the bald mercenary charges, slowed to a crawl"
    beat(d, 2)["action"] = "time slows as Bog's eyes go wide"
check("two slow-motion moments in one clip", _slow, "slow-motion moments")
check("someone acts who isn't in the shot", lambda d: shots(d)[0].update(in_frame=["bald"]) or beat(d, 0).update(action="the bald mercenary's knuckles whiten as Bog watches"), "isn't in its in_frame")
check("a line by someone absent", lambda d: shots(d)[0].update(in_frame=["bald"]) or beat(d, 0).update(voice={"who": "bog", "how": "calm", "line": "Hi"}), "isn't in this shot")
check("over-the-shoulder needs whose shoulder", lambda d: shots(d)[2].update(angle="over-shoulder"), "whose shoulder")
def _thrown(d):
    si, bi = first(d, lambda b: "tumbles through the air" in b["action"])
    beat(d, si, bi)["blocking"] = {"bog": "thrown from left to right"}
check("a thrown body flies away from whoever hit it", _thrown, "thrown bodies fly away")
def _clash(d):
    b = beat(d, 1)
    b["action"] = "the bald mercenary swings and Bog blocks it with his dagger"
    b["blocking"] = {"bog": "left third"}
check("a fighter who never meets a blow head-on doesn't block", _clash, "never meets a blow head-on", "WARN")
def _rocks(d):
    b = beat(d, 1)
    b["action"] = "the bald mercenary slams into the boulder, which bursts into chunky rock blocks; dust"
    b["blocking"] = {"bog": "left third"}
_rb = T.lint(scene(_rocks), RULES)
report("'chunky rock blocks' is not a block", not any("head-on" in m for lvl, w, m in _rb.items))

# ---- place and sheet
check("weather: none is allowed", lambda d: None, "")
pl = PJ / "places/plateau.yaml"
pl_txt = pl.read_text()
pl.write_text(pl_txt.replace("  weather:", "  old_weather:"))
check("a place with no weather fails", None, "has no 'weather'")
pl.write_text(pl_txt.replace("  sheet:", "  old_sheet:"))
check("no picture of the look fails", None, "no picture of the look")
pl.write_text(pl_txt)
check("a cast member with no profile", lambda d: d["shotlist"]["cast"].append("nobody"), "no profile")

# ---- set pieces
bad, bad_b = [], {}
for sid, sp in T.SETPIECES.items():
    def _m(d, sid=sid, sp=sp):
        d["shotlist"]["cast"] = CAST
        d["clips"][0]["shots"] = [{"setpiece": sid, "why": "test", "in_frame": CAST, "slots": {c: CAST[i] for i, c in enumerate(sp.get("cast", []))}}]
    rr = T.lint(scene(_m), RULES)
    errs = [m for lvl, w, m in rr.items if lvl == "ERROR" and (" beat " in w or w == "shotlist")]
    if errs:
        bad.append(f"{sid}: {errs[:2]}")
    hit = [m for lvl, w, m in rr.items if " beat " in w and any(x in m for x in ("one action", "who acts", "stylized impact", "has none", "no load", "blow ends up"))]
    if hit:
        bad_b[sid] = hit[:2]
report(f"all {len(T.SETPIECES)} set pieces expand into valid beats", not bad, "; ".join(bad[:5]))
report("every set piece passes the beat checks (one action, who acts, impact, load)", not bad_b, str(bad_b)[:600])
def _sp(d):
    d["shotlist"]["cast"] = CAST
    shots(d).append({"setpiece": "footwork-into-strike", "why": "test", "in_frame": ["bog", "bald"], "slots": {"attacker": "bald", "target": "bog"}})
sc_sp = scene(_sp)
n0 = len(sc0.takes[0]["parts"])
mf = T.manifest(sc_sp, 0, RULES, "")
ok = len(sc_sp.takes[0]["parts"]) > n0 + 1 and all(p.get("camera_line") for p in sc_sp.takes[0]["parts"]) \
    and len(mf["setpieces"]) == 1 and mf["setpieces"][0]["id"] == "footwork-into-strike.v1" and len(mf["setpieces"][0]["shots"]) > 1
report("a set piece expands into one shot per cut, each with a camera, and is one manifest entry", ok, str(mf["setpieces"]))
check("unknown set piece", lambda d: shots(d).append({"setpiece": "nope", "why": "x"}), "unknown set piece")
check("set piece missing cast", lambda d: shots(d).append({"setpiece": "x-block", "why": "x", "slots": {"attacker": "bald"}}), "needs slot 'defender'")
check("set piece without a reason", lambda d: shots(d).append({"setpiece": "x-block", "slots": {"attacker": "bald", "defender": "bog"}}), "needs a `why:`")

# ---- tuning reaches the prompt and resets
_r2 = copy.deepcopy(RULES)
_r2["block_extra"] = {"constraints": "Scenery is fixed: rocks never move."}
_r2["character_notes"] = {"bog": "NOTE-BOG."}
T.apply_tuning(_r2)
pk = T.take_prompt(scene(), 0, _r2)
T.apply_tuning(RULES)
pk2 = T.take_prompt(scene(), 0, RULES)
ok = "Keep in mind: Scenery is fixed: rocks never move." in pk and "NOTE-BOG." in pk and "NOTE-BOG." not in pk2 and "Keep in mind" not in pk2
report("logged fixes (Keep in mind) and character notes reach the prompt and reset", ok)
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "anime-project.yaml").write_text(Y.safe_dump({"tuning": {"beat_minimums": {"exchange": 3}, "tail": 1}}))
    (d / "s").mkdir()
    s2 = copy.deepcopy(SL); s2["tuning"] = {"tail": 2}
    (d / "s/shotlist.yaml").write_text(Y.safe_dump(s2))
    eff = tuning.effective(d / "s/shotlist.yaml")
    report("project and file tuning layer in order", eff.rules["beat_minimums"]["exchange"] == 3 and eff.rules["tail"] == 2)

# ---- guide and beat cards
g = T.beats_guide(sc0, RULES)
ok = "wildly exaggerated anime" in g and "POWER" in g and "physical weight" in g and "moves_like: a frog" in g
report("the beat-writing guide carries power, weight, exaggeration and how each fighter moves", ok, g[:300])
cards = T.beat_cards(sc0, 0, RULES)
report("beat cards list every beat with its action", "### 1a" in cards and "- Action:" in cards)

# ---- build, log, plan
gen = [sys.executable, "-I", str(ROOT / "generator" / "animegen.py")]
(SD / "shotlist.yaml").write_text(Y.safe_dump(SL, sort_keys=False, allow_unicode=True))
o1 = subprocess.run(gen + ["build", str(SD / "shotlist.yaml")], capture_output=True, text=True)
o2 = subprocess.run(gen + ["build", str(SD / "shotlist.yaml")], capture_output=True, text=True)
ok = o1.returncode == 0 and all((SD / "v1" / f).exists() for f in ("prompt.txt", "sheet.png", "settings.txt", "manifest.yaml", "plan.md")) \
    and (SD / "v2" / "prompt.txt").exists() and not (SD / "v1" / "storyboard_frames.md").exists()
report("a shot list builds into v1, then v2 (nothing overwritten)", ok, o1.stdout[-400:] + o1.stderr[-400:])
mf = Y.safe_load((SD / "v1" / "manifest.yaml").read_text())
report("the manifest records the build", mf["layout"] == "shotlist" and mf["power"] == 80 and "patterns" not in mf, str(mf))
(PJ / "tuning").mkdir(exist_ok=True)
_path, _e = tuning.log_result(SD / "shotlist.yaml", "1", None, None, "ok", [], "test", "clip", thoughts=["fine"])
report("log works on a shot list (reads the newest vN build)", bool(_e.get("prompt")) and _e["take"] == 1 and len(_e["shots"]) == 18, str(_e)[:300])
rp = story.lint_scene_plan(Y.safe_load((SD / "scene.yaml").read_text()))
report("scene plan lints (story only)", not rp.errors, rp.text())
report("scene plan: shots belong in the shot list", story.lint_scene_plan({"scene_plan": {"id": "x", "title": "x", "purpose": "x", "shots": []}}).errors != [])
ok = T.take_seconds({"parts": [{"shots": [{"dur": d_} for d_ in [0.3, 0.6, 0.8, 0.4, 0.6, 0.6, 0.5, 0.5, 0.5, 1.0, 0.6, 0.5, 0.5, 0.6, 0.8, 0.8, 0.9, 1.0]]}]}, RULES) == 13
report("clip length: 11.5 s of film plus 1.5 s overhead is 13 s, not 14 (float rounding)", ok)

# ---- season and episode
_, season = story.load(EX / "season.yaml")
report("example season lints", not story.lint_season(season).errors, story.lint_season(season).text())
p, ep = story.load(EX / "episodes" / "ep01" / "episode.yaml")
report("example episode lints", not story.lint_episode(ep, p.parent).errors, story.lint_episode(ep, p.parent).text())
bad = copy.deepcopy(ep); bad["beats"] = [b for b in bad["beats"] if b["part"] != "turn"]
report("episode without a turn", any("turn" in m for _, _, m in story.lint_episode(bad, p.parent).errors))

# ---- scores and issues
try:
    sc_ok = tuning.parse_scores(["faces=7", "weight=10"]) == {"faces": 7, "weight": 10}
    try:
        tuning.parse_scores(["faces=11"]); sc_ok = False
    except SystemExit:
        pass
except SystemExit:
    sc_ok = False
report("scores parse 1-10 and reject others", sc_ok)
report("every score points at known issues", all(i in tuning.ISSUES for v in tuning.FIXES["scores"].values() for i in v))
dead = [k for k, v in tuning.FIXES["issues"].items() for t in (v.get("tuning") or {}) if t not in RULES and t != "camera"]
report("every fix's tuning names a real setting", not dead, str(dead))

shutil.rmtree(tmp)
sys.exit(1 if fails else 0)
