"""Wait for the server to start, then run the score check."""
import time
import urllib.request
import json

BASE = "http://127.0.0.1:8000"

# Wait for server
for i in range(30):
    try:
        r = urllib.request.urlopen(f"{BASE}/api/status", timeout=5)
        print("Server UP.")
        break
    except Exception:
        print(f"Waiting... ({i+1})")
        time.sleep(5)
else:
    print("TIMEOUT: server never came up")
    exit(1)


def post_multipart(path, filename, content, content_type):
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


print("\n=== Image Samples ===")
for fname in ["real_landscape.png", "real_street.png", "ai_portrait.png", "ai_abstract.png"]:
    r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
    img_bytes = r.read()
    r2 = post_multipart("/api/analyze/image", fname, img_bytes, "image/png")
    d = json.loads(r2.read())
    print(f"  {fname}: score={d['score']:.3f} verdict={d['verdict']} color={d['color']}")

print("\n=== Video Samples ===")
for fname in ["real_nature.mp4", "ai_generated.mp4"]:
    r = urllib.request.urlopen(f"{BASE}/static/samples/{fname}")
    vid_bytes = r.read()
    r2 = post_multipart("/api/analyze/video", fname, vid_bytes, "video/mp4")
    d = json.loads(r2.read())
    print(f"  {fname}: score={d['score']:.3f} verdict={d['verdict']} color={d['color']}")
