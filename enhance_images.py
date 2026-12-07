#!/usr/bin/env python3
"""
Enhance uploaded site images using both AI super-resolution and a final polish pass.

Pipeline per image:
  1. AI super-resolution (Real-ESRGAN x4) — reconstructs detail, upscales 4x.
  2. Final polish pass (OpenCV) — smart resize to a sensible max dimension,
     unsharp-mask sharpening, light denoise, and contrast/brightness normalisation.

Reads from:  data/uploads/        (files uploaded via /upload.html)
Writes to:  data/enhanced/       (enhanced copies ready for the site)

Usage:
    python3 enhance_images.py              # process all uploaded images
    python3 enhance_images.py --list       # list files that would be processed
    python3 enhance_images.py --max 2000   # cap longest edge at 2000px after AI upscale
"""

import argparse
import os
import sys
import time

import cv2
import numpy as np

# ---------- paths ----------
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'uploads')
ENHANCED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'enhanced')
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'RealESRGAN_x4plus.pth')

IMG_EXTS = {'.jpg', '.jpeg', '.png', '.webp'}


def get_image_files():
    """Return sorted list of image files in the upload directory."""
    if not os.path.isdir(UPLOAD_DIR):
        return []
    files = []
    for name in sorted(os.listdir(UPLOAD_DIR)):
        ext = os.path.splitext(name)[1].lower()
        if ext in IMG_EXTS:
            files.append(name)
    return files


def ai_super_resolve(img_bgr):
    """Run Real-ESRGAN x4 super-resolution on a BGR image (HWC ndarray)."""
    import torch
    from realesrgan import RealESRGANer
    from basicsr.archs.rrdbnet_arch import RRDBNet

    if not os.path.isfile(MODEL_PATH):
        print(f"  ERROR: model not found at {MODEL_PATH}")
        return None

    # RealESRGANer expects RGB; convert BGR->RGB
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    # Build the RRDBNet architecture the x4plus model expects
    model = RRDBNet(num_in_ch=3, num_out_ch=3, scale=4, num_feat=64, num_block=23, num_grow_ch=32)

    upsampler = RealESRGANer(
        scale=4,
        model_path=MODEL_PATH,
        model=model,
        tile=256,        # tile size to stay within RAM
        tile_pad=10,
        pre_pad=0,
        half=False,      # CPU: keep full precision
    )
    # out is RGB uint8
    output_rgb, _ = upsampler.enhance(img_rgb, outscale=4)
    # back to BGR for OpenCV pipeline
    return cv2.cvtColor(output_rgb, cv2.COLOR_RGB2BGR)


def polish(img, max_dim=2000):
    """
    Final polish pass:
      - cap longest edge to max_dim (downscale only if oversized)
      - unsharp-mask sharpening
      - light denoise
      - CLAHE contrast enhancement (subtle)
    """
    h, w = img.shape[:2]
    longest = max(h, w)
    if longest > max_dim:
        scale = max_dim / longest
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

    # --- unsharp mask ---
    blur = cv2.GaussianBlur(img, (0, 0), sigmaX=2)
    img = cv2.addWeighted(img, 1.4, blur, -0.4, 0)

    # --- light denoise ---
    img = cv2.fastNlMeansDenoisingColored(img, None, 3, 3, 7, 21)

    # --- CLAHE on LAB lightness for subtle contrast ---
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(4, 4))
    l = clahe.apply(l)
    lab = cv2.merge([l, a, b])
    img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    return img


def save_image(img_bgr, out_path, quality=90):
    """Save as JPEG (best for site photos)."""
    cv2.imwrite(out_path, img_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])


def process_one(filename, max_dim):
    """Process a single uploaded image; return output filename or None."""
    in_path = os.path.join(UPLOAD_DIR, filename)
    # output keeps original name, goes to enhanced dir
    out_name = os.path.splitext(filename)[0] + '.jpg'
    out_path = os.path.join(ENHANCED_DIR, out_name)

    # read (handle non-ascii names)
    img = cv2.imdecode(np.fromfile(in_path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        print(f"  SKIP  {filename}: could not read image")
        return None

    h0, w0 = img.shape[:2]
    t0 = time.time()

    # 1. AI super-resolution
    try:
        img_sr = ai_super_resolve(img)
    except Exception as e:
        print(f"  SKIP  {filename}: AI super-resolution failed ({e})")
        return None

    if img_sr is None:
        return None

    # 2. Final polish
    img_final = polish(img_sr, max_dim=max_dim)

    h1, w1 = img_final.shape[:2]
    save_image(img_final, out_path)
    dt = time.time() - t0
    print(f"  OK    {filename}  {w0}x{h0} -> {w1}x{h1}  ({dt:.1f}s)  -> {out_name}")
    return out_name


def main():
    ap = argparse.ArgumentParser(description='Enhance uploaded site images (AI SR + polish).')
    ap.add_argument('--max', type=int, default=2000,
                    help='cap longest edge after AI upscale (default 2000px)')
    ap.add_argument('--list', action='store_true', help='list files to process without running')
    args = ap.parse_args()

    os.makedirs(ENHANCED_DIR, exist_ok=True)

    files = get_image_files()
    if not files:
        print('No uploaded images found in data/uploads/.')
        return

    if args.list:
        print(f'{len(files)} image(s) would be processed:')
        for f in files:
            print(f'  - {f}')
        return

    print(f'Enhancement started: {len(files)} image(s), max edge {args.max}px')
    print(f'  input : {UPLOAD_DIR}')
    print(f'  output: {ENHANCED_DIR}')
    print(f'  model : {MODEL_PATH}')
    print()

    ok = 0
    for fname in files:
        # skip if already enhanced (re-run safety)
        out_name = os.path.splitext(fname)[0] + '.jpg'
        if os.path.isfile(os.path.join(ENHANCED_DIR, out_name)):
            print(f'  SKIP  {fname}: already enhanced')
            ok += 1
            continue
        if process_one(fname, args.max):
            ok += 1

    print()
    print(f'Done. {ok}/{len(files)} image(s) enhanced -> {ENHANCED_DIR}')


if __name__ == '__main__':
    main()
