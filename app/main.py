"""
NPU Content Authenticity Analyzer — FastAPI Application
Surface Copilot+ PC DEMO
"""

import os
import time
import tempfile
import shutil
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from app.analyzer_v2 import NPUContentAnalyzer

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="NPU Content Authenticity Analyzer")
analyzer = NPUContentAnalyzer()

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/favicon.ico")
async def favicon():
    favicon_path = STATIC_DIR / "favicon.ico"
    if favicon_path.exists():
        return FileResponse(str(favicon_path))
    return JSONResponse(content={}, status_code=204)


@app.get("/")
async def root():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/status")
async def get_status():
    """Return NPU/device status information."""
    return {
        "npu_available": analyzer.npu_available,
        "execution_provider": analyzer.provider,
        "available_providers": analyzer.available_providers,
        "device_name": analyzer.device_name,
        "models_loaded": {
            "image_model": analyzer.image_model_name or None,
            "text_model": analyzer.text_model_name or None,
        },
    }


@app.post("/api/analyze/text")
async def analyze_text(text: str = Form(...)):
    """Analyze text content for AI-generation signals."""
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text input is required.")
    if len(text) > 50_000:
        raise HTTPException(status_code=400, detail="Text must be under 50,000 characters.")

    try:
        start = time.perf_counter()
        result = analyzer.analyze_text(text.strip())
        elapsed_ms = (time.perf_counter() - start) * 1000
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")

    result["processing_time_ms"] = round(elapsed_ms, 2)
    result["provider"] = analyzer.provider
    return result


@app.post("/api/analyze/image")
async def analyze_image(file: UploadFile = File(...)):
    """Analyze an uploaded image for AI-generation signals."""
    ct = file.content_type or ""
    if not (ct.startswith("image/") or ct == "application/octet-stream"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    contents = await file.read()
    if len(contents) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be under 20 MB.")
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        start = time.perf_counter()
        result = analyzer.analyze_image(contents)
        elapsed_ms = (time.perf_counter() - start) * 1000
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}")

    result["processing_time_ms"] = round(elapsed_ms, 2)
    result["provider"] = analyzer.provider
    return result


@app.post("/api/analyze/video")
async def analyze_video(file: UploadFile = File(...)):
    """Analyze an uploaded video for AI-generation signals."""
    ct = file.content_type or ""
    if not (ct.startswith("video/") or ct == "application/octet-stream"):
        raise HTTPException(status_code=400, detail="File must be a video.")

    contents = await file.read()
    if len(contents) > 100 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Video must be under 100 MB.")
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Write to a temp file so OpenCV can read it
    tmp_dir = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, "upload" + _video_ext(file.filename))
    try:
        with open(tmp_path, "wb") as f:
            f.write(contents)

        try:
            start = time.perf_counter()
            result = analyzer.analyze_video(tmp_path)
            elapsed_ms = (time.perf_counter() - start) * 1000
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not process video: {exc}")

        result["processing_time_ms"] = round(elapsed_ms, 2)
        result["provider"] = analyzer.provider
        return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _video_ext(filename: str | None) -> str:
    if filename:
        ext = Path(filename).suffix
        if ext:
            return ext
    return ".mp4"


if __name__ == "__main__":
    import uvicorn
    print("\n  NPU Content Authenticity Analyzer — DEMO")
    print("  Surface Copilot+ PC")
    print(f"  NPU Available: {analyzer.npu_available}")
    print(f"  Execution Provider: {analyzer.provider}\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)
