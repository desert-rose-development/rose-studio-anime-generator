#!/usr/bin/env python3
"""Trim and stitch shot clips into one 16:9 video. No pip deps: ffmpeg + stdlib.

Usage:
  stitch.py EDL.json OUT.mp4 [--music bed.mp3 --music-db -14] [--fade 0.15]

EDL.json:
  {"shots": [
     {"clip": "clips/s01.mp4", "in": 0.4, "out": 4.6},
     {"clip": "clips/s02.mp4", "in": 0,   "out": 3.0, "sfx": [{"file": "sfx/hit.wav", "at": 1.2, "db": -3}]}
  ]}
"in"/"out" are seconds inside each clip (omit "out" for the full clip). "sfx.at" is
relative to the shot start. Clips without audio get silence. Every shot is scaled
and cropped to 1920x1080, 24 fps, so mixed sources concatenate cleanly.
"""
import json, os, subprocess, sys, tempfile

W, H, FPS = 1920, 1080, 24


def video_codec():
    enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    if " libx264 " in enc:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17"]
    if " h264_videotoolbox " in enc:
        return ["-c:v", "h264_videotoolbox", "-b:v", "16M", "-allow_sw", "1"]
    return ["-c:v", "mpeg4", "-q:v", "2"]


VCODEC = video_codec()


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return bool(out.strip())


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path]).decode()
    return float(out.strip())


def render_shot(shot, out, fade):
    clip = shot["clip"]
    t_in = float(shot.get("in", 0))
    t_out = float(shot.get("out", duration(clip)))
    d = t_out - t_in
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"fps={FPS},setsar=1,format=yuv420p")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t_in}", "-t", f"{d}", "-i", clip]
    if not has_audio(clip):
        cmd += ["-f", "lavfi", "-t", f"{d}", "-i", "anullsrc=r=48000:cl=stereo"]
    sfx = shot.get("sfx", [])
    for s in sfx:
        cmd += ["-i", s["file"]]
    a_main = "0:a" if has_audio(clip) else "1:a"
    first_sfx = 1 if has_audio(clip) else 2
    parts = [f"[0:v]{vf}[v]", f"[{a_main}]aresample=48000,aformat=channel_layouts=stereo[a0]"]
    mix = ["[a0]"]
    for i, s in enumerate(sfx):
        ms = int(float(s.get("at", 0)) * 1000)
        parts.append(f"[{first_sfx + i}:a]aresample=48000,aformat=channel_layouts=stereo,"
                     f"volume={s.get('db', 0)}dB,adelay={ms}|{ms}[s{i}]")
        mix.append(f"[s{i}]")
    if len(mix) > 1:
        parts.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[am]")
    else:
        parts.append("[a0]anull[am]")
    af = f"afade=t=in:d={fade},afade=t=out:st={max(0, d - fade)}:d={fade}" if fade > 0 else "anull"
    parts.append(f"[am]{af},atrim=0:{d}[a]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]",
            *VCODEC, "-c:a", "aac", "-b:a", "192k",
            "-t", f"{d}", out]
    subprocess.check_call(cmd)
    return d


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    edl, out = json.load(open(a[0])), a[1]
    music = a[a.index("--music") + 1] if "--music" in a else None
    music_db = float(a[a.index("--music-db") + 1]) if "--music-db" in a else -14
    fade = float(a[a.index("--fade") + 1]) if "--fade" in a else 0.04
    tmp = tempfile.mkdtemp(prefix="stitch_")
    parts, total = [], 0.0
    for i, shot in enumerate(edl["shots"]):
        p = os.path.join(tmp, f"{i:03d}.mp4")
        total += render_shot(shot, p, fade)
        parts.append(p)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    joined = os.path.join(tmp, "joined.mp4") if music else out
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                           "-c", "copy", "-movflags", "+faststart", joined])
    if music:
        subprocess.check_call([
            "ffmpeg", "-v", "error", "-y", "-i", joined, "-stream_loop", "-1", "-i", music,
            "-filter_complex",
            f"[1:a]volume={music_db}dB,afade=t=out:st={max(0, total - 1.5)}:d=1.5[m];"
            f"[0:a][m]amix=inputs=2:normalize=0:duration=first[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total}", "-movflags", "+faststart", out])
    print(json.dumps({"out": out, "shots": len(parts), "seconds": round(total, 2)}))


if __name__ == "__main__":
    main()
