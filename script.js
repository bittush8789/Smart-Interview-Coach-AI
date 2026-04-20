const API_BASE = "http://localhost:8000/api";

let sessionId = null;
let currentStep = 0;
const totalSteps = 5;

// DOM Elements
const homeSection = document.getElementById('home-section');
const interviewSection = document.getElementById('interview-section');
const resultSection = document.getElementById('result-section');

const startBtn = document.getElementById('start-btn');
const submitBtn = document.getElementById('submit-answer-btn');
const retryBtn = document.getElementById('retry-btn');

const roleSelect = document.getElementById('role');
const expSelect = document.getElementById('experience');
const answerInput = document.getElementById('answer-input');
const questionText = document.getElementById('question-text');
const progressBar = document.getElementById('progress-bar');
const scoreCircle = document.getElementById('overall-score');
const reportContent = document.getElementById('report-content');
const loader = document.getElementById('loading-spinner');

// Event Listeners
startBtn.addEventListener('click', startInterview);
submitBtn.addEventListener('click', submitAnswer);
retryBtn.addEventListener('click', () => location.reload());

async function startInterview() {
    const role = roleSelect.value;
    const exp = expSelect.value;

    startBtn.disabled = true;
    startBtn.innerText = "Initializing AI Agents...";

    try {
        const response = await fetch(`${API_BASE}/start-interview?role=${encodeURIComponent(role)}&experience=${encodeURIComponent(exp)}`, {
            method: 'POST'
        });
        const data = await response.json();

        sessionId = data.session_id;
        currentStep = data.step;
        questionText.innerText = data.question;

        homeSection.style.display = 'none';
        interviewSection.style.display = 'block';
        updateProgress();
    } catch (error) {
        console.error("Error starting interview:", error);
        alert("Failed to start interview. Please check if the backend is running.");
        startBtn.disabled = false;
        startBtn.innerText = "Start Your Interview";
    }
}

async function submitAnswer() {
    const answer = answerInput.value.trim();
    if (!answer) {
        alert("Please provide an answer before submitting.");
        return;
    }

    submitBtn.style.display = 'none';
    loader.style.display = 'block';
    answerInput.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/submit-answer?session_id=${sessionId}&answer=${encodeURIComponent(answer)}`, {
            method: 'POST'
        });
        const data = await response.json();

        if (data.status === 'completed') {
            showResults();
        } else {
            currentStep = data.step;
            questionText.innerText = data.next_question;
            answerInput.value = "";
            updateProgress();
            
            submitBtn.style.display = 'block';
            loader.style.display = 'none';
            answerInput.disabled = false;
        }
    } catch (error) {
        console.error("Error submitting answer:", error);
        alert("An error occurred. Please try again.");
        submitBtn.style.display = 'block';
        loader.style.display = 'none';
        answerInput.disabled = false;
    }
}

async function showResults() {
    interviewSection.style.display = 'none';
    resultSection.style.display = 'block';

    try {
        const response = await fetch(`${API_BASE}/report/${sessionId}`);
        const data = await response.json();

        // Simple parsing for display - in a real app, use a markdown renderer
        const report = data.report;
        
        // Try to extract score if present in string like "Score: 85/100"
        const scoreMatch = report.match(/(\d+)\/100/);
        if (scoreMatch) {
            scoreCircle.innerText = scoreMatch[1];
        } else {
            scoreCircle.innerText = "Done";
        }

        reportContent.innerHTML = report.replace(/\n/g, '<br>');
    } catch (error) {
        console.error("Error fetching report:", error);
        reportContent.innerText = "Failed to generate report. But you completed the interview! Great job.";
    }
}

function updateProgress() {
    const percentage = (currentStep / totalSteps) * 100;
    progressBar.style.width = `${percentage}%`;
}
