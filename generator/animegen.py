#!/usr/bin/env python3
"""animegen: turns season, episode and scene files (YAML) into plans, reference sheets and Kling prompts, with checks.

It never generates images or video. It writes drafts that a person runs in Kling.

Commands:
  presets                         list the show-style presets
  new season|episode|scene|character|place|project ID [--dir DIR]   start a file (a scene is a folder: scene.yaml + shotlist.yaml)
  lint FILE                       check a season, episode, scene plan or shot list (detected from its top key)
  build FILE [--out DIR] [--stubs]
                                  season   -> season.md (arcs, plot points, setups, episode list)
                                  episode  -> episode.md (beat sheet, scenes) and, with --stubs, a folder per scene
                                  shotlist -> the next v1, v2... beside it: plan.md, and per clip sheet.png (unnumbered),
                                              prompt.txt, settings.txt and manifest.yaml
  guide SHOTLIST                  what the style, power and exaggeration ask of the beats
  beats SHOTLIST [--take N]       every beat in full, for review
  tuning FILE                     show the settings in effect (defaults < project < file)
  log SHOTLIST --take N [--part SHOT] [--shot BEAT] --verdict rushed|ok|slow|failed [--issue X] [--note TEXT] [--clip PATH]
                                  record how a generation came out
  suggest [FILE_OR_DIR] [--apply] propose timing changes from the results log
  issues | setpieces | example | promote     see TUNING.md
  numbered-sheet OUT (--panel IMG[@box] | --big IMG[@box]) ... [--no-numbers]
                                  a reference sheet from images in argument order; --big panels (places) go on top
  contact-sheet CLIP OUT [--fps N]  grid of frames for review
  cuts CLIP                       hard cuts in a clip, with shot lengths
  stitch EDL OUT [args...]        join clips from an edit list (see generator/stitch.py)
"""
import argparse, math, re, subprocess, sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("animegen needs PyYAML: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "generator"))
import takes
import tuning
RULES = tuning.DEFAULT_RULES


def configure(spec_path):
    """Apply project and spec tuning; call before lint or build."""
    global RULES
    eff = tuning.effective(spec_path)
    RULES = eff.rules
    takes.apply_tuning(eff.rules)
    import story
    story.STORY = eff.story
    return eff


PRESETS = takes.PRESETS


# ---------------------------------------------------------------- shot lists
def lint_scene(path):
    sc = takes.Scene(path, tuning.project_defaults(path))
    return sc, takes.lint(sc, RULES)


def next_version(folder):
    """v1, v2, ... next to the spec: every build gets its own folder, so nothing you generated is overwritten."""
    nums = [int(m.group(1)) for x in Path(folder).iterdir() if x.is_dir() for m in [re.fullmatch(r"(?:out-)?v(\d+)", x.name)] if m]
    return Path(folder) / f"v{max(nums, default=0) + 1}"


def build(spec_path, out=None):
    sc, rep = lint_scene(spec_path)
    print(rep.text())
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s): fix the spec before building.")
        return 1
    out = Path(out) if out else next_version(sc.dir)
    out.mkdir(parents=True, exist_ok=True)   # files are overwritten in place; nothing is deleted
    (out / "plan.md").write_text(takes.plan_md(sc, rep, RULES, tuning.describe(tuning.effective(spec_path))))
    for ti, take in enumerate(sc.takes):
        d = out if len(sc.takes) == 1 else out / f"clip-{take.get('id', ti + 1)}"
        d.mkdir(exist_ok=True)
        prompt = takes.take_prompt(sc, ti, RULES)
        (d / "prompt.txt").write_text(prompt)
        (d / "manifest.yaml").write_text("# What went into this take, for the review: score each set piece (worked, weaker, missing, overdone).\n"
                                         + yaml.safe_dump(takes.manifest(sc, ti, RULES, prompt), sort_keys=False, allow_unicode=True))
        fmt = sc.scene.get("format", {})
        cmd_numbered_sheet(str(d / "sheet.png"), takes.sheet_args(sc, ti), vertical=fmt.get("aspect") == "9:16", labels=False)
        (d / "settings.txt").write_text("\n".join([
            f"Mode: {take.get('mode', sc.scene.get('mode', 'kling-4.5-preview'))}",
            "Start frame: sheet.png (the reference sheet, no numbers: panels are named by position)", "End frame: none",
            f"Duration: {takes.take_seconds(take, RULES)}s ({takes.take_film(take):g}s of film plus the sheet handle and tail; set it explicitly)",
            f"Resolution: {fmt.get('resolution', '480p')} draft; upgrade the approved take",
            f"Aspect ratio: {fmt.get('aspect', '16:9')}",
            f"Prompt: prompt.txt ({len(prompt)} characters)",
            "Trim: cut everything before the first hard cut (the sheet) in the edit", ""]))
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


