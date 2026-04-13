/* ═══════════════════════════════════════════════════════════════════════
   NPU Content Authenticity Analyzer — Frontend Logic
   Surface Copilot+ PC DEMO
   ═══════════════════════════════════════════════════════════════════════ */

// ---------------------------------------------------------------------------
//  State
// ---------------------------------------------------------------------------

let selectedImageFile = null;
let selectedVideoFile = null;

// ---------------------------------------------------------------------------
//  Sample Text Data
// ---------------------------------------------------------------------------

const TEXT_SAMPLES = {
    real_news: `The city council voted 7-2 late Tuesday to approve a controversial rezoning plan that would allow mixed-use development along the waterfront. Councilwoman Maria Chen, who championed the proposal, argued it would bring much-needed affordable housing while preserving public access to the shoreline. "We've spent three years going back and forth on this — it's time to act," she said after the vote. Opponents, including longtime resident James Whitfield, worry about increased traffic and the loss of the neighborhood's character. "Nobody asked us," Whitfield told reporters outside City Hall. A public comment period will run through April 12th before construction permits can be issued.`,

    real_essay: `I never learned to ride a bike until I was eleven. Most kids figure it out at five or six, wobbling down the driveway with a parent jogging behind them, but my family didn't have a driveway — we had a fourth-floor walkup in Queens with a stairwell that smelled like Pine-Sol and cigarettes. The first bike I ever sat on was a rusty Huffy I found leaning against a dumpster behind the bodega on 37th Avenue. The chain was half-off, the seat was cracked, and the front tire was soft, but I dragged it up all four flights anyway. My mother saw it and said, "Dios mío, you're not bringing that thing inside." So I didn't. I left it on the landing and practiced in the church parking lot on Saturday mornings, falling more times than I can count.`,

    real_email: `Hey Sarah — just wanted to follow up on our conversation from last week. I talked to Dave in procurement and he said the Q3 budget is basically locked at this point, but he might be able to shuffle some money around from the training line item if we can justify it as professional development. Not ideal, I know. Can you send me that vendor comparison spreadsheet you mentioned? I want to have something concrete before I go back to him. Also, random question — do you know if the parking garage closes early on Fridays? I got stuck last week and had to call security. Let me know when you're free to grab coffee. —Tom`,

    ai_essay: `The concept of artificial intelligence has undergone a remarkable transformation in recent decades, evolving from a theoretical curiosity into a practical tool that permeates virtually every aspect of modern life. From healthcare diagnostics to autonomous vehicles, AI systems are increasingly demonstrating capabilities that were once thought to be exclusively within the domain of human cognition. This paradigm shift raises profound questions about the nature of intelligence itself, the ethical implications of delegating decision-making to algorithmic systems, and the socioeconomic consequences of widespread automation. As we stand at the precipice of this technological revolution, it becomes imperative to examine both the tremendous potential benefits and the significant challenges that artificial intelligence presents to society as a whole.`,

    ai_product: `Introducing the CloudRest Pro Ergonomic Office Chair — engineered for ultimate comfort and designed to transform your workspace experience. Featuring premium breathable mesh upholstery, an advanced lumbar support system with customizable tension adjustment, and a state-of-the-art synchronized tilt mechanism, this chair delivers exceptional support throughout your entire workday. The precision-crafted aluminum base provides outstanding stability, while the smooth-rolling polyurethane casters ensure effortless mobility across any surface. With its sleek, contemporary aesthetic and fully adjustable armrests, headrest, and seat depth, the CloudRest Pro seamlessly adapts to your unique body dimensions. Experience the perfect fusion of form and function. Elevate your productivity. Redefine your comfort.`,

    ai_story: `The forest was silent in a way that felt deliberate, as though the trees themselves were holding their breath. Elena paused at the edge of the clearing, her hand resting instinctively on the worn leather strap of her satchel. The moonlight filtered through the canopy above, casting intricate patterns of silver and shadow across the moss-covered ground. She had been walking for hours, guided only by the faint luminescence of the ancient map that pulsed gently against her chest. Somewhere in the distance, an owl called — a single, haunting note that seemed to reverberate through the very fabric of the night. Elena took a deep breath, steadied her resolve, and stepped forward into the unknown. The adventure, she knew, was only beginning.`
};

// ---------------------------------------------------------------------------
//  Init
// ---------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    initDropZones();
    initTextCounter();
    checkNpuStatus();
});

