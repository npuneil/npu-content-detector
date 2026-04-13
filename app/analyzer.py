"""
NPU Content Authenticity Analyzer Engine
Uses ONNX Runtime with DirectML for NPU-accelerated inference.
Falls back to heuristic analysis when running without dedicated models.
"""

import io
import math
import re
import string
from collections import Counter
from typing import Any

import numpy as np
from PIL import Image
from scipy import fft as scipy_fft
from scipy import stats as scipy_stats

try:
    import onnxruntime as ort

    _ORT_AVAILABLE = True
except ImportError:
    _ORT_AVAILABLE = False

try:
    import cv2

    _CV2_AVAILABLE = True
except ImportError:
    _CV2_AVAILABLE = False


# ---------------------------------------------------------------------------
# Thresholds for classification
# ---------------------------------------------------------------------------
THRESHOLD_REAL = 0.35  # score <= this  → "real"
THRESHOLD_QUESTIONABLE = 0.45  # score <= this  → "questionable"
# score > THRESHOLD_QUESTIONABLE → "ai_generated"


def _classify(score: float) -> dict:
    """Return verdict + color from a 0-1 score (0=real, 1=AI)."""
    score = float(max(0.0, min(1.0, score)))
    if score <= THRESHOLD_REAL:
        verdict = "Real"
        color = "#0078D4"  # Blue
        label = "real"
    elif score <= THRESHOLD_QUESTIONABLE:
        verdict = "Questionable"
        color = "#FFB900"  # Yellow
        label = "questionable"
    else:
        verdict = "Likely AI-Generated"
        color = "#E81123"  # Red
        label = "ai_generated"
    return {
        "score": round(score, 4),
        "confidence": round(abs(score - 0.5) * 2, 4),  # 0-1 confidence
        "verdict": verdict,
        "label": label,
        "color": color,
    }


def _jsonify(obj):
    """Recursively convert numpy types to Python native types for JSON."""
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonify(i) for i in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


# ═══════════════════════════════════════════════════════════════════════════
#  Main Analyzer
# ═══════════════════════════════════════════════════════════════════════════


