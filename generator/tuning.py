"""Tuning: layered settings and a results log that turns real generations into better settings.

Layers, later wins:
  1. generator defaults      rules/rules.yaml, rules/story.yaml
  2. project                 anime-project.yaml -> tuning:   (found by walking up from the spec)
  3. spec                    the spec file's top-level tuning:
  4. shot (scene specs)      a shot's tuning: (beat_minimums, tail, sheet_handle)
"""
import copy
import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES = yaml.safe_load((ROOT / "rules" / "rules.yaml").read_text())
DEFAULT_STORY = yaml.safe_load((ROOT / "rules" / "story.yaml").read_text())
PROJECT_FILE = "anime-project.yaml"
VERDICTS = ["rushed", "ok", "slow", "failed"]
ISSUES = {
    "rushed": "beat too short: raise its minimum or the beat's dur",
    "skipped": "a beat never happened: give it more time or split the shot",
    "static": "characters barely move: add physical verbs and consequences",
    "style-drift": "look drifted: check the preset's style line and the start frame",
    "faces-morph": "faces changed: less body motion in close-ups, stronger references",
    "white-streaks": "streaks or flashes: find the word that caused it and ban it",
    "black-blobs": "dark silhouettes: remove darkness words",
    "sides-flipped": "screen sides flipped: fix the start frame",
    "sheet-shown": "the reference sheet stayed on screen: trim more, or raise sheet_handle",
    "extra-limbs": "extra limbs: simplify the pose or the action",
    "wrong-character": "a character looked wrong or was missing: better references or an intro sheet",
}


def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def find_project(start):
    p = Path(start).resolve()
    for d in [p] + list(p.parents):
        if d.is_dir() and (d / PROJECT_FILE).exists():
            return d, yaml.safe_load((d / PROJECT_FILE).read_text()) or {}
    return None, {}


def project_defaults(spec_path):
    _, proj = find_project(Path(spec_path).parent)
    return dict(proj.get("defaults") or {})


class Effective:
    def __init__(self, rules, story, layers, project_dir):
        self.rules, self.story, self.layers, self.project_dir = rules, story, layers, project_dir


def split(t):
    t = dict(t or {})
    return t, t.pop("story", None)


def effective(spec_path):
    spec_path = Path(spec_path).resolve()
    pdir, proj = find_project(spec_path.parent)
    data = yaml.safe_load(spec_path.read_text()) or {}
    rules, story, layers = DEFAULT_RULES, DEFAULT_STORY, []
    for name, t in ((f"project ({pdir / PROJECT_FILE})" if pdir else None, proj.get("tuning")),
                    (f"spec ({spec_path.name})", data.get("tuning"))):
        if name and t:
            r, s = split(t)
            rules, story = deep_merge(rules, r), deep_merge(story, s)
            layers.append((name, t))
    return Effective(rules, story, layers, pdir)


def diff(a, b, path=""):
    out = []
    for k in sorted(set(a) | set(b), key=str):
        x, y = a.get(k), b.get(k)
        if isinstance(x, dict) and isinstance(y, dict):
            out += diff(x, y, f"{path}{k}.")
        elif x != y:
            out.append(f"{path}{k}: {x} -> {y}")
    return out


def describe(eff):
    lines = ["Tuning layers: defaults" + "".join(f" < {n}" for n, _ in eff.layers)]
    changes = diff(DEFAULT_RULES, eff.rules) + [f"story.{c}" for c in diff(DEFAULT_STORY, eff.story)]
    lines += [f"  {c}" for c in changes] or ["  (no changes from the defaults)"]
    return "\n".join(lines)


# ---------------------------------------------------------------- results log
def results_path(spec_path):
    pdir, _ = find_project(Path(spec_path).parent)
    return (pdir / "tuning" / "results.yaml") if pdir else Path(spec_path).parent / "results.yaml"


