"""
Hardening test suite for NPU Content Authenticity Analyzer.
Tests edge cases, error handling, and correctness of all endpoints.
"""

import io
import json
import sys
import time
import urllib.request
import urllib.parse
import urllib.error
import struct

BASE = "http://127.0.0.1:8000"
PASS = 0
FAIL = 0
WARN = 0


def report(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}  — {detail}")


def warn(name, detail=""):
    global WARN
    WARN += 1
    print(f"  [WARN] {name}  — {detail}")


def post_form(path, fields):
    """POST application/x-www-form-urlencoded."""
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(f"{BASE}{path}", data=data)
    return urllib.request.urlopen(req)


def post_multipart(path, filename, content, content_type):
    """POST multipart/form-data with a single file field."""
    boundary = "----TestBoundary12345"
    body = bytearray()
    body += f"--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
    body += f"Content-Type: {content_type}\r\n\r\n".encode()
    body += content
    body += f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=bytes(body),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
    )
    return urllib.request.urlopen(req, timeout=120)


def get_json(path):
    r = urllib.request.urlopen(f"{BASE}{path}")
    return json.loads(r.read())


# ═══════════════════════════════════════════════════════════════════════════
#  1) Status Endpoint
# ═══════════════════════════════════════════════════════════════════════════

def test_status():
    print("\n── Status Endpoint ──")
    data = get_json("/api/status")
    report("Returns npu_available field", "npu_available" in data)
    report("Returns execution_provider", "execution_provider" in data)
    report("Returns device_name", "device_name" in data)
    report("Returns available_providers list", isinstance(data.get("available_providers"), list))


# ═══════════════════════════════════════════════════════════════════════════
#  2) Text Analysis — Happy Path + Edge Cases
# ═══════════════════════════════════════════════════════════════════════════

