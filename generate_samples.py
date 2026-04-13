"""
Generate sample images and videos for the NPU Content Authenticity Analyzer demo.
Creates synthetic "real-looking" and "AI-looking" samples to showcase the analyzer.
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path

try:
    import cv2
    _CV2 = True
except ImportError:
    _CV2 = False

SAMPLES_DIR = Path(__file__).resolve().parent / "static" / "samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

RNG = np.random.default_rng(42)


# ═══════════════════════════════════════════════════════════════════════════
#  Image Samples
# ═══════════════════════════════════════════════════════════════════════════

def _add_label(img: Image.Image, text: str, bg_color: str) -> Image.Image:
    """Burn a small label into the bottom-left of the image."""
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("segoeui.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 6
    x, y = 8, img.height - th - pad * 2 - 8
    draw.rounded_rectangle([x, y, x + tw + pad * 2, y + th + pad * 2], radius=6, fill=bg_color)
    draw.text((x + pad, y + pad), text, fill="white", font=font)
    return img


def generate_real_landscape():
    """Simulate a photograph-like landscape with natural noise and varied textures."""
    w, h = 640, 480
    arr = np.zeros((h, w, 3), dtype=np.uint8)

    # Sky gradient with slight color variation
    for y in range(h // 2):
        t = y / (h // 2)
        r = int(60 + 80 * t + RNG.integers(-3, 4))
        g = int(120 + 60 * t + RNG.integers(-3, 4))
        b = int(200 - 40 * t + RNG.integers(-2, 3))
        arr[y, :] = [max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))]

    # Ground with brownish-green texture
    for y in range(h // 2, h):
        t = (y - h // 2) / (h // 2)
        for x in range(w):
            noise = RNG.integers(-15, 16)
            r = int(80 + 40 * t + noise)
            g = int(110 + 20 * t + noise)
            b = int(50 + 10 * t + noise // 2)
            arr[y, x] = [max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))]

    # Add some "trees" (dark green triangles with noise)
    for _ in range(8):
        cx = RNG.integers(40, w - 40)
        base_y = h // 2 + RNG.integers(-10, 30)
        tree_h = RNG.integers(60, 150)
        tree_w = RNG.integers(30, 60)
        for ty in range(tree_h):
            spread = int(tree_w * (ty / tree_h))
            for tx in range(-spread, spread + 1):
                px, py = cx + tx, base_y - tree_h + ty
                if 0 <= px < w and 0 <= py < h:
                    n = RNG.integers(-10, 11)
                    arr[py, px] = [max(0, min(255, 30 + n)), max(0, min(255, 70 + n)), max(0, min(255, 20 + n))]

    # Add sensor-like noise (characteristic of real photos)
    sensor_noise = RNG.normal(0, 12, (h, w, 3)).astype(np.int16)
    arr = np.clip(arr.astype(np.int16) + sensor_noise, 0, 255).astype(np.uint8)

    img = Image.fromarray(arr)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.3))
    img = _add_label(img, "SAMPLE: Real Landscape Photo", "#0078D4")
    img.save(SAMPLES_DIR / "real_landscape.png", exif=_make_exif())
    print("  ✓ real_landscape.png")


def generate_real_street():
    """Simulate an urban street photo with varied noise and natural imperfections."""
    w, h = 640, 480
    arr = np.zeros((h, w, 3), dtype=np.uint8)

    # Grey sky
    for y in range(h // 3):
        t = y / (h // 3)
        v = int(180 - 30 * t + RNG.integers(-5, 6))
        arr[y, :] = [v, v, max(0, v + 5)]

    # Road (dark grey)
    for y in range(h // 3, h):
        for x in range(w):
            n = RNG.integers(-8, 9)
            v = int(80 + n)
            arr[y, x] = [max(0, min(255, v)), max(0, min(255, v)), max(0, min(255, v))]

    # Buildings (rectangles with windows)
    for i in range(5):
        bx = i * (w // 5) + RNG.integers(5, 20)
        bw = w // 5 - RNG.integers(20, 40)
        bh = RNG.integers(120, 280)
        by = h // 3 - bh + RNG.integers(0, 40)
        color_r = RNG.integers(100, 200)
        color_g = RNG.integers(90, 180)
        color_b = RNG.integers(80, 170)

        for y in range(max(0, by), min(h, by + bh)):
            for x in range(max(0, bx), min(w, bx + bw)):
                n = RNG.integers(-6, 7)
                arr[y, x] = [
                    max(0, min(255, color_r + n)),
                    max(0, min(255, color_g + n)),
                    max(0, min(255, color_b + n)),
                ]

        # Windows
        for wy in range(by + 10, by + bh - 15, 25):
            for wx in range(bx + 8, bx + bw - 8, 18):
                if 0 <= wy < h - 12 and 0 <= wx < w - 10:
                    win_v = RNG.integers(180, 240)
                    for dy in range(10):
                        for dx in range(8):
                            py, px = wy + dy, wx + dx
                            if 0 <= py < h and 0 <= px < w:
                                arr[py, px] = [win_v, win_v, max(0, min(255, win_v + 15))]

    # Natural noise
    noise = RNG.normal(0, 10, (h, w, 3)).astype(np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    img = Image.fromarray(arr)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.3))
    img = _add_label(img, "SAMPLE: Real Street Photo", "#0078D4")
    img.save(SAMPLES_DIR / "real_street.png", exif=_make_exif())
    print("  ✓ real_street.png")


def generate_ai_portrait():
    """Generate a smooth, overly-perfect portrait typical of AI-generated images."""
    w, h = 512, 512
    arr = np.zeros((h, w, 3), dtype=np.uint8)

    # Perfectly uniform background (very uniform — AI-like)
    arr[:, :] = [40, 35, 55]

    # Face oval (very smooth, perfectly symmetric)
    cy, cx = h // 2 - 20, w // 2
    for y in range(h):
        for x in range(w):
            dy = (y - cy) / 130
            dx = (x - cx) / 100
            d = math.sqrt(dy * dy + dx * dx)
            if d < 1.0:
                skin = [220, 190, 165]
                # Perfect smooth gradient — no noise (AI artifact)
                factor = 1.0 - d * 0.15
                arr[y, x] = [int(c * factor) for c in skin]

    # Eyes (perfectly symmetrical — AI tell)
    for ex_off in [-35, 35]:
        ex, ey = cx + ex_off, cy - 15
        for y in range(ey - 12, ey + 12):
            for x in range(ex - 18, ex + 18):
                if 0 <= y < h and 0 <= x < w:
                    dy = (y - ey) / 12
                    dx = (x - ex) / 18
                    if dy * dy + dx * dx < 1.0:
                        arr[y, x] = [240, 240, 245]
                    # Iris
                    ir = (y - ey) ** 2 / 64 + (x - ex) ** 2 / 64
                    if ir < 1.0:
                        arr[y, x] = [70, 130, 180]
                    # Pupil
                    pr = (y - ey) ** 2 / 25 + (x - ex) ** 2 / 25
                    if pr < 1.0:
                        arr[y, x] = [15, 15, 20]

    # Smooth mouth
    my = cy + 45
    for y in range(my - 5, my + 10):
        for x in range(cx - 30, cx + 30):
            if 0 <= y < h and 0 <= x < w:
                dx = (x - cx) / 30
                dy = (y - my) / 8
                if dx * dx + dy * dy < 1.0:
                    arr[y, x] = [190, 120, 110]

    # No noise at all — perfectly smooth (AI hallmark)
    img = Image.fromarray(arr)
    img = img.filter(ImageFilter.GaussianBlur(radius=2.5))
    img = _add_label(img, "SAMPLE: AI-Generated Portrait", "#E81123")
    img.save(SAMPLES_DIR / "ai_portrait.png")  # No EXIF — AI images lack metadata
    print("  ✓ ai_portrait.png")


def generate_ai_abstract():
    """Generate smooth, unnaturally perfect abstract art — typical of AI generators."""
    w, h = 640, 480
    arr = np.zeros((h, w, 3), dtype=np.float64)

    # Perfectly smooth colour waves (no noise)
    for y in range(h):
        for x in range(w):
            r = 128 + 127 * math.sin(x * 0.02 + y * 0.01)
            g = 128 + 127 * math.sin(x * 0.015 - y * 0.02 + 2)
            b = 128 + 127 * math.sin(x * 0.01 + y * 0.025 + 4)
            arr[y, x] = [r, g, b]

    # Smooth circles overlay
    for _ in range(12):
        cx2 = RNG.integers(50, w - 50)
        cy2 = RNG.integers(50, h - 50)
        radius = RNG.integers(40, 120)
        cr = RNG.integers(50, 255)
        cg = RNG.integers(50, 255)
        cb = RNG.integers(50, 255)
        for y in range(max(0, cy2 - radius), min(h, cy2 + radius)):
            for x in range(max(0, cx2 - radius), min(w, cx2 + radius)):
                d = math.sqrt((x - cx2) ** 2 + (y - cy2) ** 2)
                if d < radius:
                    alpha = 0.5 * (1 - d / radius)
                    arr[y, x] = [
                        arr[y, x][0] * (1 - alpha) + cr * alpha,
                        arr[y, x][1] * (1 - alpha) + cg * alpha,
                        arr[y, x][2] * (1 - alpha) + cb * alpha,
                    ]

    arr = np.clip(arr, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    img = img.filter(ImageFilter.GaussianBlur(radius=3.0))
    img = _add_label(img, "SAMPLE: AI-Generated Abstract Art", "#E81123")
    img.save(SAMPLES_DIR / "ai_abstract.png")  # No EXIF — AI images lack metadata
    print("  ✓ ai_abstract.png")


def _make_exif() -> bytes:
    """Create minimal EXIF data to mimic a real camera photo."""
    import struct
    # Minimal TIFF/EXIF header — just enough so PIL detects exif presence
    header = b"Exif\x00\x00"
    # Little-endian TIFF header
    tiff = b"II"  # little endian
    tiff += struct.pack("<H", 42)  # TIFF magic
    tiff += struct.pack("<I", 8)   # offset to first IFD
    # IFD with 1 entry: ImageDescription
    tiff += struct.pack("<H", 1)   # 1 entry
    desc = b"Sample photo for NPU demo"
    tiff += struct.pack("<HHI", 0x010E, 2, len(desc) + 1)  # tag, ASCII type, count
    if len(desc) + 1 <= 4:
        tiff += desc + b"\x00" * (4 - len(desc))
    else:
        tiff += struct.pack("<I", 8 + 2 + 12 + 4)  # offset to data
    tiff += struct.pack("<I", 0)  # next IFD = 0
    tiff += desc + b"\x00"
    return header + tiff


# ═══════════════════════════════════════════════════════════════════════════
#  Video Samples
# ═══════════════════════════════════════════════════════════════════════════

def generate_real_video():
    """Create a short video simulating hand-held nature footage with natural shake and noise."""
    if not _CV2:
        print("  ⚠ Skipping real video — OpenCV not available")
        return

    w, h, fps, duration = 320, 240, 24, 3
    path = str(SAMPLES_DIR / "real_nature.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, (w, h))

    for i in range(fps * duration):
        t = i / fps
        frame = np.zeros((h, w, 3), dtype=np.uint8)

        # Sky with slight temporal variation
        sky_shift = int(5 * math.sin(t * 0.8))
        for y in range(h // 2):
            v = int(140 + 40 * (y / (h // 2)) + sky_shift)
            frame[y, :] = [max(0, min(255, v + 40)), max(0, min(255, v)), max(0, min(255, v - 20))]

        # Ground with hand-shake offset
        shake_x = int(3 * math.sin(t * 5.5 + 1.2))
        shake_y = int(2 * math.sin(t * 4.3))
        for y in range(h // 2, h):
            gy = y + shake_y
            for x in range(w):
                gx = x + shake_x
                n = RNG.integers(-12, 13)
                green = int(80 + 30 * math.sin(gx * 0.05 + gy * 0.04 + t) + n)
                frame[y, x] = [max(0, min(255, 40 + n)), max(0, min(255, green)), max(0, min(255, 30 + n))]

        # Sensor noise
        noise = RNG.normal(0, 10, (h, w, 3)).astype(np.int16)
        frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        # Slight blur (lens)
        frame = cv2.GaussianBlur(frame, (3, 3), 0.5)

        writer.write(frame)

    writer.release()
    _burn_label_on_video(path, "SAMPLE: Real Nature Footage", (0, 120, 212))
    print("  ✓ real_nature.mp4")


def generate_ai_video():
    """Create a short video simulating AI-generated footage — smooth, no noise, periodic patterns."""
    if not _CV2:
        print("  ⚠ Skipping AI video — OpenCV not available")
        return

    w, h, fps, duration = 320, 240, 24, 3
    path = str(SAMPLES_DIR / "ai_generated.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, (w, h))

    for i in range(fps * duration):
        t = i / fps
        frame = np.zeros((h, w, 3), dtype=np.uint8)

        # Perfectly smooth animated gradient (no noise at all)
        for y in range(h):
            for x in range(w):
                r = int(128 + 127 * math.sin(x * 0.03 + t * 1.5))
                g = int(128 + 127 * math.sin(y * 0.03 + t * 1.2 + 2))
                b = int(128 + 127 * math.sin((x + y) * 0.02 + t * 0.8 + 4))
                frame[y, x] = [max(0, min(255, b)), max(0, min(255, g)), max(0, min(255, r))]

        # Perfectly smooth circle moving across frame
        cx = int(w // 2 + 80 * math.sin(t * 2))
        cy = int(h // 2 + 40 * math.cos(t * 1.5))
        cv2.circle(frame, (cx, cy), 40, (200, 180, 255), -1, lineType=cv2.LINE_AA)

        # Heavy blur — unnaturally smooth
        frame = cv2.GaussianBlur(frame, (7, 7), 2.0)

        writer.write(frame)

    writer.release()
    _burn_label_on_video(path, "SAMPLE: AI-Generated Video", (17, 35, 232))
    print("  ✓ ai_generated.mp4")


def _burn_label_on_video(path: str, text: str, color: tuple):
    """Burn a text label into the first few seconds of a video."""
    if not _CV2:
        return
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    tmp_path = path + ".tmp.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(tmp_path, fourcc, fps, (w, h))

    for _ in range(total):
        ret, frame = cap.read()
        if not ret:
            break
        # Label background
        cv2.rectangle(frame, (4, h - 30), (len(text) * 9 + 16, h - 4), (0, 0, 0), -1)
        cv2.putText(frame, text, (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)
        writer.write(frame)

    cap.release()
    writer.release()
    os.replace(tmp_path, path)


# ═══════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("Generating sample content for NPU Content Authenticity Analyzer demo...\n")
    print("Images:")
    generate_real_landscape()
    generate_real_street()
    generate_ai_portrait()
    generate_ai_abstract()
    print("\nVideos:")
    generate_real_video()
    generate_ai_video()
    print(f"\nAll samples saved to: {SAMPLES_DIR}")
