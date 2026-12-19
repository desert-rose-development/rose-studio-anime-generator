"""Run: python3 -I tests/test_lint.py  (checks the example passes and known mistakes are caught)"""
import copy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import animegen as a, story

EX = ROOT / "examples" / "bog-and-tilly"
base = a.Spec(EX / "episodes" / "ep01" / "plateau-ambush" / "spec.yaml")
fails = 0


def check(name, mutate, expect):
    global fails
    s = copy.deepcopy(base)
    mutate(s)
    msgs = " | ".join(m for lvl, w, m in a.lint(s).errors)
    ok = expect in msgs
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"\n   got: {msgs}"))


check("example has no errors", lambda s: None, "")
assert not a.lint(base).errors
check("action in a keyframe", lambda s: s.shots[0]["keyframe"]["pose"].update(bog="swings his dagger"), "static positioning")
check("banned word", lambda s: s.shots[2]["beats"][0].update(action="speed lines everywhere"), "banned")
check("silhouette outside a final fade", lambda s: s.shots[2].update(physics="a dark silhouette"), "banned")
check("hit without a reaction", lambda s: s.shots[0]["beats"][1].pop("reaction"), "needs weight")
check("rushed beat", lambda s: s.shots[4]["beats"][0].update(dur=1.5), "minimum")
check("character enters without an intro sheet", lambda s: s.shots[2].update(enters=["ponytail"]), "intro-sheet")
check("character acts but isn't in frame", lambda s: s.shots[5]["beats"][0].update(action="Bog nods"), "isn't in in_frame")
check("too many characters in a keyframe", lambda s: s.shots[0].update(in_frame=["bog", "tilly", "bald", "ponytail"]), "max 3")
check("unknown signature device", lambda s: s.shots[0].update(devices=["sakuga-everything", "pov-framing"]), "unknown")
check("scene that changes nothing", lambda s: s.scene.update(value_shift={"from": "safe", "to": "safe"}), "changes nothing")
check("missing cut reason", lambda s: s.shots[0].pop("cut_to_next"), "cut_to_next")

_, season = story.load(EX / "season.yaml")
assert not story.lint_season(season).errors, story.lint_season(season).text()
bad = copy.deepcopy(season); bad["setups"][0]["paid_in"] = 1
print(("PASS" if any("paid off before" in m for _, _, m in story.lint_season(bad).errors) else "FAIL") + " setup paid before planted")
bad = copy.deepcopy(season); bad["plot_points"].reverse()
print(("PASS" if any("out of order" in m for _, _, m in story.lint_season(bad).errors) else "FAIL") + " plot points out of order")
p, ep = story.load(EX / "episodes" / "ep01" / "episode.yaml")
assert not story.lint_episode(ep, p.parent).errors
bad = copy.deepcopy(ep); bad["beats"] = [b for b in bad["beats"] if b["part"] != "turn"]
print(("PASS" if any("turn" in m for _, _, m in story.lint_episode(bad, p.parent).errors) else "FAIL") + " episode without a turn")
# tuning: a shot can lower its own minimum; the project and spec layers merge in order
check("shot tuning lowers a minimum", lambda s: (s.shots[4]["beats"][0].update(dur=2.5),
      s.shots[4].update(tuning={"beat_minimums": {"forming": 2.5}})), "")
assert a.shot_rule({"tuning": {"tail": 2}}, "tail") == 2
import tempfile, yaml as Y, shutil, tuning as T
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "anime-project.yaml").write_text(Y.safe_dump({"tuning": {"beat_minimums": {"exchange": 3}, "tail": 1}}))
    (d / "s").mkdir()
    spec = Y.safe_load((EX / "episodes/ep01/plateau-ambush/spec.yaml").read_text())
    spec["tuning"] = {"tail": 2}
    (d / "s/spec.yaml").write_text(Y.safe_dump(spec))
    eff = T.effective(d / "s/spec.yaml")
    ok = eff.rules["beat_minimums"]["exchange"] == 3 and eff.rules["tail"] == 2
    print(("PASS" if ok else "FAIL") + " project and spec tuning layer in order")
    fails += not ok
sys.exit(1 if fails else 0)
