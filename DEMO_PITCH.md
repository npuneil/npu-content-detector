# NPU Content Authenticity Analyzer — 90-Second Demo Pitch

## Opening (15 seconds)

> "One of the biggest challenges in the AI era is trust — how do you know if the content you're looking at is real or AI-generated? Today I want to show you something we built that runs entirely on-device, right here on this Surface Copilot+ PC, using the Neural Processing Unit to analyze content in real time."

## Demo Flow (60 seconds)

### Text Analysis (~20s)
> "Let's start with text. I'll load a real email — casual, personal, someone following up about a budget question."

*Click "Real Email" chip → Wait for analysis → Blue verdict appears*

> "The system runs a neural network on the NPU alongside statistical analysis — vocabulary patterns, sentence rhythm, punctuation diversity. It scores this as **Real** with high confidence."

*Click "AI Essay" chip → Wait for analysis → Red verdict appears*

> "Now an AI-generated essay. Notice the difference — uniform sentence structure, predictable vocabulary. The system flags it as **Likely AI-Generated**. Sub-second, entirely on-device."

### Image Analysis (~20s)
> "Images are where this gets really interesting. We run MobileNetV2 — a real pre-trained neural network — directly on the NPU through DirectML."

*Click "Real Landscape" chip → Wait for analysis → Blue verdict*

> "Real photo — the model recognizes natural scene features, metadata checks out. **Real**, high confidence."

*Click "AI Portrait" chip → Wait for analysis → Yellow/Red verdict*

> "AI-generated portrait — the neural network's prediction entropy spikes, noise patterns are too uniform, no camera metadata. Flagged as **Questionable**."

### Video Analysis (~20s)
> "And we can do this for video too — the system samples frames across the timeline, runs each through the same pipeline, and analyzes temporal consistency."

*Click "Real Nature" chip → Wait for analysis*

> "Ten frames analyzed on the NPU in under a second. The system evaluates frame-by-frame patterns plus how consistently those patterns hold across time."

## Closer (15 seconds)

> "Everything you just saw — text, image, and video analysis — ran entirely on-device using the NPU. No cloud, no API calls, no data leaving the machine. That's the power of Copilot+ PCs: real AI workloads running locally, privately, at silicon speed. This is what on-device AI makes possible."

---

## Demo Tips

- **Pre-warm the server** before the audience arrives — the first image inference takes ~1-2s for DirectML graph compilation, then subsequent ones are 150-200ms
- **Start with text** (fastest, most dramatic color contrast: blue → red)
- **Click sample chips** — they auto-analyze, no extra button press needed
- **Point out the "Neural Network" bar** in the Analysis Factors section — that's the visible proof of NPU inference
- **Point out the NPU status indicator** in the header (green dot + "NPU Active — NPU (DirectML)")
- **Point out processing times** shown on each result card (e.g., "⚡ 165 ms")
- If asked about accuracy: *"This is a demonstration of on-device AI capability — the same architecture scales to production-grade models fine-tuned on labeled datasets"*
- If asked about privacy: *"Zero network calls. All inference happens on the local NPU. Content never leaves the device."*
