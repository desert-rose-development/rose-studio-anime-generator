"""Tuning: layered settings and a results log that turns real generations into better settings.

Layers, later wins:
  1. generator defaults      rules/rules.yaml, rules/story.yaml
  2. project                 anime-project.yaml -> tuning:   (found by walking up from the file)
  3. file                    the shot list's (or season's, episode's) top-level tuning:

Besides rules.yaml settings, a tuning layer can hold:
  block_extra:     {name: sentence}     a logged fix; every one goes into the prompt's "Keep in mind" line
  camera:          {min_size_jump: 3}   camera.yaml settings
  character_notes: {tilly: sentence}    added to that character's lock in every prompt

The project is the working copy; the generator repo is the baseline. `promote` writes what the project
learned into tuning/upstream/ as a proposal for the generator.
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
FIXES = yaml.safe_load((ROOT / "rules" / "fixes.yaml").read_text())
ISSUES = {k: v["why"] for k, v in FIXES["issues"].items()}
SCORES = list(FIXES["scores"])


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


def parse_scores(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            n = float(v)
        except ValueError:
            n = 0
        if k not in SCORES or not 1 <= n <= 10 or (n * 2) != int(n * 2):
            raise SystemExit(f"score must be NAME=1..10 (halves allowed) with NAME one of {SCORES}; got {it!r}")
        out[k] = int(n) if n == int(n) else n
    return out


SP_VERDICTS = ["worked", "weaker", "missing", "overdone"]


def parse_setpieces(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        if v not in SP_VERDICTS:
            raise SystemExit(f"set piece verdict must be ID=one of {SP_VERDICTS}; got {it!r}")
        out[k if "." in k else k + ".v1"] = v
    return out


def load_spec(spec_path):
    """The spec as the generator sees it: a shot list is read through its profiles and plan."""
    spec_path = Path(spec_path).resolve()
    raw = yaml.safe_load(spec_path.read_text()) or {}
    if "shotlist" not in raw:
        raise SystemExit(f"{spec_path}: not a shot list (older spec.yaml scenes are no longer supported)")
    import takes
    raw, _, _ = takes.shotlist_to_spec(raw, spec_path)
    return raw


def build_folder(spec_path, take_id, build_dir=None):
    """Where a take's prompt and manifest are: the given build, else the newest vN beside the spec, else out/."""
    import re as _re
    base = Path(spec_path).resolve().parent
    cands = [Path(build_dir)] if build_dir else sorted(
        (x for x in base.iterdir() if x.is_dir() and _re.fullmatch(r"(?:out-)?v\d+", x.name)),
        key=lambda x: int(_re.sub(r"\D", "", x.name)), reverse=True)[:1] + [base / "out"]
    for b in cands:
        for d in (b / f"clip-{take_id}", b / f"take-{take_id}", b):
            if (d / "prompt.txt").exists():
                return d
    return (Path(build_dir) if build_dir else base / "out") / f"take-{take_id}"


def snapshot_prompt(spec_path, take_id, pdir, build_dir=None):
    """Keep the exact prompt a logged take was built from, so results can be tied to wording."""
    src = build_folder(spec_path, take_id, build_dir) / "prompt.txt"
    if not src.exists() or not pdir:
        return None
    import hashlib
    txt = src.read_text()
    h = hashlib.sha1(txt.encode()).hexdigest()[:10]
    dst = pdir / "tuning" / "prompts" / f"{h}.txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        dst.write_text(txt)
    return h