// ---------------------------------------------------------------------------
//  NPU Status
// ---------------------------------------------------------------------------

async function checkNpuStatus() {
    try {
        const res = await fetch("/api/status");
        const data = await res.json();
        const dot = document.getElementById("statusDot");
        const txt = document.getElementById("statusText");

        if (data.npu_available) {
            dot.className = "status-dot active";
            txt.textContent = `NPU Active — ${data.device_name}`;
        } else {
            dot.className = "status-dot fallback";
            txt.textContent = `CPU Fallback — ${data.execution_provider}`;
        }
    } catch {
        document.getElementById("statusText").textContent = "Status unavailable";
    }
}

// ---------------------------------------------------------------------------
//  Tabs
// ---------------------------------------------------------------------------

function initTabs() {
    document.querySelectorAll(".tab").forEach((tab) => {
        tab.addEventListener("click", () => {
            document.querySelectorAll(".tab").forEach((t) => {
                t.classList.remove("active");
                t.setAttribute("aria-selected", "false");
            });
            document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));

            tab.classList.add("active");
            tab.setAttribute("aria-selected", "true");
            const panel = document.getElementById("panel-" + tab.dataset.tab);
            if (panel) panel.classList.add("active");
        });
    });
}

// ---------------------------------------------------------------------------
//  Text Counter
// ---------------------------------------------------------------------------

function initTextCounter() {
    const el = document.getElementById("textInput");
    const counter = document.getElementById("charCount");
    if (el && counter) {
        el.addEventListener("input", () => {
            counter.textContent = el.value.length.toLocaleString() + " characters";
        });
    }
}

// ---------------------------------------------------------------------------
//  Drop Zones
// ---------------------------------------------------------------------------

function initDropZones() {
    setupDropZone("imageDropZone", "imageFileInput", handleImageFile);
    setupDropZone("videoDropZone", "videoFileInput", handleVideoFile);
}

function setupDropZone(zoneId, inputId, handler) {
    const zone = document.getElementById(zoneId);
    const input = document.getElementById(inputId);
    if (!zone || !input) return;

    zone.addEventListener("click", () => input.click());

    zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
    zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
        if (e.dataTransfer.files.length) handler(e.dataTransfer.files[0]);
    });

    input.addEventListener("change", () => {
        if (input.files.length) handler(input.files[0]);
    });
}

// ---------------------------------------------------------------------------
//  Image handling
// ---------------------------------------------------------------------------

function handleImageFile(file) {
    if (!file.type.startsWith("image/")) return;
    selectedImageFile = file;

    const preview = document.getElementById("imagePreview");
    const img = document.getElementById("imagePreviewImg");
    const name = document.getElementById("imageFileName");
    const zone = document.getElementById("imageDropZone");
    const btn = document.getElementById("btnAnalyzeImage");

    img.src = URL.createObjectURL(file);
    name.textContent = file.name + " (" + formatBytes(file.size) + ")";
    preview.classList.remove("hidden");
    zone.classList.add("hidden");
    btn.disabled = false;
}

function clearImage() {
    selectedImageFile = null;
    document.getElementById("imagePreview").classList.add("hidden");
    document.getElementById("imageDropZone").classList.remove("hidden");
    document.getElementById("btnAnalyzeImage").disabled = true;
    document.getElementById("resultImage").classList.add("hidden");
    document.getElementById("imageFileInput").value = "";
}

// ---------------------------------------------------------------------------
//  Video handling
// ---------------------------------------------------------------------------

function handleVideoFile(file) {
    if (!file.type.startsWith("video/")) return;
    selectedVideoFile = file;

    const preview = document.getElementById("videoPreview");
    const vid = document.getElementById("videoPreviewVid");
    const name = document.getElementById("videoFileName");
    const zone = document.getElementById("videoDropZone");
    const btn = document.getElementById("btnAnalyzeVideo");

    vid.src = URL.createObjectURL(file);
    name.textContent = file.name + " (" + formatBytes(file.size) + ")";
    preview.classList.remove("hidden");
    zone.classList.add("hidden");
    btn.disabled = false;
}

function clearVideo() {
    selectedVideoFile = null;
    document.getElementById("videoPreview").classList.add("hidden");
    document.getElementById("videoDropZone").classList.remove("hidden");
    document.getElementById("btnAnalyzeVideo").disabled = true;
    document.getElementById("resultVideo").classList.add("hidden");
    document.getElementById("videoFileInput").value = "";
}

