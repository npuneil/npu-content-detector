"""Launch script for NPU Content Authenticity Analyzer."""
import os
import sys

# Ensure the project root is on the path
project_root = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_root)
sys.path.insert(0, project_root)

from app.main import app, analyzer  # noqa: E402

if __name__ == "__main__":
    import uvicorn
    print("\n  NPU Content Authenticity Analyzer — DEMO")
    print("  Surface Copilot+ PC")
    print(f"  NPU Available: {analyzer.npu_available}")
    print(f"  Execution Provider: {analyzer.provider}\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)