def log_result(spec_path, take_id, part_id, shot_idx, verdict, issues, note, clip, scores=None, setpieces=None, thoughts=None, build_dir=None):
    """Record how a generated take (or one part or shot of it) came out."""
    spec_path = Path(spec_path).resolve()
    if verdict not in VERDICTS:
        raise SystemExit(f"verdict must be one of {VERDICTS}")
    bad = [i for i in issues if i not in ISSUES]
    if bad:
        raise SystemExit(f"unknown issues {bad}; known: {', '.join(ISSUES)}")
    spec = load_spec(spec_path)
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
    pdir, proj = find_project(spec_path.parent)
    entry["prompt"] = snapshot_prompt(spec_path, take.get("id", take_id), pdir, build_dir)
    t = (proj.get("tuning") or {})
    active = sorted(f"extra:{b}" for b in (t.get("block_extra") or {}))
    mf = build_folder(spec_path, take.get("id", take_id), build_dir) / "manifest.yaml"
    if mf.exists():
        m = yaml.safe_load(mf.read_text()) or {}
        entry["layout"] = m.get("layout", "shotlist")
        known = {x["id"] for x in m.get("setpieces", [])}
        bad = [k for k in (setpieces or {}) if k not in known]
        if bad:
            raise SystemExit(f"set pieces {bad} are not in this take's manifest ({sorted(known) or 'none'})")
    for k, v in (("scores", scores), ("setpieces", setpieces), ("thoughts", thoughts), ("issues", issues), ("note", note),
                 ("clip", clip), ("wording", active)):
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
        out += [f"  {i} x{c}: {ISSUES.get(i, i)}" for i, c in sorted(counts.items(), key=lambda x: -x[1])]
    out += score_report(log)
    patch, lessons = {}, []
    tun = proj.get("tuning") or {}
    for i, c in counts.items():
        fx = FIXES["issues"].get(i, {})
        if c < FIXES.get("min_repeats", 2):
            continue
        for b, line in (fx.get("extra") or {}).items():
            if line not in str((tun.get("block_extra") or {}).get(b, "")):
                patch.setdefault("block_extra", {})[b] = line
                lessons.append((i, c, f"add to {b}: {line}"))
        for k, v in (fx.get("tuning") or {}).items():
            if tun.get(k) != v:
                patch[k] = v
                lessons.append((i, c, f"set {k}: {v}"))
        if fx.get("advice"):
            out.append(f"  advice for {i}: {fx['advice']}")
    if changes:
        patch["beat_minimums"] = changes
        lessons += [(f"rushed {t}", "", f"beat minimum {t}: {v}s") for t, v in changes.items()]
    if patch:
        out += ["", "Suggested project tuning:", yaml.safe_dump({"tuning": patch}, sort_keys=False, allow_unicode=True, width=110)]
        if apply:
            if not pdir:
                out.append("No anime-project.yaml found; add the snippet to the spec's tuning: instead.")
            else:
                t = proj.setdefault("tuning", {}) or {}
                proj["tuning"] = t
                for k, v in patch.items():
                    if k == "block_extra":
                        be = t.setdefault("block_extra", {})
                        for b, line in v.items():
                            be[b] = (be.get(b, "") + " " + line).strip()
                    elif isinstance(v, dict):
                        t[k] = deep_merge(t.get(k) or {}, v)
                    else:
                        t[k] = v
                (pdir / PROJECT_FILE).write_text(yaml.safe_dump(proj, sort_keys=False, allow_unicode=True, width=110))
                n = add_lessons(pdir, [dict(lesson=f"{why}: {what}", status="testing", source="suggest", since=datetime.date.today().isoformat())
                                       for why, c, what in lessons])
                out.append(f"Applied to {pdir / PROJECT_FILE}; {n} lesson(s) added to tuning/lessons.yaml as 'testing'.")
    else:
        out += ["", "No changes suggested yet."]
    return "\n".join(out)


def score_report(log):
    rows = [e for e in log if e.get("scores")]
    if not rows:
        return ["", "Scores: none logged yet (log --score faces=7 --score weight=8 ...)."]
    out = ["", f"Scores (1-10) over {len(rows)} scored take(s): all / last 3"]
    avgs = {}
    for k in SCORES:
        vals = [e["scores"][k] for e in rows if k in e["scores"]]
        if vals:
            last = vals[-3:]
            avgs[k] = sum(last) / len(last)
            out.append(f"  {k:10} {sum(vals) / len(vals):4.1f} / {avgs[k]:4.1f}")
    if avgs:
        weak = min(avgs, key=avgs.get)
        out.append(f"  weakest: {weak}; log the matching issue when it shows: {', '.join(FIXES['scores'][weak])}")
    return out


# ---------------------------------------------------------------- lessons, examples, promotion


def lessons_path(pdir):
    return pdir / "tuning" / "lessons.yaml"


def load_lessons(pdir):
    p = lessons_path(pdir)
    return (yaml.safe_load(p.read_text()) or []) if p.exists() else []


def add_lessons(pdir, new):
    cur = load_lessons(pdir)
    have = {l["lesson"] for l in cur}
    new = [l for l in new if l["lesson"] not in have]
    if new:
        p = lessons_path(pdir)
        p.parent.mkdir(parents=True, exist_ok=True)
        head = ("# Project lessons: what this project has learned. Status: testing -> confirmed (or rejected) -> promoted.\n"
                "# scope: generator marks a lesson that should hold for every project; promote proposes those upstream.\n")
        p.write_text(head + yaml.safe_dump(cur + new, sort_keys=False, allow_unicode=True, width=110))
    return len(new)


