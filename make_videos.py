#!/usr/bin/env python3
"""Assemble 720x1280 vertical tutorial videos from slides + narration using ffmpeg."""
import subprocess, os, re, json
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VID = "/home/user/abobo-site/videos"

def audio_duration(path):
    out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    if not m:
        raise Error("Could not read duration")
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s

def build_video(slides, narration, out_name, total_slides):
    """slides: list of PNG paths; narration: mp3 path."""
    dur = audio_duration(narration)
    per = dur / total_slides
    # Build concat demuxer file with per-slide durations
    concat = []
    for i, sl in enumerate(slides):
        concat.append(f"file '{sl}'")
        concat.append(f"duration {per:.3f}")
    # last image needs to be repeated (concat demuxer quirk)
    concat.append(f"file '{slides[-1]}'")
    cf = os.path.join(VID, f"_{out_name}.txt")
    with open(cf, "w") as f:
        f.write("\n".join(concat))
    out = os.path.join(VID, out_name)
    # 720x1280, h264, yuv420p, faststart, audio aac, length trimmed to audio
    cmd = [
        FFMPEG, "-y",
        "-f", "concat", "-safe", "0", "-i", cf,
        "-i", narration,
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        "-pix_fmt", "yuv420p",
        out
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR building", out_name)
        print(r.stderr[-1500:])
        return False
    print(f"  built {out_name} ({dur:.1f}s)")
    os.remove(cf)
    return True

slides_students = [f"{VID}/student_{i}.png" for i in range(8)]
slides_admin = [f"{VID}/admin_{i}.png" for i in range(8)]
slides_asp = [f"{VID}/asp_{i}.png" for i in range(8)]

print("Building students video...")
build_video(slides_students, f"{VID}/students_narration.mp3", "student-portal-tutorial.mp4", 8)

print("Building admin & staff video...")
build_video(slides_admin, f"{VID}/admin_narration.mp3", "admin-staff-tutorial.mp4", 8)

print("Building aspirant video...")
build_video(slides_asp, f"{VID}/aspirant_narration.mp3", "admission-aspirant-tutorial.mp4", 8)

print("\nDone. Video files:")
for f in sorted(os.listdir(VID)):
    if f.endswith(".mp4"):
        sz = os.path.getsize(os.path.join(VID, f))
        print(f"  {f}  ({sz/1024/1024:.2f} MB)")