// ---------------------------------------------------------------------------
//  Analysis Actions
// ---------------------------------------------------------------------------

async function analyzeText() {
    const text = document.getElementById("textInput").value.trim();
    if (!text) return;

    const btn = document.getElementById("btnAnalyzeText");
    const resultArea = document.getElementById("resultText");

    btn.classList.add("loading");
    btn.disabled = true;
    showLoading(resultArea, "Analyzing text on NPU…");

    try {
        const form = new FormData();
        form.append("text", text);
        const res = await fetch("/api/analyze/text", { method: "POST", body: form });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Analysis failed");
        renderResult(resultArea, data);
    } catch (err) {
        showError(resultArea, err.message);
    } finally {
        btn.classList.remove("loading");
        btn.disabled = false;
    }
}

async function analyzeImage() {
    if (!selectedImageFile) return;

    const btn = document.getElementById("btnAnalyzeImage");
    const resultArea = document.getElementById("resultImage");

    btn.classList.add("loading");
    btn.disabled = true;
    showLoading(resultArea, "Analyzing image on NPU…");

    try {
        const form = new FormData();
        form.append("file", selectedImageFile);
        const res = await fetch("/api/analyze/image", { method: "POST", body: form });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Analysis failed");
        renderResult(resultArea, data);
    } catch (err) {
        showError(resultArea, err.message);
    } finally {
        btn.classList.remove("loading");
        btn.disabled = false;
    }
}

async function analyzeVideo() {
    if (!selectedVideoFile) return;

    const btn = document.getElementById("btnAnalyzeVideo");
    const resultArea = document.getElementById("resultVideo");

    btn.classList.add("loading");
    btn.disabled = true;
    showLoading(resultArea, "Analyzing video frames on NPU — this may take a moment…");

    try {
        const form = new FormData();
        form.append("file", selectedVideoFile);
        const res = await fetch("/api/analyze/video", { method: "POST", body: form });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Analysis failed");
        renderResult(resultArea, data);
    } catch (err) {
        showError(resultArea, err.message);
    } finally {
        btn.classList.remove("loading");
        btn.disabled = false;
    }
}

// ---------------------------------------------------------------------------
//  Rendering
// ---------------------------------------------------------------------------

function showLoading(container, message) {
    container.classList.remove("hidden");
    container.innerHTML = `
        <div class="result-card">
            <div class="loading-overlay">
                <div class="spinner"></div>
                <div class="loading-text">${escapeHtml(message)}</div>
            </div>
        </div>`;
}

function showError(container, message) {
    container.classList.remove("hidden");
    container.innerHTML = `
        <div class="result-card" style="border-color: var(--red);">
            <div style="padding:24px;text-align:center;color:var(--red);">
                <strong>Error:</strong> ${escapeHtml(message)}
            </div>
        </div>`;
}

function renderResult(container, data) {
    const color = data.color || "#888";
    const pct = Math.round(data.score * 100);
    const icon = data.label === "real" ? "✔" : data.label === "questionable" ? "?" : "✘";

    let videoMeta = "";
    if (data.video_info) {
        const vi = data.video_info;
        videoMeta = `
            <div class="video-meta">
                <span class="video-meta-item"><strong>${vi.resolution}</strong> resolution</span>
                <span class="video-meta-item"><strong>${vi.duration_seconds}s</strong> duration</span>
                <span class="video-meta-item"><strong>${vi.fps}</strong> fps</span>
                <span class="video-meta-item"><strong>${vi.frames_analyzed}/${vi.total_frames}</strong> frames analyzed</span>
            </div>`;
    }

    let factorsHtml = "";
    if (data.factors) {
        const rows = Object.entries(data.factors)
            .filter(([, v]) => typeof v === "object" && v.score !== undefined)
            .map(([key, val]) => {
                const factorColor = scoreToColor(val.score);
                const factorPct = Math.round(val.score * 100);
                return `
                    <div class="factor-row">
                        <span class="factor-name">${formatFactorName(key)}</span>
                        <div class="factor-bar-track">
                            <div class="factor-bar-fill" style="width:${factorPct}%;background:${factorColor}"></div>
                        </div>
                        <span class="factor-value" style="color:${factorColor}">${factorPct}%</span>
                        <span class="factor-detail" title="${escapeHtml(val.detail || "")}">${escapeHtml(val.detail || "")}</span>
                    </div>`;
            })
            .join("");

        if (rows) {
            factorsHtml = `
                <div class="factors-section">
                    <div class="factors-title">Analysis Factors</div>
                    ${rows}
                </div>`;
        }
    }

    container.classList.remove("hidden");
    container.innerHTML = `
        <div class="result-card">
            <div class="result-header">
                <div class="verdict-block">
                    <div class="verdict-circle" style="background:${color}">${icon}</div>
                    <div class="verdict-text">
                        <span class="verdict-label" style="color:${color}">${escapeHtml(data.verdict)}</span>
                        <span class="verdict-sub">Score: ${pct}% AI-generated probability</span>
                    </div>
                </div>
                <div class="result-meta">
                    <span>⚡ ${data.processing_time_ms} ms</span>
                    <span>${data.provider || ""}</span>
                    ${data.dimensions ? `<span>${data.dimensions}</span>` : ""}
                </div>
            </div>

            <div class="score-bar-container">
                <div class="score-bar-labels">
                    <span>Real</span>
                    <span>Questionable</span>
                    <span>AI-Generated</span>
                </div>
                <div class="score-bar-track">
                    <div class="score-bar-thumb" style="left:${pct}%;background:${color}"></div>
                </div>
            </div>

            ${videoMeta}
            ${factorsHtml}
        </div>`;
}