def save_example(spec_path, take_id, name):
    """Copy a built take (prompt, settings, sheet, its spec section and latest scores) into the project's examples/."""
    import shutil
    spec_path = Path(spec_path).resolve()
    pdir, _ = find_project(spec_path.parent)
    src = build_folder(spec_path, take_id)
    if not (src / "prompt.txt").exists():
        raise SystemExit(f"build the spec first: {src / 'prompt.txt'} not found")
    spec = load_spec(spec_path)
    take = next((t for i, t in enumerate(spec.get("takes", []), 1) if str(t.get("id", i)) == str(take_id)), None)
    log = yaml.safe_load(results_path(spec_path).read_text()) if results_path(spec_path).exists() else []
    mine = [e for e in (log or []) if str(e.get("take")) == str(take_id) and e.get("scene") == spec["scene"].get("id")]
    scores = next((e["scores"] for e in reversed(mine) if e.get("scores")), {})
    dst = (pdir or spec_path.parent) / "examples" / name
    dst.mkdir(parents=True, exist_ok=True)
    for f in ("prompt.txt", "settings.txt"):
        if (src / f).exists():
            shutil.copy(src / f, dst / f)
    if (src / "sheet.png").exists():
        from PIL import Image
        im = Image.open(src / "sheet.png"); im.thumbnail((1280, 1280)); im.convert("RGB").save(dst / "sheet.jpg", quality=85)
    sc = spec["scene"]
    meta = {"name": name, "scene": sc.get("id"), "take": take.get("id", take_id), "preset": (sc.get("presets") or {}).get("look"),
            "power": sc.get("power"),
            "chars": len((dst / "prompt.txt").read_text()), "scores": scores,
            "average": round(sum(scores.values()) / len(scores), 1) if scores else None,
            "verdicts": [e["verdict"] for e in mine], "notes": [e["note"] for e in mine if e.get("note")],
            "worked": "", "avoid": ""}
    (dst / "example.yaml").write_text("# Fill in worked/avoid: what this example shows that should be reused, and what not to copy.\n"
                                      + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=110))
    (dst / "take.yaml").write_text(yaml.safe_dump(take, sort_keys=False, allow_unicode=True, width=110))
    return dst, meta


def promote(spec_or_dir, min_avg=8.0):
    """Write tuning/upstream/: what this project learned, as a proposal for the generator baseline."""
    import shutil
    start = Path(spec_or_dir).resolve()
    pdir, proj = find_project(start if start.is_dir() else start.parent)
    if not pdir:
        raise SystemExit("no anime-project.yaml found")
    up = pdir / "tuning" / "upstream"
    if up.exists():
        shutil.rmtree(up)
    (up / "examples").mkdir(parents=True)
    t = proj.get("tuning") or {}
    log = yaml.safe_load(results_path(pdir / "x").read_text()) if results_path(pdir / "x").exists() else []
    log = log or []
    md = [f"# Proposal for the generator from {proj.get('project', {}).get('name', pdir.name)}",
          "", f"{len(log)} logged generations, {sum(1 for e in log if e.get('scores'))} scored. "
          "Apply what holds for every project to the generator repo (rules/*.yaml, reference/lessons.md, examples/prompts/); "
          "leave the rest in the project.", ""]
    settings = {k: v for k, v in t.items() if k not in ("block_extra", "character_notes")}
    md += ["## Settings that differ from the baseline", ""]
    md += [f"- `{c}`" for c in diff(DEFAULT_RULES, deep_merge(DEFAULT_RULES, {k: v for k, v in settings.items() if k != 'camera'}))] or ["- none"]
    if settings.get("camera"):
        md.append(f"- camera: `{settings['camera']}`")
    md += ["", "## Wording changes", ""]
    for b, line in (t.get("block_extra") or {}).items():
        used = [e for e in log if f"extra:{b}" in (e.get("wording") or [])]
        sc = [sum(e["scores"].values()) / len(e["scores"]) for e in used if e.get("scores")]
        md.append(f"- **{b}** (+): {line}  \n  used in {len(used)} logged take(s)" + (f", average score {sum(sc) / len(sc):.1f}" if sc else ""))
    if not t.get("block_extra"):
        md.append("- none")
    md += ["", "## Lessons", ""]
    ls = [l for l in load_lessons(pdir) if l.get("status") == "confirmed" or l.get("scope") == "generator"]
    for l in ls:
        md.append(f"- [{l.get('status')}, {l.get('scope', 'project')}] {l['lesson']}" + (f" (evidence: {l['evidence']})" if l.get("evidence") else ""))
    if not ls:
        md.append("- none confirmed yet")
    md += ["", f"## Examples to push up (average score {min_avg}+)", ""]
    n = 0
    for ex in sorted((pdir / "examples").glob("*/example.yaml")) if (pdir / "examples").exists() else []:
        m = yaml.safe_load(ex.read_text()) or {}
        if (m.get("average") or 0) >= min_avg:
            shutil.copytree(ex.parent, up / "examples" / ex.parent.name)
            md.append(f"- `{ex.parent.name}`: {m.get('scene')} take {m.get('take')}, average {m.get('average')}; worked: {m.get('worked') or '(fill in)'}")
            n += 1
    if not n:
        md.append("- none yet: save approved takes with `animegen.py example`, then score them")
    (up / "UPSTREAM.md").write_text("\n".join(md) + "\n")
    return up / "UPSTREAM.md", n