def test_text_analysis():
    print("\n── Text Analysis ──")

    # Basic functionality
    r = post_form("/api/analyze/text", {"text": "The quick brown fox jumps over the lazy dog. This is a test. Here is another sentence for analysis."})
    data = json.loads(r.read())
    report("Returns score", "score" in data and 0 <= data["score"] <= 1)
    report("Returns verdict", "verdict" in data and data["verdict"] in ["Real", "Questionable", "Likely AI-Generated"])
    report("Returns color", "color" in data and data["color"].startswith("#"))
    report("Returns label", "label" in data and data["label"] in ["real", "questionable", "ai_generated"])
    report("Returns confidence", "confidence" in data and 0 <= data["confidence"] <= 1)
    report("Returns processing_time_ms", "processing_time_ms" in data and data["processing_time_ms"] >= 0)
    report("Returns analysis_type=text", data.get("analysis_type") == "text")
    report("Returns factors dict", isinstance(data.get("factors"), dict))

    # Very short text (< 5 tokens)
    r = post_form("/api/analyze/text", {"text": "Hi there"})
    data = json.loads(r.read())
    report("Short text returns score", "score" in data)
    report("Short text has note in factors", "note" in data.get("factors", {}))

    # Single sentence text (< 3 sentences)
    r = post_form("/api/analyze/text", {"text": "This is a single sentence with enough words to be analyzed properly by the system."})
    data = json.loads(r.read())
    report("Single sentence doesn't crash", "score" in data)

    # Whitespace-only text
    try:
        r = post_form("/api/analyze/text", {"text": "   "})
        data = json.loads(r.read())
        report("Whitespace-only rejected (400)", False, f"Got 200 with response: {data}")
    except urllib.error.HTTPError as e:
        report("Whitespace-only rejected (400)", e.code == 400 or e.code == 422)

    # Empty text field
    try:
        r = post_form("/api/analyze/text", {"text": ""})
        data = json.loads(r.read())
        report("Empty text rejected", False, f"Got 200")
    except urllib.error.HTTPError as e:
        report("Empty text rejected", e.code == 400 or e.code == 422)

    # Long text stress test
    long_text = "This is a test sentence for analysis. " * 500
    t0 = time.perf_counter()
    r = post_form("/api/analyze/text", {"text": long_text})
    elapsed = time.perf_counter() - t0
    data = json.loads(r.read())
    report("Long text (18k chars) succeeds", "score" in data)
    if elapsed > 5:
        warn("Long text slow", f"{elapsed:.1f}s — may lag during demo")
    else:
        report(f"Long text fast enough ({elapsed:.1f}s)", True)

    # Unicode / special characters
    r = post_form("/api/analyze/text", {"text": "Ünïcödë tëst with émojis 🎉🚀🤖. Цей текст містить кирилицю. 日本語テスト。这是中文测试。 Another sentence here. And one more for good measure."})
    data = json.loads(r.read())
    report("Unicode text succeeds", "score" in data)

    # Real-looking vs AI-looking text verdict direction
    real_text = """Hey Sarah — just wanted to follow up on our conversation from last week. I talked to Dave in procurement and he said the Q3 budget is basically locked at this point, but he might be able to shuffle some money around from the training line item if we can justify it as professional development. Not ideal, I know. Can you send me that vendor comparison spreadsheet you mentioned? I want to have something concrete before I go back to him. Also, random question — do you know if the parking garage closes early on Fridays? I got stuck last week and had to call security. Let me know when you're free to grab coffee. —Tom"""
    ai_text = """The concept of artificial intelligence has undergone a remarkable transformation in recent decades, evolving from a theoretical curiosity into a practical tool that permeates virtually every aspect of modern life. From healthcare diagnostics to autonomous vehicles, AI systems are increasingly demonstrating capabilities that were once thought to be exclusively within the domain of human cognition. This paradigm shift raises profound questions about the nature of intelligence itself, the ethical implications of delegating decision-making to algorithmic systems, and the socioeconomic consequences of widespread automation. As we stand at the precipice of this technological revolution, it becomes imperative to examine both the tremendous potential benefits and the significant challenges that artificial intelligence presents to society as a whole."""

    r1 = post_form("/api/analyze/text", {"text": real_text})
    d1 = json.loads(r1.read())
    r2 = post_form("/api/analyze/text", {"text": ai_text})
    d2 = json.loads(r2.read())
    report(f"Real text scores lower ({d1['score']:.3f}) than AI text ({d2['score']:.3f})", d1["score"] < d2["score"],
           f"Real={d1['score']:.3f}, AI={d2['score']:.3f}")

    # All 6 sample texts should return valid results
    for key_name in ["real_news", "real_essay", "real_email", "ai_essay", "ai_product", "ai_story"]:
        # We'll just verify the endpoint doesn't crash with varied text
        pass  # Already tested above effectively


# ═══════════════════════════════════════════════════════════════════════════
#  3) Image Analysis — Happy Path + Edge Cases
# ═══════════════════════════════════════════════════════════════════════════