def log_result(spec_path, take_id, part_id, shot_idx, verdict, issues, note, clip):
    """Record how a generated take (or one part or shot of it) came out."""
    spec_path = Path(spec_path).resolve()
    if verdict not in VERDICTS:
        raise SystemExit(f"verdict must be one of {VERDICTS}")
    bad = [i for i in issues if i not in ISSUES]
    if bad:
        raise SystemExit(f"unknown issues {bad}; known: {', '.join(ISSUES)}")
    spec = yaml.safe_load(spec_path.read_text())
    take = next((t for i, t in enumerate(spec.get("takes", []), 1) if str(t.get("id", i)) == str(take_id)), None)
    if not take:
        raise SystemExit(f"no take {take_id} in {spec_path}")
    entry = {"date": datetime.date.today().isoformat(), "spec": str(spec_path), "scene": spec["scene"].get("id"),
             "take": take.get("id", take_id), "mode": take.get("mode", spec["scene"].get("mode", "kling-4.5-preview")),
             "preset": (spec["scene"].get("presets") or {}).get("look"), "verdict": verdict}
    parts = take.get("parts", [])
    if part_id:
        part = next((p for i, p in enumerate(parts, 1) if str(p.get("id", i)) == str(part_id)), None)
        if not part:
            raise SystemExit(f"no part {part_id} in take {take_id}")
        entry["part"] = part.get("id", part_id)
        if shot_idx:
            s = part["shots"][int(shot_idx) - 1]
            entry.update(shot=int(shot_idx), type=s.get("type", "simple"), dur=float(s.get("dur", 0)))
        else:
            entry["shots"] = [{"type": s.get("type", "simple"), "dur": float(s.get("dur", 0))} for s in part.get("shots", [])]
    else:
        entry["shots"] = [{"type": s.get("type", "simple"), "dur": float(s.get("dur", 0))} for p in parts for s in p.get("shots", [])]
    for k, v in (("issues", issues), ("note", note), ("clip", clip)):
        if v:
            entry[k] = v
    path = results_path(spec_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    log = yaml.safe_load(path.read_text()) if path.exists() else []
    path.write_text(yaml.safe_dump((log or []) + [entry], sort_keys=False, allow_unicode=True, width=110))
    return path, entry


def suggest(spec_or_dir, apply=False, min_samples=3):
    """Read the results log and propose timing changes; with apply, write them to anime-project.yaml."""
    start = Path(spec_or_dir)
    pdir, proj = find_project(start if start.is_dir() else start.parent)
    path = (pdir / "tuning" / "results.yaml") if pdir else (start if start.is_dir() else start.parent) / "results.yaml"
    if not path.exists():
        return "No results logged yet. After reviewing a take: animegen.py log SPEC --take N [--part P --shot S] --verdict rushed|ok|slow|failed"
    log = yaml.safe_load(path.read_text()) or []
    cur = deep_merge(DEFAULT_RULES, split(proj.get("tuning"))[0])["beat_minimums"]
    by_type = {}
    for e in log:
        rows = [e] if "type" in e else [dict(b, verdict=e["verdict"]) for b in e.get("shots", e.get("beats", []))]
        for r in rows:
            by_type.setdefault(r["type"], []).append(r)
    out, changes = [f"Results: {len(log)} logged generations ({path})", ""], {}
    out.append("Beat timing:")
    for t, rows in sorted(by_type.items()):
        n = len(rows)
        rushed = [r for r in rows if r["verdict"] == "rushed"]
        slow = [r for r in rows if r["verdict"] == "slow"]
        ok = [r for r in rows if r["verdict"] == "ok"]
        line = f"  {t}: {n} samples, {len(rushed)} rushed, {len(ok)} ok, {len(slow)} slow; minimum now {cur.get(t)}s"
        if n >= min_samples and len(rushed) / n >= 0.34:
            new = round(max([cur.get(t, 0)] + [r["dur"] for r in rushed]) + 0.5, 1)
            changes[t] = new
            line += f" -> raise to {new}s"
        elif n >= min_samples and len(slow) / n >= 0.5 and not rushed:
            new = round(max(cur.get(t, 0) - 0.5, min([r["dur"] for r in ok] or [cur.get(t, 0)]) - 0.5, 0.5), 1)
            if new < cur.get(t, 0):
                changes[t] = new
                line += f" -> lower to {new}s"
        elif n < min_samples:
            line += f" (needs {min_samples}+ samples to suggest)"
        out.append(line)
    counts = {}
    for e in log:
        for i in e.get("issues", []):
            counts[i] = counts.get(i, 0) + 1
    if counts:
        out += ["", "Recurring issues:"]
        out += [f"  {i} x{c}: {ISSUES[i]}" for i, c in sorted(counts.items(), key=lambda x: -x[1])]
    if changes:
        snippet = yaml.safe_dump({"tuning": {"beat_minimums": changes}}, sort_keys=False)
        out += ["", "Suggested tuning:", snippet]
        if apply:
            if not pdir:
                out.append("No anime-project.yaml found; add the snippet to the spec's tuning: instead.")
            else:
                proj.setdefault("tuning", {}).setdefault("beat_minimums", {}).update(changes)
                (pdir / PROJECT_FILE).write_text(yaml.safe_dump(proj, sort_keys=False, allow_unicode=True, width=110))
                out.append(f"Applied to {pdir / PROJECT_FILE}")
    else:
        out += ["", "No timing changes suggested yet."]
    return "\n".join(out)
