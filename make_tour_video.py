#!/usr/bin/env python3
"""Build the general tour video from real website screenshots + narration."""
import subprocess, os
from PIL import Image
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VID = "/home/user/abobo-site/videos"
SHOTS = os.path.join(VID, "shots")
TARGET = (720, 1280)

def audio_duration(path):
    out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True).stderr
    import re
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s

def main():
    names = [f"tour_{i:02d}_{n}" for i, n in enumerate(
        ["home","about","programmes","admissions","admissions_docs",
         "apply","gallery","blog","contact","portal"], start=1)]
    shots = []
    for n in names:
        src = os.path.join(SHOTS, n + ".png")
        dst = os.path.join(VID, f"_{n}_720.png")
        im = Image.open(src).resize(TARGET, Image.LANCZOS)
        im.save(dst, "PNG")
        shots.append(dst)

    narration = f"{VID}/tour_narration.mp3"
    dur = audio_duration(narration)
    per = dur / len(shots)
    concat = []
    for sl in shots:
        concat.append(f"file '{sl}'")
        concat.append(f"duration {per:.3f}")
    concat.append(f"file '{shots[-1]}'")
    cf = os.path.join(VID, "_tour.txt")
    with open(cf, "w") as f:
        f.write("\n".join(concat))

    out = os.path.join(VID, "general-tour.mp4")
    cmd = [FFMPEG, "-y",
           "-f", "concat", "-safe", "0", "-i", cf,
           "-i", narration,
           "-vf", "fps=30,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-c:a", "aac", "-b:a", "128k",
           "-shortest", "-movflags", "+faststart",
           "-pix_fmt", "yuv420p", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR building tour video"); print(r.stderr[-1500:]); return
    print(f"Built general-tour.mp4 ({dur:.1f}s)")
    for f in os.listdir(VID):
        if f.startswith("_") and f.endswith("_720.png"):
            os.remove(os.path.join(VID, f))
    os.remove(cf)

    # Verify
    info = subprocess.run([FFMPEG, "-i", out], capture_output=True, text=True).stderr
    has_v = "Video:" in info and "720x1280" in info
    has_a = "Audio:" in info and "aac" in info
    print(f"Verify: 720x1280 video={has_v}, aac audio={has_a}")
    print(f"Size: {os.path.getsize(out)/1024/1024:.2f} MB")

if __name__ == "__main__":
    main()
