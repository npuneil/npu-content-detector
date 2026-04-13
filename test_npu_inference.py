"""Quick test: run text + image analysis and print scores/timing/nn factor."""
import os
import time
import json
import urllib.request
import urllib.parse

BASE = "http://127.0.0.1:8000"
SAMPLES = os.path.join(os.path.dirname(__file__), "static", "samples")

# Wait for server
print("Waiting for server...")
for _i in range(30):
    try:
        urllib.request.urlopen(f"{BASE}/api/status", timeout=5)
        print("Server UP.\n")
        break
    except Exception:
        print(f"  Waiting... ({_i+1})")
        time.sleep(5)
else:
    print("TIMEOUT: server never came up")
    exit(1)

# ── Text ──
text_real = (
    "Hey Sarah - just wanted to follow up on our conversation from last week. "
    "I talked to Dave in procurement and he said the Q3 budget is basically locked "
    "at this point, but he might be able to shuffle some money around from the "
    "training line item if we can justify it as professional development. Not ideal, "
    "I know. Can you send me that vendor comparison spreadsheet you mentioned? "
    "I want to have something concrete before I go back to him."
)
text_ai = (
    "The concept of artificial intelligence has undergone a remarkable transformation "
    "in recent decades, evolving from a theoretical curiosity into a practical tool "
    "that permeates virtually every aspect of modern life. From healthcare diagnostics "
    "to autonomous vehicles, AI systems are increasingly demonstrating capabilities "
    "that were once thought to be exclusively within the domain of human cognition."
)

print("=== Text Analysis ===")
for label, txt in [("Real text", text_real), ("AI text", text_ai)]:
    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"{BASE}/api/analyze/text",
        urllib.parse.urlencode({"text": txt}).encode(),
    )
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    ms = (time.perf_counter() - t0) * 1000
    nn = d["factors"].get("neural_network", {})
    print(f"  {label}: score={d['score']:.3f}  verdict={d['verdict']}  "
          f"color={d['color']}  time={ms:.0f}ms  nn_score={nn.get('score', 'N/A')}")

print()

# ── Images ──
print("=== Image Analysis ===")
for fn in ["real_landscape.png", "real_street.png", "ai_portrait.png", "ai_abstract.png"]:
    path = os.path.join(SAMPLES, fn)
    with open(path, "rb") as f:
        data = f.read()
    boundary = b"---boundary123---"
    body = (
        b"--" + boundary + b"\r\n"
        b'Content-Disposition: form-data; name="file"; filename="' + fn.encode() + b'"\r\n'
        b"Content-Type: image/png\r\n\r\n" + data + b"\r\n"
        b"--" + boundary + b"--\r\n"
    )
    req = urllib.request.Request(
        f"{BASE}/api/analyze/image",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary.decode()}",
            "Content-Length": str(len(body)),
        },
    )
    t0 = time.perf_counter()
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    ms = (time.perf_counter() - t0) * 1000
    nn = d["factors"].get("neural_network", {})
    print(f"  {fn}: score={d['score']:.3f}  verdict={d['verdict']}  "
          f"color={d['color']}  time={ms:.0f}ms  nn_score={nn.get('score', 'N/A')}")

print()

# ── Videos ──
print("=== Video Analysis ===")
for fn in ["real_nature.mp4", "ai_generated.mp4"]:
    path = os.path.join(SAMPLES, fn)
    with open(path, "rb") as f:
        data = f.read()
    boundary = b"---boundary456---"
    body = (
        b"--" + boundary + b"\r\n"
        b'Content-Disposition: form-data; name="file"; filename="' + fn.encode() + b'"\r\n'
        b"Content-Type: video/mp4\r\n\r\n" + data + b"\r\n"
        b"--" + boundary + b"--\r\n"
    )
    req = urllib.request.Request(
        f"{BASE}/api/analyze/video",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary.decode()}",
            "Content-Length": str(len(body)),
        },
    )
    t0 = time.perf_counter()
    r = urllib.request.urlopen(req)
    d = json.loads(r.read())
    ms = (time.perf_counter() - t0) * 1000
    nn_scores = []
    if "frame_analysis" in d.get("factors", {}):
        print(f"  {fn}: score={d['score']:.3f}  verdict={d['verdict']}  "
              f"color={d['color']}  time={ms:.0f}ms  frames={d['video_info']['frames_analyzed']}")