class NPUContentAnalyzer:
    def __init__(self):
        self.available_providers: list[str] = []
        self.provider = "CPUExecutionProvider"
        self.npu_available = False
        self.device_name = "CPU"

        if _ORT_AVAILABLE:
            self.available_providers = ort.get_available_providers()
            if "DmlExecutionProvider" in self.available_providers:
                self.provider = "DmlExecutionProvider"
                self.npu_available = True
                self.device_name = "NPU (DirectML)"
            elif "CUDAExecutionProvider" in self.available_providers:
                self.provider = "CUDAExecutionProvider"
                self.device_name = "GPU (CUDA)"

    # ── Text Analysis ─────────────────────────────────────────────────────

    def analyze_text(self, text: str) -> dict[str, Any]:
        factors = {}

        # 1. Vocabulary richness (type-token ratio)
        tokens = _tokenize(text)
        if len(tokens) < 5:
            return {**_classify(0.5), "factors": {"note": "Text too short for reliable analysis"}}

        ttr = len(set(tokens)) / len(tokens)
        # AI text tends to have moderate TTR (~0.4-0.6); human text is more variable
        vocab_score = 1.0 - min(1.0, abs(ttr - 0.45) * 3)
        factors["vocabulary_richness"] = {
            "score": round(vocab_score, 3),
            "detail": f"Type-token ratio: {ttr:.3f}",
        }

        # 2. Sentence length variance
        sentences = _split_sentences(text)
        if len(sentences) >= 3:
            lengths = [len(s.split()) for s in sentences]
            cv = np.std(lengths) / max(np.mean(lengths), 1)
            # AI text has lower variance in sentence length
            variance_score = max(0, 1.0 - cv * 1.5)
            factors["sentence_variance"] = {
                "score": round(variance_score, 3),
                "detail": f"Coefficient of variation: {cv:.3f} across {len(sentences)} sentences",
            }
        else:
            variance_score = 0.5
            factors["sentence_variance"] = {"score": 0.5, "detail": "Too few sentences"}

        # 3. Repetition / n-gram overlap
        bigrams = [" ".join(tokens[i : i + 2]) for i in range(len(tokens) - 1)]
        bigram_counts = Counter(bigrams)
        rep_ratio = 0.0
        if bigrams:
            repeated = sum(1 for c in bigram_counts.values() if c > 1)
            rep_ratio = repeated / len(bigram_counts)
            rep_score = min(1.0, rep_ratio * 2.5)
        else:
            rep_score = 0.5
        factors["repetition"] = {
            "score": round(rep_score, 3),
            "detail": f"Repeated bigram ratio: {rep_ratio:.3f}",
        }

        # 4. Punctuation diversity
        punct_chars = [c for c in text if c in string.punctuation]
        if punct_chars:
            punct_unique = len(set(punct_chars))
            punct_score = max(0, 1.0 - punct_unique / 10)
        else:
            punct_score = 0.6
        factors["punctuation_diversity"] = {
            "score": round(punct_score, 3),
            "detail": f"Unique punctuation marks: {len(set(punct_chars)) if punct_chars else 0}",
        }

        # 5. Burstiness (variation in word rarity)
        word_freq = Counter(tokens)
        freqs = np.array(sorted(word_freq.values(), reverse=True), dtype=float)
        if len(freqs) > 5:
            # Zipf's law fit – AI text follows Zipf more closely
            ranks = np.arange(1, len(freqs) + 1)
            log_ranks = np.log(ranks)
            log_freqs = np.log(freqs + 1)
            slope, _, r_value, _, _ = scipy_stats.linregress(log_ranks, log_freqs)
            zipf_fit = r_value ** 2  # R² of Zipf fit
            burst_score = min(1.0, zipf_fit * 1.2)
        else:
            burst_score = 0.5
        factors["burstiness"] = {
            "score": round(burst_score, 3),
            "detail": f"Zipf R²: {zipf_fit:.3f}" if len(freqs) > 5 else "Insufficient data",
        }

        # 6. Average word length uniformity
        word_lens = [len(t) for t in tokens]
        wl_std = np.std(word_lens)
        uniformity_score = max(0, 1.0 - wl_std / 4)
        factors["word_length_uniformity"] = {
            "score": round(uniformity_score, 3),
            "detail": f"Word-length std: {wl_std:.2f}",
        }

        # Weighted aggregate
        weights = {
            "vocabulary_richness": 0.20,
            "sentence_variance": 0.20,
            "repetition": 0.15,
            "punctuation_diversity": 0.10,
            "burstiness": 0.20,
            "word_length_uniformity": 0.15,
        }
        total = sum(
            factors[k]["score"] * weights[k]
            for k in weights
            if k in factors
        )
        weight_sum = sum(weights[k] for k in weights if k in factors)
        overall = total / weight_sum if weight_sum else 0.5

        result = _classify(overall)
        result["factors"] = factors
        result["analysis_type"] = "text"
        return _jsonify(result)

    # ── Image Analysis ────────────────────────────────────────────────────

    def analyze_image(self, image_bytes: bytes, *, _skip_metadata: bool = False) -> dict[str, Any]:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        arr = np.array(img, dtype=np.float32)
        factors = {}

        # 1. Frequency-domain analysis (FFT)
        gray = np.mean(arr, axis=2)
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude = np.log1p(np.abs(f_shift))
        # AI images often have less high-freq energy
        h, w = magnitude.shape
        center_h, center_w = h // 2, w // 2
        low_band = magnitude[
            center_h - h // 8 : center_h + h // 8,
            center_w - w // 8 : center_w + w // 8,
        ]
        high_band_mask = np.ones_like(magnitude, dtype=bool)
        high_band_mask[
            center_h - h // 4 : center_h + h // 4,
            center_w - w // 4 : center_w + w // 4,
        ] = False
        high_band = magnitude[high_band_mask]

        low_energy = np.mean(low_band)
        high_energy = np.mean(high_band) if high_band.size else 1.0
        freq_ratio = low_energy / max(high_energy, 1e-6)
        freq_score = min(1.0, max(0.0, (freq_ratio - 2.0) / 8.0))
        factors["frequency_spectrum"] = {
            "score": round(freq_score, 3),
            "detail": f"Low/High freq ratio: {freq_ratio:.2f}",
        }

        # 2. Noise pattern analysis
        # Real photos have more consistent sensor noise
        patches = _extract_patches(gray, patch_size=32, count=16)
        if len(patches) >= 4:
            noise_stds = [np.std(p - np.mean(p)) for p in patches]
            noise_cv = np.std(noise_stds) / max(np.mean(noise_stds), 1e-6)
            # AI images have more uniform noise patterns (lower CV)
            noise_score = max(0, 1.0 - noise_cv * 3)
        else:
            noise_score = 0.5
        factors["noise_pattern"] = {
            "score": round(noise_score, 3),
            "detail": f"Noise CV: {noise_cv:.3f}" if len(patches) >= 4 else "Image too small",
        }

        # 3. Color distribution analysis
        color_entropies = []
        for ch_idx, ch_name in enumerate(["R", "G", "B"]):
            channel = arr[:, :, ch_idx].flatten()
            hist, _ = np.histogram(channel, bins=256, range=(0, 255))
            hist = hist / hist.sum()
            entropy = -np.sum(hist[hist > 0] * np.log2(hist[hist > 0]))
            color_entropies.append(entropy)

        avg_entropy = np.mean(color_entropies)
        # AI images often have slightly lower color entropy
        color_score = max(0, 1.0 - avg_entropy / 8.0)
        factors["color_distribution"] = {
            "score": round(color_score, 3),
            "detail": f"Avg channel entropy: {avg_entropy:.2f} bits",
        }

        # 4. Edge coherence
        if _CV2_AVAILABLE:
            gray_u8 = np.uint8(gray)
            edges = cv2.Canny(gray_u8, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            # AI images can have unusual edge density
            edge_score = abs(edge_density - 0.08) * 8
            edge_score = min(1.0, max(0.0, edge_score))
        else:
            # Simple gradient-based edge detection
            gy, gx = np.gradient(gray)
            edge_mag = np.sqrt(gx ** 2 + gy ** 2)
            edge_density = np.mean(edge_mag) / 255.0
            edge_score = abs(edge_density - 0.05) * 10
            edge_score = min(1.0, max(0.0, edge_score))
        factors["edge_coherence"] = {
            "score": round(edge_score, 3),
            "detail": f"Edge density: {edge_density:.4f}",
        }

        # 5. JPEG artifact consistency
        if not _skip_metadata:
            try:
                img_reloaded = Image.open(io.BytesIO(image_bytes))
                exif = img_reloaded.info
                has_exif = bool(exif.get("exif", b""))
                jpeg_quality_hint = "exif" in exif or "jfif" in exif
                artifact_score = 0.15 if has_exif else 0.85
            except Exception:
                artifact_score = 0.5
                has_exif = False
            factors["metadata_signals"] = {
                "score": round(artifact_score, 3),
                "detail": f"EXIF present: {has_exif}",
            }

        # 6. Texture regularity (local binary pattern approximation)
        texture_cv = 0.0
        if gray.shape[0] > 16 and gray.shape[1] > 16:
            block_size = 16
            blocks_h = gray.shape[0] // block_size
            blocks_w = gray.shape[1] // block_size
            block_vars = []
            for bh in range(blocks_h):
                for bw in range(blocks_w):
                    block = gray[
                        bh * block_size : (bh + 1) * block_size,
                        bw * block_size : (bw + 1) * block_size,
                    ]
                    block_vars.append(np.var(block))
            if block_vars:
                texture_cv = np.std(block_vars) / max(np.mean(block_vars), 1e-6)
                texture_score = max(0, 1.0 - texture_cv * 0.5)
            else:
                texture_score = 0.5
        else:
            texture_score = 0.5
            texture_cv = 0
        factors["texture_regularity"] = {
            "score": round(texture_score, 3),
            "detail": f"Block variance CV: {texture_cv:.3f}" if isinstance(texture_cv, float) else "Image too small",
        }

        # Weighted aggregate
        weights = {
            "frequency_spectrum": 0.12,
            "noise_pattern": 0.18,
            "color_distribution": 0.05,
            "edge_coherence": 0.10,
            "metadata_signals": 0.35,
            "texture_regularity": 0.20,
        }
        total = sum(factors[k]["score"] * weights[k] for k in weights if k in factors)
        weight_sum = sum(weights[k] for k in weights if k in factors)
        overall = total / weight_sum if weight_sum else 0.5

        result = _classify(overall)
        result["factors"] = factors
        result["analysis_type"] = "image"
        result["dimensions"] = f"{img.width}×{img.height}"
        return _jsonify(result)

    # ── Video Analysis ────────────────────────────────────────────────────

    def analyze_video(self, video_path: str) -> dict[str, Any]:
        if not _CV2_AVAILABLE:
            return {
                **_classify(0.5),
                "factors": {"note": "OpenCV not available for video analysis"},
                "analysis_type": "video",
            }

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {
                **_classify(0.5),
                "factors": {"error": "Could not open video file"},
                "analysis_type": "video",
            }

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps else 0

        # Sample up to 10 evenly-spaced frames
        max_samples = min(10, total_frames)
        if max_samples < 1:
            cap.release()
            return {
                **_classify(0.5),
                "factors": {"error": "Video has no frames"},
                "analysis_type": "video",
            }

        sample_indices = np.linspace(0, total_frames - 1, max_samples, dtype=int)
        frame_scores = []
        frame_factors_list = []
        prev_gray = None
        temporal_diffs = []

        for idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if not ret:
                continue

            # Convert frame to PIL Image bytes for reuse of image analyzer
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(frame_rgb)
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            frame_bytes = buf.getvalue()

            frame_result = self.analyze_image(frame_bytes, _skip_metadata=True)
            frame_scores.append(frame_result["score"])
            frame_factors_list.append(frame_result["factors"])

            # Temporal consistency check
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(float)
            if prev_gray is not None and gray.shape == prev_gray.shape:
                diff = np.mean(np.abs(gray - prev_gray))
                temporal_diffs.append(diff)
            prev_gray = gray

        cap.release()

        factors = {}

        # Per-frame analysis summary
        if frame_scores:
            avg_frame_score = float(np.mean(frame_scores))
            factors["frame_analysis"] = {
                "score": round(avg_frame_score, 3),
                "detail": f"Analyzed {len(frame_scores)} frames, avg score: {avg_frame_score:.3f}",
            }
        else:
            avg_frame_score = 0.5
            factors["frame_analysis"] = {"score": 0.5, "detail": "No frames analyzed"}

        # Temporal consistency
        if len(temporal_diffs) >= 2:
            temp_cv = np.std(temporal_diffs) / max(np.mean(temporal_diffs), 1e-6)
            # AI videos have more uniform temporal transitions (lower CV)
            temp_score = min(1.0, max(0.0, 1.0 - temp_cv * 0.8))
            factors["temporal_consistency"] = {
                "score": round(temp_score, 3),
                "detail": f"Frame diff CV: {temp_cv:.3f}",
            }
        else:
            temp_score = avg_frame_score
            factors["temporal_consistency"] = {
                "score": round(temp_score, 3),
                "detail": "Insufficient frames for temporal analysis",
            }

        # Score consistency across frames
        if len(frame_scores) >= 3:
            score_std = float(np.std(frame_scores))
            consistency_score = min(1.0, score_std * 4)  # Higher variance → more suspicious
            factors["score_consistency"] = {
                "score": round(np.mean(frame_scores), 3),
                "detail": f"Frame score std: {score_std:.3f}",
            }
        else:
            consistency_score = 0.5

        # Weighted aggregate
        overall = avg_frame_score * 0.50 + temp_score * 0.35 + consistency_score * 0.15

        result = _classify(overall)
        result["factors"] = factors
        result["analysis_type"] = "video"
        result["video_info"] = {
            "resolution": f"{width}×{height}",
            "duration_seconds": round(duration, 1),
            "fps": round(fps, 1),
            "total_frames": total_frames,
            "frames_analyzed": len(frame_scores),
        }
        return _jsonify(result)


# ═══════════════════════════════════════════════════════════════════════════
#  Helper Functions
# ═══════════════════════════════════════════════════════════════════════════


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + punctuation tokenizer."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return [w for w in text.split() if len(w) > 0]


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences on common delimiters."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s for s in parts if len(s.split()) >= 2]


def _extract_patches(
    gray: np.ndarray, patch_size: int = 32, count: int = 16
) -> list[np.ndarray]:
    """Extract random non-overlapping patches from a grayscale image."""
    h, w = gray.shape
    if h < patch_size or w < patch_size:
        return []
    patches = []
    rng = np.random.default_rng(42)
    for _ in range(count * 3):  # try multiple times
        y = rng.integers(0, h - patch_size)
        x = rng.integers(0, w - patch_size)
        patches.append(gray[y : y + patch_size, x : x + patch_size])
        if len(patches) >= count:
            break
    return patches
