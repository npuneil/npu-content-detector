"""Final combined validation: wait for server, check scores, then run full test suite."""
import sys
import time
import urllib.request
import json
import subprocess

BASE = "http://127.0.0.1:8000"
PYTHON = r"C:\Users\neilmisak\npu-content-detector\.venv\Scripts\python.exe"
TEST_SCRIPT = r"C:\Users\neilmisak\npu-content-detector\test_hardening.py"

# Wait for server
print("Waiting for server...")
for i in range(30):
    try:
        r = urllib.request.urlopen(f"{BASE}/api/status", timeout=5)
        data = json.loads(r.read())
        print(f"Server UP — NPU: {data['npu_available']}, Provider: {data['execution_provider']}\n")
        break
    except Exception:
        print(f"  Waiting... ({i+1})")
        time.sleep(5)
else:
    print("TIMEOUT: server never came up")
    sys.exit(1)

# Run full test suite
print("Running full hardening test suite...\n")
result = subprocess.run([PYTHON, TEST_SCRIPT], timeout=600)
sys.exit(result.returncode)