// ---------------------------------------------------------------------------
//  Utilities
// ---------------------------------------------------------------------------

function scoreToColor(score) {
    if (score <= 0.35) return "#0078D4";
    if (score <= 0.45) return "#FFB900";
    return "#E81123";
}

function formatFactorName(key) {
    return key
        .replace(/_/g, " ")
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatBytes(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// ---------------------------------------------------------------------------
//  Sample Loading — Text
// ---------------------------------------------------------------------------

function loadTextSample(key) {
    const text = TEXT_SAMPLES[key];
    if (!text) return;

    const textarea = document.getElementById("textInput");
    const counter = document.getElementById("charCount");
    textarea.value = text;
    counter.textContent = text.length.toLocaleString() + " characters";

    // Highlight active chip
    document.querySelectorAll("#panel-text .sample-chip").forEach((c) => c.classList.remove("active"));
    const btn = event.currentTarget;
    if (btn) btn.classList.add("active");

    // Auto-analyze
    analyzeText();
}

// ---------------------------------------------------------------------------
//  Sample Loading — Image
// ---------------------------------------------------------------------------

async function loadImageSample(filename, label) {
    // Highlight active chip
    document.querySelectorAll("#panel-image .sample-chip").forEach((c) => c.classList.remove("active"));
    if (event.currentTarget) event.currentTarget.classList.add("active");

    const url = "/static/samples/" + encodeURIComponent(filename);

    // Show preview
    const preview = document.getElementById("imagePreview");
    const img = document.getElementById("imagePreviewImg");
    const name = document.getElementById("imageFileName");
    const zone = document.getElementById("imageDropZone");
    const btn = document.getElementById("btnAnalyzeImage");

    img.src = url;
    name.textContent = label;
    preview.classList.remove("hidden");
    zone.classList.add("hidden");
    btn.disabled = false;

    // Fetch the file as a blob so we can send it to the analysis endpoint
    const res = await fetch(url);
    const blob = await res.blob();
    selectedImageFile = new File([blob], filename, { type: blob.type });

    // Auto-analyze
    analyzeImage();
}

// ---------------------------------------------------------------------------
//  Sample Loading — Video
// ---------------------------------------------------------------------------

async function loadVideoSample(filename, label) {
    // Highlight active chip
    document.querySelectorAll("#panel-video .sample-chip").forEach((c) => c.classList.remove("active"));
    if (event.currentTarget) event.currentTarget.classList.add("active");

    const url = "/static/samples/" + encodeURIComponent(filename);

    // Show preview
    const preview = document.getElementById("videoPreview");
    const vid = document.getElementById("videoPreviewVid");
    const name = document.getElementById("videoFileName");
    const zone = document.getElementById("videoDropZone");
    const btn = document.getElementById("btnAnalyzeVideo");

    vid.src = url;
    name.textContent = label;
    preview.classList.remove("hidden");
    zone.classList.add("hidden");
    btn.disabled = false;

    // Fetch the file as a blob
    const res = await fetch(url);
    const blob = await res.blob();
    selectedVideoFile = new File([blob], filename, { type: "video/mp4" });

    // Auto-analyze
    analyzeVideo();
}