def cmd_numbered_sheet(out, items, w=2560, h=1440, vertical=False, labels=True):
    """Reference sheet. items: [(IMG[@box], big)] in panel order. Big panels (places) go large along the top,
    the rest along the bottom; with labels, numbers follow the list order. Shot-list builds use no numbers."""
    from PIL import Image, ImageDraw, ImageFont
    c = Image.new("RGB", (w, h), (17, 17, 17))
    d = ImageDraw.Draw(c)
    font = None
    for name in ("DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", "Arial Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 44)
            break
        except OSError:
            pass
    font = font or ImageFont.load_default(size=44)   # Pillow 10.1+: a scalable default, so numbers stay readable
    if vertical:
        w, h = 1440, 2560
        c = Image.new("RGB", (w, h), (17, 17, 17))
        d = ImageDraw.Draw(c)
    bigs = [i for i, (_, b) in enumerate(items) if b]
    smalls = [i for i, (_, b) in enumerate(items) if not b]
    top_h = int(h * 0.5) if bigs and smalls else (h if bigs else 0)
    slot = {}
    for k, i in enumerate(bigs):
        cols = 1 if vertical else min(len(bigs), 3)
        rows = math.ceil(len(bigs) / cols)
        slot[i] = ((k % cols) * w // cols, (k // cols) * top_h // rows, w // cols, top_h // rows)
    for k, i in enumerate(smalls):
        if vertical:
            cols = min(len(smalls), 4)
        elif not bigs and len(smalls) > 4:
            cols = math.ceil(len(smalls) / 2)      # two rows: panels about twice as large
        else:
            cols = min(len(smalls), 8)
        rows = math.ceil(len(smalls) / cols)
        bh = h - top_h
        slot[i] = ((k % cols) * w // cols, top_h + (k // cols) * bh // rows, w // cols, bh // rows)
    for i, (a, _) in enumerate(items):
        x, y, sw, sh = slot[i]
        place(c, open_img(a), x, y, sw, sh, pad=28)
        if labels:
            d.text((x + 14, y + 10), str(i + 1), fill="white", font=font, stroke_width=4, stroke_fill="black")
    c.save(out)
    print(f"Wrote {out} ({len(items)} {'numbered ' if labels else ''}panels)")


def cmd_contact(clip, out, fps):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-vf", f"fps={fps},scale=480:-1,tile=7x4",
                    "-frames:v", "1", out], check=True)
    print(f"Wrote {out}")


def cmd_cuts(clip, threshold=0.3):
    """Hard cuts in a clip (ffmpeg scene detection), with shot lengths."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", clip, "-vf", f"select='gt(scene,{threshold})',metadata=print:file=-",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    times = [float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stdout + r.stderr)]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                               capture_output=True, text=True).stdout.strip() or 0)
    prev = 0.0
    print(f"{len(times)} cuts in {dur:.2f} s")
    for i, t in enumerate(times + [dur], 1):
        print(f"  shot {i}: {prev:6.2f} - {t:6.2f}  ({t - prev:.2f} s)")
        prev = t
    return times


def cmd_new(kind, sid, d):
    if kind == "project":
        return cmd_new_project(sid, d)
    if kind in ("character", "place"):
        d = Path(d or ".")
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{sid}.yaml"
        if f.exists():
            sys.exit(f"{f} already exists")
        f.write_text((ROOT / "schemas" / f"{kind}-profile-template.yaml").read_text().replace("PROFILE_ID", sid))
        print(f"Wrote {f}")
        return
    d = Path(d or sid)
    d.mkdir(parents=True, exist_ok=True)
    files = {"scene": [("scene.yaml", "scene-plan-template.yaml"), ("shotlist.yaml", "shotlist-template.yaml")],
             "episode": [("episode.yaml", "episode-template.yaml")], "season": [("season.yaml", "season-template.yaml")]}[kind]
    for name, tpl in files:
        if (d / name).exists():
            print(f"kept existing {d / name}")
            continue
        (d / name).write_text((ROOT / "schemas" / tpl).read_text().replace(f"{kind.upper()}_ID", sid))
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
    (d / ".gitignore").write_text("out/\nv[0-9]*/\nout-v[0-9]*/\nclips/\n*.mp4\n.DS_Store\n")
    print(f"Wrote project {d}")


def spec_kind(path):
    d = yaml.safe_load(Path(path).read_text()) or {}
    if "shotlist" in d:
        return "scene"
    if "scene_plan" in d:
        return "plan"
    for k in ("season", "episode", "scene"):
        if k in d:
            return k
    sys.exit(f"{path}: no top-level season, episode or scene key")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("presets")
    p = sp.add_parser("tuning"); p.add_argument("spec")
    p = sp.add_parser("log"); p.add_argument("spec"); p.add_argument("--take", required=True); p.add_argument("--part"); p.add_argument("--shot")
    p.add_argument("--verdict", required=True, choices=tuning.VERDICTS); p.add_argument("--issue", action="append", default=[]); p.add_argument("--score", action="append", default=[])
    p.add_argument("--setpiece", action="append", default=[], help="ID=worked|weaker|missing|overdone, e.g. x-block.v1=weaker")
    p.add_argument("--thought", action="append", default=[], help="what you wanted versus what you got, in your words")
    p.add_argument("--build", help="the build folder the take came from (default: the spec's out/)")
    p.add_argument("--note"); p.add_argument("--clip")
    p = sp.add_parser("suggest"); p.add_argument("spec", nargs="?", default="."); p.add_argument("--apply", action="store_true")
    p = sp.add_parser("issues")
    p = sp.add_parser("setpieces"); p.add_argument("--kind"); p.add_argument("--style"); p.add_argument("--show")
    p = sp.add_parser("example"); p.add_argument("spec"); p.add_argument("--take", required=True); p.add_argument("--name", required=True)
    p = sp.add_parser("promote"); p.add_argument("spec", nargs="?", default="."); p.add_argument("--min", type=float, default=8.0)
    p = sp.add_parser("new"); p.add_argument("kind", choices=["season", "episode", "scene", "character", "place", "project"]); p.add_argument("id"); p.add_argument("--dir")
    p = sp.add_parser("guide"); p.add_argument("spec")
    p = sp.add_parser("beats"); p.add_argument("spec"); p.add_argument("--take", type=int, default=1)
    p = sp.add_parser("lint"); p.add_argument("spec")
    p = sp.add_parser("build"); p.add_argument("spec"); p.add_argument("--out"); p.add_argument("--stubs", action="store_true")
    p = sp.add_parser("numbered-sheet"); p.add_argument("out"); p.add_argument("--no-numbers", action="store_true")
    p.add_argument("--panel", dest="items", action="append", type=lambda v: (v, False), default=[])
    p.add_argument("--big", dest="items", action="append", type=lambda v: (v, True))
    p = sp.add_parser("cuts"); p.add_argument("clip"); p.add_argument("--threshold", type=float, default=0.3)
    p = sp.add_parser("contact-sheet"); p.add_argument("clip"); p.add_argument("out"); p.add_argument("--fps", type=float, default=4)
    p = sp.add_parser("stitch"); p.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.cmd == "presets":
        for k, p in PRESETS.items():
            print(f"{k:16} {p['reminiscent_of']}{' (exaggerated)' if p.get('exaggerated') else ''}{'' if k in takes.PROFILES else '  (no style profile yet)'}")
    elif a.cmd == "new":
        cmd_new(a.kind, a.id, a.dir)
    elif a.cmd == "tuning":
        print(tuning.describe(configure(a.spec)))
    elif a.cmd == "log":
        path, e = tuning.log_result(a.spec, a.take, a.part, a.shot, a.verdict, a.issue, a.note, a.clip, tuning.parse_scores(a.score),
                                    tuning.parse_setpieces(a.setpiece), a.thought, a.build)
        where = f"take {e['take']}" + (f" part {e['part']}" if "part" in e else "") + (f" shot {e['shot']} ({e['type']}, {e['dur']:g}s)" if "shot" in e else "")
        print(f"Logged to {path}: {where}: {e['verdict']}")
    elif a.cmd == "suggest":
        print(tuning.suggest(a.spec, a.apply))
    elif a.cmd == "setpieces":
        if a.show:
            print(yaml.safe_dump({a.show: takes.SETPIECES[a.show]}, sort_keys=False, allow_unicode=True, width=110))
            return 0
        fav = (takes.PROFILES.get(a.style) or {}).get("setpieces", []) if a.style else []
        items = sorted(takes.SETPIECES.items(), key=lambda kv: (kv[0] not in fav, kv[1]["kind"], kv[0]))
        for k, v in items:
            if a.kind and v["kind"] != a.kind:
                continue
            if a.style and a.style not in v.get("styles", []) and k not in fav:
                continue
            lo, hi = v.get("intensity", [0, 100])
            print(f"{'*' if k in fav else ' '} {k:24} {v['kind']:10} {lo:>3}-{hi:<3} cast: {', '.join(v.get('cast', [])) or '-':22} {v['name']}")
        if a.style:
            print("\n* favoured by the style profile")
    elif a.cmd == "issues":
        for k, v in tuning.FIXES["issues"].items():
            fix = "; ".join([f"+{b}" for b in (v.get("extra") or {})] + [f"{k2}={v2}" for k2, v2 in (v.get("tuning") or {}).items()]) or "advice"
            print(f"{k:18} {v['why']}  [{fix}]")
        print("\nscores: " + ", ".join(tuning.SCORES) + " (1-10)")
    elif a.cmd == "example":
        d, m = tuning.save_example(a.spec, a.take, a.name)
        print(f"Saved {d} (average score {m['average']}); fill in worked/avoid in example.yaml")
    elif a.cmd == "promote":
        p, n = tuning.promote(a.spec, a.min)
        print(f"Wrote {p} ({n} example(s) to push up)")
    elif a.cmd in ("guide", "beats"):
        configure(a.spec)
        sc = takes.Scene(Path(a.spec), tuning.project_defaults(a.spec))
        print(takes.beats_guide(sc, RULES) if a.cmd == "guide" else takes.beat_cards(sc, a.take - 1, RULES), end="")
    elif a.cmd == "lint":
        configure(a.spec)
        k = spec_kind(a.spec)
        if k == "scene":
            _, r = lint_scene(a.spec)
        elif k == "plan":
            import story
            r = story.lint_scene_plan(yaml.safe_load(Path(a.spec).read_text()))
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
        if k == "plan":
            sys.exit(f"{a.spec} is a scene plan; build the shotlist.yaml beside it")
        import story
        return story.build_season(a.spec, a.out) if k == "season" else story.build_episode(a.spec, a.out, a.stubs)
    elif a.cmd == "numbered-sheet":
        cmd_numbered_sheet(a.out, a.items, labels=not a.no_numbers)
    elif a.cmd == "cuts":
        cmd_cuts(a.clip, a.threshold)
    elif a.cmd == "contact-sheet":
        cmd_contact(a.clip, a.out, a.fps)
    elif a.cmd == "stitch":
        return subprocess.call([sys.executable, "-I", str(ROOT / "generator" / "stitch.py")] + a.rest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
