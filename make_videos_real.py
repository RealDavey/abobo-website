#!/usr/bin/env python3
"""Rebuild the three vertical tutorial videos from REAL website screenshots.
Resizes 1440x2560 shots to 720x1280, pairs with narration, outputs H.264 MP4.
"""
import subprocess, os, re
from PIL import Image
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VID = "/home/user/abobo-site/videos"
SHOTS = os.path.join(VID, "shots")
TARGET = (720, 1280)  # vertical video resolution

def audio_duration(path):
    out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s

def prep_shots(names):
    """Resize each shot to 720x1280, return list of resized PNG paths."""
    out = []
    for n in names:
        src = os.path.join(SHOTS, n + ".png")
        dst = os.path.join(VID, f"_{n}_720.png")
        im = Image.open(src)
        im = im.resize(TARGET, Image.LANCZOS)
        im.save(dst, "PNG")
        out.append(dst)
    return out

def build_video(shots, narration, out_name, total):
    dur = audio_duration(narration)
    per = dur / total
    concat = []
    for sl in shots:
        concat.append(f"file '{sl}'")
        concat.append(f"duration {per:.3f}")
    concat.append(f"file '{shots[-1]}'")
    cf = os.path.join(VID, f"_{out_name}.txt")
    with open(cf, "w") as f:
        f.write("\n".join(concat))
    out = os.path.join(VID, out_name)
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
        print("ERROR building", out_name); print(r.stderr[-1500:]); return False
    print(f"  built {out_name} ({dur:.1f}s)")
    os.remove(cf)
    return True

# Student shots (8)
students = prep_shots([f"student_{i:02d}_{n}" for i, n in enumerate(
    ["portal_entry","dashboard","timetable","timetable_form","results","cbt","courses","portal_entry"], start=1)])
print("Building student video from real screenshots...")
build_video(students, f"{VID}/students_narration.mp3", "student-portal-tutorial.mp4", 8)

# Admin/staff shots (8)
admin = prep_shots([f"admin_{i:02d}_{n}" for i, n in enumerate(
    ["login","dashboard","roster","staff_console","admissions","pending_students","activity","admin_entry"], start=1)])
print("Building admin & staff video from real screenshots...")
build_video(admin, f"{VID}/admin_narration.mp3", "admin-staff-tutorial.mp4", 8)

# Aspirant shots (8)
asp = prep_shots([f"asp_{i:02d}_{n}" for i, n in enumerate(
    ["home","admissions","admissions_docs","programmes","apply_form","apply_filled","apply_scroll","contact"], start=1)])
print("Building aspirant video from real screenshots...")
build_video(asp, f"{VID}/aspirant_narration.mp3", "admission-aspirant-tutorial.mp4", 8)

# Cleanup resized intermediates
for f in os.listdir(VID):
    if f.startswith("_") and f.endswith("_720.png"):
        os.remove(os.path.join(VID, f))

print("\nFinal video files:")
for f in sorted(os.listdir(VID)):
    if f.endswith(".mp4"):
        sz = os.path.getsize(os.path.join(VID, f))
        print(f"  {f}  ({sz/1024/1024:.2f} MB)")
