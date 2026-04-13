# NPU Content Authenticity Analyzer

A Surface Copilot+ PC prototype that uses the Neural Processing Unit (NPU) via ONNX Runtime DirectML to analyze whether text, images, and video content is real or AI-generated — entirely on-device with zero cloud dependencies.

## On-Device AI Prototypes & Sample Code

### Overview

This repository contains prototypes, demos, and sample code that illustrate patterns for building on-device AI solutions. The content is provided for educational and demonstration purposes only to help developers explore ideas and implementation approaches.

This repository does not contain Microsoft products and is not a supported or production-ready offering.

### Prototype & Sample Code Disclosure

- All code and demos are experimental prototypes or samples.
- They may be incomplete, change without notice, or be removed at any time.
- The contents are provided "as-is," without warranties or guarantees of any kind.

### No Product, Performance, or Business Claims

- This repository makes no claims about performance, accuracy, productivity, efficiency, cost savings, reliability, or security.
- Any example outputs, screenshots, or logs are illustrative only and should not be interpreted as typical or expected results.

### AI Output Variability

- AI and machine-learning outputs may be non-deterministic, incomplete, or incorrect.
- Example outputs shown here are not guaranteed and may vary across runs, devices, or environments.

### Responsible AI Considerations

- These samples are intended to demonstrate technical patterns, not validated AI systems.
- Developers are responsible for evaluating fairness, reliability, privacy, accessibility, and safety before using similar approaches in real applications.
- Do not deploy AI solutions based on this code without appropriate testing, human oversight, and safeguards.

### Data & Fictitious Content

- Any names, data, or scenarios used in examples are fictitious and for illustration only.
- Do not use real personal, customer, or confidential data without proper authorization and protections.

### Third-Party Components

- The repository may reference third-party libraries or tools.
- Use of those components is subject to their respective licenses and terms.

### No Support

Microsoft does not provide support, SLAs, or warranties for the contents of this repository.

### Summary

By using this repository, you acknowledge that it contains illustrative prototypes and sample code only, not supported or production-ready software.

---

## Color Coding

| Color  | Meaning                          |
|--------|----------------------------------|
| 🔵 Blue   | High probability content is **real** |
| 🟡 Yellow | Content is **questionable**       |
| 🔴 Red    | Content is likely **AI-generated** |

## Requirements

- Windows 11 with a Copilot+ PC (Snapdragon X, Intel Core Ultra, or AMD Ryzen AI)
- Python 3.10+
- NPU drivers installed (DirectML-compatible)

## Quick Start

```bash
# 1. Create a virtual environment
python -m venv .venv
.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download / create ONNX models
python setup_models.py

# 4. Run the application
python run.py
```

Open your browser to **http://localhost:8000** to use the analyzer.

## Architecture

- **Backend**: FastAPI with ONNX Runtime DirectML for NPU-accelerated inference
- **Frontend**: Responsive web UI with real-time analysis results
- **Models** (loaded on NPU at startup):
  - **MobileNetV2** — Pre-trained ImageNet classifier; output-distribution statistics (entropy, confidence) serve as an image AI-detection signal
  - **Text Classifier MLP** — Small fully-connected network scoring text features on NPU
- **Analysis Engines**:
  - **Text**: Vocabulary richness, sentence variance, repetition patterns, Zipf's law fit, punctuation diversity + NPU neural-network scoring
  - **Image**: MobileNetV2 NPU inference, FFT frequency analysis, noise patterns, color distribution, edge coherence, metadata signals, texture regularity
  - **Video**: Frame extraction with per-frame image analysis and temporal consistency

## NPU Acceleration

The analyzer loads ONNX models into inference sessions on the DirectML execution provider at startup. MobileNetV2 (14 MB) runs real forward-pass inference on every image analyzed, and a text classifier MLP runs on every text input. If no NPU is available, it gracefully falls back to CPU execution. The UI shows the current execution provider and loaded models in real time.