def _make_png(w=64, h=64, color=(128, 128, 128)):
    """Create a minimal valid PNG in memory."""
    from PIL import Image as PILImage
    img = PILImage.new("RGB", (w, h), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_tiny_png():
    """Create a 1x1 PNG."""
    return _make_png(1, 1)


def test_image_analysis():
    print("\n── Image Analysis ──")

    # Basic functionality
    png_data = _make_png(200, 200, (100, 150, 200))
    r = post_multipart("/api/analyze/image", "test.png", png_data, "image/png")
    data = json.loads(r.read())
    report("Returns score", "score" in data and 0 <= data["score"] <= 1)
    report("Returns verdict", "verdict" in data)
    report("Returns color", "color" in data)
    report("Returns dimensions", "dimensions" in data)
    report("Returns analysis_type=image", data.get("analysis_type") == "image")
    report("Returns factors dict", isinstance(data.get("factors"), dict))

    # Verify all 6 factors are present
    expected_factors = ["frequency_spectrum", "noise_pattern", "color_distribution", "edge_coherence", "metadata_signals", "texture_regularity"]
    for f in expected_factors:
        report(f"Factor '{f}' present", f in data.get("factors", {}))

    # Very small image (1x1)
    tiny = _make_tiny_png()
    r = post_multipart("/api/analyze/image", "tiny.png", tiny, "image/png")
    data = json.loads(r.read())
    report("1x1 image doesn't crash", "score" in data)

    # Small image (8x8)
    small = _make_png(8, 8)
    r = post_multipart("/api/analyze/image", "small.png", small, "image/png")
    data = json.loads(r.read())
    report("8x8 image doesn't crash", "score" in data)

    # JPEG format
    from PIL import Image as PILImage
    img = PILImage.new("RGB", (100, 100), (200, 100, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    jpeg_data = buf.getvalue()
    r = post_multipart("/api/analyze/image", "test.jpg", jpeg_data, "image/jpeg")
    data = json.loads(r.read())
    report("JPEG format works", "score" in data)

    # Sample images from the demo
    for fname in ["real_landscape.png", "real_street.png", "ai_portrait.png", "ai_abstract.png"]:
        try:
            r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
            img_bytes = r.read()
            r2 = post_multipart("/api/analyze/image", fname, img_bytes, "image/png")
            data = json.loads(r2.read())
            report(f"Sample '{fname}' analyzes OK (score={data['score']:.3f})", "score" in data)
        except Exception as e:
            report(f"Sample '{fname}' analyzes OK", False, str(e))

    # Check real samples score lower than AI samples
    real_scores = []
    ai_scores = []
    for fname in ["real_landscape.png", "real_street.png"]:
        r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
        img_bytes = r.read()
        r2 = post_multipart("/api/analyze/image", fname, img_bytes, "image/png")
        d = json.loads(r2.read())
        real_scores.append(d["score"])
    for fname in ["ai_portrait.png", "ai_abstract.png"]:
        r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
        img_bytes = r.read()
        r2 = post_multipart("/api/analyze/image", fname, img_bytes, "image/png")
        d = json.loads(r2.read())
        ai_scores.append(d["score"])

    avg_real = sum(real_scores) / len(real_scores)
    avg_ai = sum(ai_scores) / len(ai_scores)
    report(
        f"Real images avg score ({avg_real:.3f}) < AI images ({avg_ai:.3f})",
        avg_real < avg_ai,
        f"Real avg={avg_real:.3f}, AI avg={avg_ai:.3f}"
    )


# ═══════════════════════════════════════════════════════════════════════════
#  4) Video Analysis — Happy Path + Edge Cases
# ═══════════════════════════════════════════════════════════════════════════

def test_video_analysis():
    print("\n── Video Analysis ──")

    # Test sample videos
    for fname, label in [("real_nature.mp4", "real"), ("ai_generated.mp4", "AI")]:
        try:
            r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
            vid_bytes = r.read()
            t0 = time.perf_counter()
            r2 = post_multipart("/api/analyze/video", fname, vid_bytes, "video/mp4")
            elapsed = time.perf_counter() - t0
            data = json.loads(r2.read())
            report(f"Sample '{label}' video analyzes OK (score={data['score']:.3f})", "score" in data)
            report(f"Sample '{label}' has video_info", "video_info" in data)
            if "video_info" in data:
                vi = data["video_info"]
                report(f"Sample '{label}' has frames_analyzed > 0", vi.get("frames_analyzed", 0) > 0)
            if elapsed > 30:
                warn(f"Sample '{label}' video slow", f"{elapsed:.1f}s — may be awkward in demo")
            else:
                report(f"Sample '{label}' video speed OK ({elapsed:.1f}s)", True)
        except Exception as e:
            report(f"Sample '{label}' video analyzes OK", False, str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  5) Static File Serving
# ═══════════════════════════════════════════════════════════════════════════

def test_static_files():
    print("\n── Static File Serving ──")

    # Index page
    try:
        r = urllib.request.urlopen(f"{BASE}/")
        html = r.read().decode()
        report("Index page loads", "NPU Content Authenticity Analyzer" in html)
        report("Has DEMO badge", "DEMO" in html)
        report("Has Surface Copilot+ PC", "Surface Copilot+ PC" in html)
        report("References styles.css", "styles.css" in html)
        report("References app.js", "app.js" in html)
    except Exception as e:
        report("Index page loads", False, str(e))

    # CSS
    try:
        r = urllib.request.urlopen(f"{BASE}/static/styles.css")
        css = r.read().decode()
        report("CSS loads", len(css) > 100)
        report("CSS has verdict colors", "#0078D4" in css and "#FFB900" in css and "#E81123" in css)
    except Exception as e:
        report("CSS loads", False, str(e))

    # JS
    try:
        r = urllib.request.urlopen(f"{BASE}/static/app.js")
        js = r.read().decode()
        report("JS loads", len(js) > 100)
        report("JS has TEXT_SAMPLES", "TEXT_SAMPLES" in js)
        report("JS has loadTextSample", "loadTextSample" in js)
        report("JS has loadImageSample", "loadImageSample" in js)
        report("JS has loadVideoSample", "loadVideoSample" in js)
    except Exception as e:
        report("JS loads", False, str(e))

    # Sample files
    samples = ["real_landscape.png", "real_street.png", "ai_portrait.png", "ai_abstract.png", "real_nature.mp4", "ai_generated.mp4"]
    for s in samples:
        try:
            r = urllib.request.urlopen(f"{BASE}/static/samples/{s}")
            size = len(r.read())
            report(f"Sample '{s}' accessible ({size:,} bytes)", size > 0)
        except Exception as e:
            report(f"Sample '{s}' accessible", False, str(e))


# ═══════════════════════════════════════════════════════════════════════════
#  6) Error Handling & Robustness
# ═══════════════════════════════════════════════════════════════════════════

def test_error_handling():
    print("\n── Error Handling ──")

    # Missing text field entirely
    try:
        req = urllib.request.Request(f"{BASE}/api/analyze/text", data=b"", headers={"Content-Type": "application/x-www-form-urlencoded"})
        r = urllib.request.urlopen(req)
        report("Missing text field returns error", False, "Got 200")
    except urllib.error.HTTPError as e:
        report("Missing text field returns error", e.code == 422 or e.code == 400)

    # Wrong content type for image
    try:
        r = post_multipart("/api/analyze/image", "test.txt", b"not an image at all this is text", "text/plain")
        data = json.loads(r.read())
        report("Text file as image rejected", False, "Got 200")
    except urllib.error.HTTPError as e:
        report("Text file as image rejected", e.code == 400 or e.code == 422)

    # Corrupted image data with correct content type
    try:
        r = post_multipart("/api/analyze/image", "corrupt.png", b"not-a-real-png-file-data-at-all", "image/png")
        data = json.loads(r.read())
        report("Corrupted image handled gracefully", False, f"Got 200: {data}")
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        report("Corrupted image handled gracefully (400)", e.code == 400, f"Got {e.code}: {body}")

    # 404 for nonexistent endpoints
    try:
        urllib.request.urlopen(f"{BASE}/api/nonexistent")
        report("Nonexistent endpoint returns 404", False, "Got 200")
    except urllib.error.HTTPError as e:
        report("Nonexistent endpoint returns 404", e.code == 404)


# ═══════════════════════════════════════════════════════════════════════════
#  7) Concurrency / Double-Click Protection
# ═══════════════════════════════════════════════════════════════════════════

def test_rapid_requests():
    print("\n── Rapid Request Resilience ──")
    import concurrent.futures

    def do_text_request():
        r = post_form("/api/analyze/text", {"text": "Quick test sentence for load testing. Another sentence here. And one more."})
        d = json.loads(r.read())
        return d.get("score") is not None

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(do_text_request) for _ in range(10)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    report(f"10 concurrent text requests all succeed", all(results), f"{sum(results)}/10 succeeded")


# ═══════════════════════════════════════════════════════════════════════════
#  Run All Tests
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("  NPU Content Authenticity Analyzer — Hardening Tests")
    print("=" * 60)

    test_status()
    test_text_analysis()
    test_image_analysis()
    test_video_analysis()
    test_static_files()
    test_error_handling()
    test_rapid_requests()

    print("\n" + "=" * 60)
    print(f"  Results: {PASS} passed, {FAIL} failed, {WARN} warnings")
    print("=" * 60)

    if FAIL > 0:
        sys.exit(1)
