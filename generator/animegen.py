#!/usr/bin/env python3
"""animegen: turns season, episode and scene specs (YAML) into plans, numbered reference sheets and long-take
Kling prompts, with checks.

It never generates images or video. It writes drafts that a person runs in Flow and Kling.

Commands:
  presets                         list presets and their signature device ids
  new season|episode|scene ID [--dir DIR]   start a spec from its template
  lint SPEC                       check a season, episode or scene spec (detected from its top key)
  build SPEC [--out DIR] [--stubs]
                                  season  -> season.md (arcs, plot points, setups, episode list)
                                  episode -> episode.md (beat sheet, scenes) and, with --stubs, scene spec stubs
                                  scene   -> plan.md, the numbered sheet, storyboard frame prompts, and per take
                                             prompt.txt and settings.txt
  sheet OUT IMG[@x0,y0,x1,y1]...  reference sheet: panels on a black 16:9 canvas, no labels
  tuning SPEC                     show the settings in effect for a spec (defaults < project < spec)
  log SPEC --take N [--part P] [--shot S] --verdict rushed|ok|slow|failed [--issue X] [--note TEXT] [--clip PATH]
                                  record how a generation came out
  suggest [SPEC_OR_DIR] [--apply] propose timing changes from the results log
  new project NAME [--dir DIR]    start a project repo (anime-project.yaml, folders, CLAUDE.md)
  intro-sheet OUT --main IMG[@box] --new IMG[@box] [--new ...]
                                  hybrid sheet: the real start frame large on the left, newcomers on the right
  numbered-sheet OUT (--panel IMG[@box] | --big IMG[@box]) ...
                                  numbered sheet in argument order; --big panels (storyboard frames, places) go on top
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
import takes
import yaml
import tuning
RULES = tuning.DEFAULT_RULES
TPL = {p.stem: p.read_text() for p in (ROOT / "templates").glob("*.txt")}
KLING_CROP = (0.06, 0.0, 0.0, 0.084)  # left, top, right, bottom fractions covering Kling's badges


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


# ---------------------------------------------------------------- scenes (takes)
def lint_scene(path, layout=None):
    sc = takes.Scene(path, tuning.project_defaults(path))
    if layout:
        sc.scene["layout"] = layout
    return sc, takes.lint(sc, RULES)


def build(spec_path, out=None, layout=None):
    sc, rep = lint_scene(spec_path, layout)
    print(rep.text())
    if rep.errors:
        print(f"\n{len(rep.errors)} error(s): fix the spec before building.")
        return 1
    out = Path(out or sc.dir / "out")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "plan.md").write_text(takes.plan_md(sc, rep, RULES, tuning.describe(tuning.effective(spec_path))))
    sb = takes.storyboard_md(sc, TPL["keyframe_fresh"])
    if sb:
        (out / "storyboard_frames.md").write_text(sb)
    for ti, take in enumerate(sc.takes):
        d = out / f"take-{take.get('id', ti + 1)}"
        d.mkdir()
        prompt = takes.take_prompt(sc, ti, RULES)
        (d / "prompt.txt").write_text(prompt)
        (d / "manifest.yaml").write_text("# What went into this take, for the review: score each set piece (worked, weaker, missing, overdone).\n"
                                         + yaml.safe_dump(takes.manifest(sc, ti, RULES, prompt), sort_keys=False, allow_unicode=True))
        fmt = sc.scene.get("format", {})
        args = takes.sheet_args(sc, ti)
        missing = [x for x, _ in args if x == "MISSING" or not Path(x.partition("@")[0]).exists()]
        if missing:
            cmd = "python3 -I generator/animegen.py numbered-sheet sheet.png " + " ".join(
                (f"--big {x}" if big else f"--panel {x}") for x, big in args)
            (d / "sheet_command.txt").write_text("Some panel images aren't made yet (see storyboard_frames.md). When they are, run:\n" + cmd + "\n")
        else:
            beats_ = (take.get("layout") or sc.scene.get("layout")) == "beats"
            cmd_numbered_sheet(str(d / "sheet.png"), args, vertical=fmt.get("aspect") == "9:16", labels=not beats_)
        fmt = sc.scene.get("format", {})
        (d / "settings.txt").write_text("\n".join([
            f"Mode: {take.get('mode', sc.scene.get('mode', 'kling-4.5-preview'))}",
            "Start frame: sheet.png (the reference sheet" + (", no numbers: panels are named by position)" if (take.get("layout") or sc.scene.get("layout")) == "beats" else ", numbered)"), "End frame: none",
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


def cmd_numbered_sheet(out, items, w=2560, h=1440, vertical=False, labels=True):
    """Numbered reference sheet. items: [(IMG[@box], big)] in panel order. Big panels (storyboard frames,
    places) go large along the top, the rest along the bottom; numbers follow the list order."""
    from PIL import Image, ImageDraw, ImageFont
    c = Image.new("RGB", (w, h), (17, 17, 17))
    d = ImageDraw.Draw(c)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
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
    p = sp.add_parser("log"); p.add_argument("spec"); p.add_argument("--take", required=True); p.add_argument("--part"); p.add_argument("--shot")
    p.add_argument("--verdict", required=True, choices=tuning.VERDICTS); p.add_argument("--issue", action="append", default=[]); p.add_argument("--score", action="append", default=[])
    p.add_argument("--setpiece", action="append", default=[], help="ID=worked|weaker|missing|overdone, e.g. x-block.v1=weaker")
    p.add_argument("--thought", action="append", default=[], help="what you wanted versus what you got, in your words")
    p.add_argument("--build", help="the build folder the take came from (default: the spec's out/)")
    p.add_argument("--note"); p.add_argument("--clip")
    p = sp.add_parser("suggest"); p.add_argument("spec", nargs="?", default="."); p.add_argument("--apply", action="store_true")
    p = sp.add_parser("issues")
    p = sp.add_parser("setpieces"); p.add_argument("--kind"); p.add_argument("--style"); p.add_argument("--show")
    p = sp.add_parser("patterns"); p.add_argument("--style")
    p = sp.add_parser("example"); p.add_argument("spec"); p.add_argument("--take", required=True); p.add_argument("--name", required=True)
    p = sp.add_parser("promote"); p.add_argument("spec", nargs="?", default="."); p.add_argument("--min", type=float, default=8.0)
    p = sp.add_parser("new"); p.add_argument("kind", choices=["season", "episode", "scene", "project"]); p.add_argument("id"); p.add_argument("--dir")
    p = sp.add_parser("lint"); p.add_argument("spec")
    p = sp.add_parser("build"); p.add_argument("spec"); p.add_argument("--out"); p.add_argument("--layout", choices=["topics", "cards", "beats"]); p.add_argument("--stubs", action="store_true")
    p = sp.add_parser("sheet"); p.add_argument("out"); p.add_argument("imgs", nargs="+")
    p = sp.add_parser("intro-sheet"); p.add_argument("out"); p.add_argument("--main", required=True); p.add_argument("--new", action="append", required=True)
    p = sp.add_parser("numbered-sheet"); p.add_argument("out")
    p.add_argument("--panel", dest="items", action="append", type=lambda v: (v, False), default=[])
    p.add_argument("--big", dest="items", action="append", type=lambda v: (v, True))
    p = sp.add_parser("crop-watermark"); p.add_argument("inp"); p.add_argument("out")
    p = sp.add_parser("last-frame"); p.add_argument("clip"); p.add_argument("out"); p.add_argument("--crop", action="store_true")
    p = sp.add_parser("cuts"); p.add_argument("clip"); p.add_argument("--threshold", type=float, default=0.3)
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
    elif a.cmd == "patterns":
        fav = (takes.PROFILES.get(a.style) or {}).get("patterns", []) if a.style else list(takes.PATTERNS)
        for k, v in takes.PATTERNS.items():
            if k in fav:
                print(f"{k:24} {v['register']:6} seen in {v['confirmed']} studies  {v['rule']}")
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
    elif a.cmd == "lint":
        configure(a.spec)
        k = spec_kind(a.spec)
        if k == "scene":
            _, r = lint_scene(a.spec)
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
            return build(a.spec, a.out, a.layout)
        import story
        return story.build_season(a.spec, a.out) if k == "season" else story.build_episode(a.spec, a.out, a.stubs)
    elif a.cmd == "sheet":
        cmd_sheet(a.out, a.imgs)
    elif a.cmd == "intro-sheet":
        cmd_intro_sheet(a.out, a.main, a.new)
    elif a.cmd == "numbered-sheet":
        cmd_numbered_sheet(a.out, a.items)
    elif a.cmd == "crop-watermark":
        from PIL import Image
        kling_crop(Image.open(a.inp).convert("RGB")).save(a.out)
        print(f"Wrote {a.out}")
    elif a.cmd == "last-frame":
        cmd_last_frame(a.clip, a.out, a.crop)
    elif a.cmd == "cuts":
        cmd_cuts(a.clip, a.threshold)
    elif a.cmd == "contact-sheet":
        cmd_contact(a.clip, a.out, a.fps)
    elif a.cmd == "stitch":
        return subprocess.call([sys.executable, "-I", str(ROOT / "generator" / "stitch.py")] + a.rest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
