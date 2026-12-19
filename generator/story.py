"""Season and episode generators: story structure above the scene level.

season.yaml -> season bible (character arcs, plot-point map, setup/payoff ledger, episode list)
episode.yaml -> episode outline (beat sheet, scene list with value shifts) and scene spec stubs
"""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STORY = yaml.safe_load((ROOT / "rules" / "story.yaml").read_text())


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


def load(path):
    path = Path(path).resolve()
    return path, yaml.safe_load(path.read_text())


def find_nulls(x, p=""):
    out = []
    if isinstance(x, dict):
        for k, v in x.items():
            out += [f"{p}.{k}"] if v is None else find_nulls(v, f"{p}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out += find_nulls(v, f"{p}[{i}]")
    return out


# ---------------------------------------------------------------- season
def lint_season(d):
    r = Report()
    for n in find_nulls(d):
        r.err("yaml", f"empty value at {n}: quote text that contains commas")
    if r.errors:
        return r
    se = d.get("season", {})
    for f in STORY["season"]["required"]:
        if not se.get(f):
            r.err("season", f"missing '{f}'")
    eps = d.get("episodes", [])
    nums = [e.get("n") for e in eps]
    chars = d.get("characters", {})
    mains = {k: c for k, c in chars.items() if c.get("main", True)}
    if not mains:
        r.err("characters", "no main characters")
    for k, c in mains.items():
        for f in STORY["character"]["required"]:
            if not c.get(f):
                r.err(f"character {k}", f"missing '{f}' ({STORY['character']['why'][f]})")
        arc = c.get("arc") or {}
        if isinstance(arc, dict):
            if c.get("arc_type", "positive") != "flat" and arc.get("start") and arc.get("start") == arc.get("end"):
                r.err(f"character {k}", "arc start and end are the same; mark arc_type: flat if that's intended")
            for part in ("start", "midpoint", "end"):
                if not arc.get(part):
                    r.warn(f"character {k}", f"arc has no '{part}'")
        if not any(k in (e.get("focus") or []) for e in eps):
            r.warn(f"character {k}", "no episode focuses on this character")
    # plot points in order
    pts = d.get("plot_points", [])
    kinds = [p.get("kind") for p in pts]
    for need in STORY["season"]["plot_points"]:
        if need not in kinds:
            r.err("plot points", f"missing '{need}'")
    order = STORY["season"]["plot_points"]
    last_ep, last_i = 0, -1
    for p in pts:
        if p.get("kind") not in order:
            r.err("plot points", f"kind '{p.get('kind')}' not one of {order}")
            continue
        i = order.index(p["kind"])
        if p.get("episode") not in nums:
            r.err(f"plot point {p['kind']}", f"episode {p.get('episode')} is not in the episode list")
        if i < last_i or (p.get("episode", 0) < last_ep):
            r.err(f"plot point {p['kind']}", "out of order: plot points must run hook, lock-in, midpoint, dark-moment, climax, resolution")
        last_i, last_ep = i, p.get("episode", 0)
        if not p.get("pressures"):
            r.warn(f"plot point {p['kind']}", "says nothing about whose flaw or want it pressures ('pressures')")
    # setups
    for s in d.get("setups", []):
        w = f"setup '{s.get('id')}'"
        if not s.get("paid_in"):
            r.err(w, "never paid off")
        elif s.get("planted_in", 0) >= s["paid_in"]:
            r.err(w, "paid off before or in the same episode it was planted")
    # episodes
    for e in eps:
        w = f"episode {e.get('n')}"
        for f in STORY["season"]["episode_required"]:
            if not e.get(f):
                r.err(w, f"missing '{f}'")
        if not e.get("arc_beats"):
            r.warn(w, "no arc_beats: which character changes, and how?")
        for ck in (e.get("arc_beats") or {}):
            if ck not in chars:
                r.err(w, f"arc_beats names unknown character '{ck}'")
    if eps and len({e.get("register_mix") for e in eps}) == 1 and len(eps) > 3:
        r.warn("rhythm", "every episode has the same register_mix; alternate big and quiet episodes")
    return r


def season_md(d, rep):
    se = d["season"]
    L = [f"# {se['title']}", "", f"**Logline:** {se['logline']}", "", f"**Theme:** {se['theme']}", "",
         f"**Season question:** {se.get('question', '')}", "", "## Characters", ""]
    for k, c in d["characters"].items():
        arc = c.get("arc") or {}
        L += [f"### {c['name']} ({c.get('arc_type', 'positive')} arc)", "",
              f"- **Want:** {c.get('want', '')}", f"- **Need:** {c.get('need', '')}", f"- **Flaw:** {c.get('flaw', '')}",
              f"- **Wound:** {c.get('wound', '')}",
              f"- **Arc:** {arc.get('start', '')} → {arc.get('midpoint', '')} → {arc.get('end', '')}"]
        for o, rel in (c.get("relationships") or {}).items():
            L.append(f"- **With {d['characters'].get(o, {}).get('name', o)}:** {rel}")
        L.append("")
    L += ["## Plot points", "", "| Episode | Point | What | Pressures |", "|---|---|---|---|"]
    for p in d.get("plot_points", []):
        L.append(f"| {p.get('episode')} | {p.get('kind')} | {p.get('what', '')} | {p.get('pressures', '')} |")
    L += ["", "## Episodes", "", "| # | Title | A plot | B plot | Focus | Arc beats | Ending |", "|---|---|---|---|---|---|---|"]
    for e in d.get("episodes", []):
        ab = "; ".join(f"{d['characters'].get(k, {}).get('name', k)}: {v}" for k, v in (e.get("arc_beats") or {}).items())
        foc = ", ".join(d["characters"].get(k, {}).get("name", k) for k in (e.get("focus") or []))
        L.append(f"| {e['n']} | {e.get('title', '')} | {e.get('a_plot', '')} | {e.get('b_plot', '')} | {foc} | {ab} | {e.get('ending', '')} |")
    L += ["", "## Setups and payoffs", "", "| Setup | Planted | Paid off |", "|---|---|---|"]
    for s in d.get("setups", []):
        L.append(f"| {s.get('what', s.get('id'))} | ep {s.get('planted_in')} | ep {s.get('paid_in')} |")
    L += ["", "## Checks", "", "```", rep.text(), "```", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- episode
def lint_episode(d, base):
    r = Report()
    for n in find_nulls(d):
        r.err("yaml", f"empty value at {n}: quote text that contains commas")
    if r.errors:
        return r
    ep = d.get("episode", {})
    for f in STORY["episode"]["required"]:
        if not ep.get(f):
            r.err("episode", f"missing '{f}'")
    struct = ep.get("structure")
    parts = STORY["episode"]["structures"].get(struct)
    if not parts:
        r.err("episode", f"structure '{struct}' not one of {list(STORY['episode']['structures'])}")
        return r
    beats = d.get("beats", [])
    seen = [b.get("part") for b in beats]
    for p in parts:
        if p not in seen:
            r.err("beats", f"missing the '{p}' part of a {struct} episode")
    idx = [parts.index(p) for p in seen if p in parts]
    if idx != sorted(idx):
        r.err("beats", f"parts out of order; a {struct} episode runs {' → '.join(parts)}")
    scenes = {s["id"]: s for s in d.get("scenes", []) if "id" in s}
    for b in beats:
        if b.get("scene") and b["scene"] not in scenes:
            r.err(f"beat {b.get('part')}", f"scene '{b['scene']}' not in scenes")
    total = 0
    prev = None
    ups = []
    for s in d.get("scenes", []):
        w = f"scene {s.get('id')}"
        for f in STORY["episode"]["scene_required"]:
            if not s.get(f):
                r.err(w, f"missing '{f}'")
        vs = s.get("value_shift") or {}
        if vs and vs.get("from") == vs.get("to"):
            r.err(w, "value_shift doesn't change: the scene is padding; cut or merge it")
        if vs.get("direction") in ("up", "down"):
            ups.append(vs["direction"])
        total += float(s.get("est_seconds", 0))
        if prev and prev.get("register") == s.get("register") and prev.get("place") == s.get("place") \
                and set(prev.get("characters", [])) == set(s.get("characters", [])):
            r.warn(w, "same register, place and characters as the scene before; vary them or merge")
        f = s.get("file")
        if f and not (base / f).exists():
            r.warn(w, f"scene spec {f} doesn't exist yet (build with --stubs to create it)")
        prev = s
    if len(ups) > 2 and all(u == ups[0] for u in ups):
        r.warn("rhythm", "every scene moves value the same direction; alternate up and down")
    if not any(s.get("register") == "quiet" for s in d.get("scenes", [])) and len(scenes) > 2:
        r.warn("rhythm", "no quiet scene; give the viewer a breath before or after the biggest moment")
    tgt = ep.get("target_seconds")
    if tgt and total and not (0.75 * tgt <= total <= 1.25 * tgt):
        r.warn("length", f"scenes add up to about {total:.0f}s against a {tgt}s target")
    if not ep.get("ending"):
        r.err("episode", "no ending (cliffhanger, revelation, sting or quiet hook)")
    elif (ep["ending"] or {}).get("type") not in STORY["episode"]["endings"]:
        r.err("episode", f"ending.type must be one of {STORY['episode']['endings']}")
    return r


def episode_md(d, rep):
    ep = d["episode"]
    L = [f"# Episode {ep.get('n', '')}: {ep['title']}", "", f"**Logline:** {ep['logline']}", "",
         f"- **Structure:** {ep['structure']}", f"- **A plot:** {ep.get('a_plot', '')}", f"- **B plot:** {ep.get('b_plot', '')}",
         f"- **Character focus:** {', '.join(ep.get('focus', []))}", f"- **Target length:** {ep.get('target_seconds', '?')}s",
         f"- **Ending ({(ep.get('ending') or {}).get('type', '')}):** {(ep.get('ending') or {}).get('what', '')}", "",
         "## Beat sheet", "", "| Part | What happens | Scene |", "|---|---|---|"]
    for b in d.get("beats", []):
        L.append(f"| {b.get('part')} | {b.get('what', '')} | {b.get('scene', '')} |")
    L += ["", "## Scenes", "", "| Scene | Purpose | Value shift | Register | Characters | Seconds | Spec |", "|---|---|---|---|---|---|---|"]
    for s in d.get("scenes", []):
        vs = s.get("value_shift") or {}
        L.append(f"| {s['id']} | {s.get('purpose', '')} | {vs.get('from', '')} → {vs.get('to', '')} | {s.get('register', '')} | "
                 f"{', '.join(s.get('characters', []))} | {s.get('est_seconds', '')} | {s.get('file', '')} |")
    L += ["", "## Checks", "", "```", rep.text(), "```", ""]
    return "\n".join(L)


def scene_stub(d, s, season):
    """A take-based scene spec prefilled from the episode and the season's character data."""
    import tuning
    tpl = yaml.safe_load((ROOT / "schemas" / "scene-template.yaml").read_text())
    ep = d["episode"]
    sc = tpl["scene"]
    sc.update({"id": s["id"], "title": s.get("title", s["id"]), "logline": s.get("purpose", ""),
               "goal": s.get("goal", ""), "conflict": s.get("conflict", ""), "turn": s.get("turn", ""),
               "outcome": s.get("outcome", ""), "hook": s.get("hook", ""),
               "value_shift": {k: v for k, v in (s.get("value_shift") or {}).items() if k in ("from", "to")}})
    proj = tuning.project_defaults(Path(d.get("_path", ".")) / "x")
    for k in ("presets", "format", "keyframe_tool", "editor", "style_anchor"):
        src = ep.get(k) or (season or {}).get("season", {}).get(k) or proj.get(k)
        if src:
            sc[k] = src
    if s.get("place"):
        sc["place"] = s["place"]
    sch = (season or {}).get("characters", {})
    chars, panels = {}, []
    for k in s.get("characters", []):
        c = sch.get(k, {})
        chars[k] = {f: c[f] for f in ("name", "age", "identity", "height", "body", "outfit", "short", "look", "colors", "face", "physicality", "who", "voice", "silent", "creature", "main")
                    if c.get(f)} or {"name": k}
        if not chars[k].get("who") and isinstance(c.get("acting"), dict):
            chars[k]["acting"] = c["acting"]
        for r in c.get("refs", [])[:1]:
            panels.append({"kind": "character", "char": k, "image": r})
        if c.get("face_ref"):
            panels.append({"kind": "face", "char": k, "image": c["face_ref"]})
    tpl["characters"] = chars or tpl["characters"]
    if panels:
        tpl["sheet"]["panels"] = panels + [p for p in tpl["sheet"]["panels"] if p.get("kind") == "storyboard"]
    if s.get("place") and season and s["place"] in season.get("places", {}):
        tpl["places"] = {s["place"]: season["places"][s["place"]]}
    part = tpl["takes"][0]["parts"][0]
    part["register"] = s.get("register", "action")
    part["in_frame"] = list(s.get("characters", []))
    return tpl


def build_episode(path, out, stubs):
    path, d = load(path)
    base = path.parent
    d["_path"] = str(base)
    rep = lint_episode({k: v for k, v in d.items() if k != "_path"}, base)
    print(rep.text())
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s): fix the episode before building.")
        return 1
    season = None
    if d["episode"].get("season_file"):
        season = yaml.safe_load((base / d["episode"]["season_file"]).read_text())
    out = Path(out or base / "out")
    out.mkdir(parents=True, exist_ok=True)
    (out / "episode.md").write_text(episode_md(d, rep))
    if stubs:
        for s in d.get("scenes", []):
            f = base / s.get("file", f"scenes/{s['id']}/spec.yaml")
            if f.exists():
                print(f"kept existing {f}")
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("# Scene stub from the episode. Fill in the shots, then: animegen build this file\n"
                         + yaml.safe_dump(scene_stub(d, s, season), sort_keys=False, allow_unicode=True, width=110))
            print(f"wrote stub {f}")
    print(f"\nWrote {out / 'episode.md'}")
    return 0


def build_season(path, out):
    path, d = load(path)
    rep = lint_season(d)
    print(rep.text())
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s): fix the season before building.")
        return 1
    out = Path(out or path.parent / "out")
    out.mkdir(parents=True, exist_ok=True)
    (out / "season.md").write_text(season_md(d, rep))
    print(f"\nWrote {out / 'season.md'}")
    return 0
