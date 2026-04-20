/**
 * Smart Interview Coach AI — Frontend Application v2.0
 * Production-ready with error handling, XSS prevention, and accessibility.
 */

const API_BASE = window.location.origin + "/api";

// ── State ────────────────────────────────────────────────────────
let sessionId = null;
let currentStep = 0;
let totalSteps = 5;

// ── Agent Config ─────────────────────────────────────────────────
const AGENT_CONFIG = {
    host:      { emoji: "🎤", name: "Interview Host",  role: "Managing your interview" },
    hr:        { emoji: "🤝", name: "HR Manager",      role: "Behavioral assessment" },
    technical: { emoji: "⚙️", name: "Technical Lead",   role: "Technical deep-dive" },
    coding:    { emoji: "💻", name: "Coding Expert",    role: "Problem solving" },
};

// ── DOM Elements ─────────────────────────────────────────────────
const $ = (id) => document.getElementById(id);

const els = {
    home:       $("home-section"),
    interview:  $("interview-section"),
    result:     $("result-section"),
    startBtn:   $("start-btn"),
    submitBtn:  $("submit-answer-btn"),
    retryBtn:   $("retry-btn"),
    copyBtn:    $("copy-report-btn"),
    role:       $("role-select"),
    experience: $("experience-select"),
    answer:     $("answer-input"),
    question:   $("question-text"),
    progress:   $("progress-bar"),
    score:      $("overall-score"),
    report:     $("report-content"),
    loader:     $("loading-spinner"),
    stepLabel:  $("step-label"),
    agentBadge: $("agent-badge"),
    agentAvatar:$("agent-avatar"),
    agentName:  $("agent-name"),
    charCount:  $("char-count"),
    navStatus:  $("nav-status"),
    scoreCircle:$("score-circle"),
};

// ── Event Listeners ──────────────────────────────────────────────
els.startBtn.addEventListener("click", startInterview);
els.submitBtn.addEventListener("click", submitAnswer);
els.retryBtn.addEventListener("click", () => location.reload());
els.copyBtn?.addEventListener("click", copyReport);
els.answer.addEventListener("input", updateCharCount);

// ── Utility Functions ────────────────────────────────────────────

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function setStatus(text, type = "ready") {
    const colors = { ready: "#10b981", loading: "#f59e0b", error: "#ef4444" };
    if (els.navStatus) {
        els.navStatus.innerHTML = `<span class="status-dot" style="background:${colors[type]};box-shadow:0 0 8px ${colors[type]}"></span><span>${escapeHtml(text)}</span>`;
    }
}

function showSection(section) {
    [els.home, els.interview, els.result].forEach(s => s.style.display = "none");
    section.style.display = "block";
    section.scrollIntoView({ behavior: "smooth", block: "start" });
}

function updateAgent(agentType) {
    const config = AGENT_CONFIG[agentType] || AGENT_CONFIG.host;
    if (els.agentAvatar) els.agentAvatar.textContent = config.emoji;
    if (els.agentName)   els.agentName.textContent = config.name;
    if (els.agentBadge)  els.agentBadge.textContent = `${config.emoji} ${config.name}`;
}

function updateProgress() {
    const pct = (currentStep / totalSteps) * 100;
    els.progress.style.width = `${pct}%`;
    if (els.stepLabel) els.stepLabel.textContent = `Step ${currentStep} of ${totalSteps}`;
}

function updateCharCount() {
    if (els.charCount) els.charCount.textContent = els.answer.value.length;
}

function setLoading(isLoading) {
    els.submitBtn.style.display = isLoading ? "none" : "flex";
    els.loader.style.display = isLoading ? "block" : "none";
    els.answer.disabled = isLoading;
}

function animateScore(score) {
    if (!els.scoreCircle) return;
    const circumference = 2 * Math.PI * 54; // r=54
    const offset = circumference - (score / 100) * circumference;
    els.scoreCircle.style.strokeDasharray = circumference;
    els.scoreCircle.style.strokeDashoffset = circumference;
    els.scoreCircle.style.stroke = score >= 70 ? "#10b981" : score >= 50 ? "#f59e0b" : "#ef4444";
    setTimeout(() => { els.scoreCircle.style.strokeDashoffset = offset; }, 100);
}

// ── API Functions ────────────────────────────────────────────────

async function startInterview() {
    const role = els.role.value;
    const exp = els.experience.value;

    els.startBtn.disabled = true;
    els.startBtn.textContent = "Initializing AI Agents...";
    setStatus("Starting interview...", "loading");

    try {
        const res = await fetch(`${API_BASE}/start-interview`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ role, experience: exp }),
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `Server error: ${res.status}`);
        }

        const data = await res.json();
        sessionId = data.session_id;
        currentStep = data.step;
        totalSteps = data.total_steps || 5;

        els.question.textContent = data.question;
        updateAgent(data.agent_type || "host");
        showSection(els.interview);
        updateProgress();
        setStatus("Interview in progress", "loading");
    } catch (error) {
        console.error("Start interview error:", error);
        alert(`Failed to start: ${error.message}\n\nMake sure the backend is running.`);
        els.startBtn.disabled = false;
        els.startBtn.textContent = "Start Your Interview →";
        setStatus("Error", "error");
    }
}

async function submitAnswer() {
    const answer = els.answer.value.trim();
    if (!answer) {
        els.answer.focus();
        els.answer.style.borderColor = "#ef4444";
        setTimeout(() => { els.answer.style.borderColor = ""; }, 2000);
        return;
    }

    setLoading(true);
    setStatus("AI analyzing...", "loading");

    try {
        const res = await fetch(`${API_BASE}/submit-answer`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, answer }),
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || `Server error: ${res.status}`);
        }

        const data = await res.json();

        if (data.status === "completed") {
            showResults();
        } else {
            currentStep = data.step;
            els.question.textContent = data.next_question;
            els.answer.value = "";
            updateCharCount();
            updateAgent(data.agent_type || "technical");
            updateProgress();
            setLoading(false);
        }
    } catch (error) {
        console.error("Submit error:", error);
        alert(`Error: ${error.message}`);
        setLoading(false);
        setStatus("Error — retry", "error");
    }
}

async function showResults() {
    showSection(els.result);
    setStatus("Generating report...", "loading");

    try {
        const res = await fetch(`${API_BASE}/report/${sessionId}`);
        if (!res.ok) throw new Error(`Server error: ${res.status}`);

        const data = await res.json();
        const report = data.report || "Report generation completed.";

        // Score animation
        const score = data.overall_score;
        if (score && !isNaN(score)) {
            els.score.textContent = score;
            animateScore(parseInt(score));
        } else {
            const match = report.match(/(\d+)\s*\/\s*100/);
            if (match) {
                els.score.textContent = match[1];
                animateScore(parseInt(match[1]));
            } else {
                els.score.textContent = "✓";
            }
        }

        // Render report safely (escape HTML to prevent XSS)
        els.report.textContent = report;
        setStatus("Report ready", "ready");
    } catch (error) {
        console.error("Report error:", error);
        els.report.textContent = "Failed to generate report, but you completed the interview! Great job.";
        setStatus("Report error", "error");
    }
}

function copyReport() {
    const text = els.report.textContent || "";
    navigator.clipboard.writeText(text).then(() => {
        const btn = els.copyBtn;
        const orig = btn.textContent;
        btn.textContent = "✅ Copied!";
        setTimeout(() => { btn.textContent = orig; }, 2000);
    }).catch(() => alert("Copy failed — please select and copy manually."));
}
