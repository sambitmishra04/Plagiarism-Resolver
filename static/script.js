/* ===============================================================
   script.js — Plagiarism Detector Frontend Logic (Updated for Document Accuracy)
   =============================================================== */

const dropzone       = document.getElementById('dropzone');
const fileInput      = document.getElementById('file-input');
const fileBanner     = document.getElementById('file-banner');
const fileName       = document.getElementById('file-name');
const fileSize       = document.getElementById('file-size');
const removeFileBtn  = document.getElementById('remove-file');
const analyzeBtn     = document.getElementById('analyze-btn');
const loadingOverlay = document.getElementById('loading-overlay');
const resultsSection = document.getElementById('results-section');
const errorBanner    = document.getElementById('error-banner');
const docViewer      = document.getElementById('doc-viewer');

let selectedFile = null;
let currentSentencesMeta = {};

// ---- Drag & Drop ----
dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('dragover', e => { e.preventDefault(); dropzone.classList.add('dragover'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
dropzone.addEventListener('drop', e => {
  e.preventDefault();
  dropzone.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file) selectFile(file);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) selectFile(fileInput.files[0]);
});

function selectFile(file) {
  const ext = file.name.split('.').pop().toLowerCase();
  if (!['pdf', 'docx', 'doc'].includes(ext)) {
    showError('Please upload a PDF or Word (.docx / .doc) file.');
    return;
  }
  selectedFile = file;
  fileName.textContent = file.name;
  fileSize.textContent = formatBytes(file.size);
  fileBanner.classList.add('show');
  analyzeBtn.disabled = false;
  hideError();
}

removeFileBtn.addEventListener('click', (e) => {
  e.stopPropagation();
  selectedFile = null;
  fileInput.value = '';
  fileBanner.classList.remove('show');
  analyzeBtn.disabled = true;
  resultsSection.classList.remove('show');
  hideError();
});

// ---- Analyze ----
analyzeBtn.addEventListener('click', analyzeDocument);

async function analyzeDocument() {
  if (!selectedFile) return;

  hideError();
  loadingOverlay.classList.add('show');
  analyzeBtn.disabled = true;

  const formData = new FormData();
  formData.append('file', selectedFile);

  try {
    const res = await fetch('/analyze', { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok || data.error) {
      throw new Error(data.error || 'Analysis failed.');
    }

    renderResults(data);
  } catch (err) {
    showError(err.message || 'An unexpected error occurred.');
  } finally {
    loadingOverlay.classList.remove('show');
    analyzeBtn.disabled = false;
  }
}

// ---- Render Results ----
function renderResults(data) {
  document.getElementById('result-filename').textContent = selectedFile.name;
  document.getElementById('result-sentences').textContent =
    `${data.total_sentences} sentence${data.total_sentences !== 1 ? 's' : ''} analysed`;

  const score = data.overall_score;
  const scoreEl = document.getElementById('overall-score-number');
  scoreEl.textContent = score.toFixed(1) + '%';

  const ring = document.getElementById('score-ring-fill');
  const circumference = 2 * Math.PI * 48;
  ring.style.strokeDasharray = circumference;
  ring.style.strokeDashoffset = circumference;
  ring.style.stroke = getScoreColor(score);
  setTimeout(() => {
    ring.style.strokeDashoffset = circumference * (1 - score / 100);
  }, 100);

  scoreEl.style.color = getScoreColor(score);
  const labelEl = document.getElementById('overall-label');
  labelEl.textContent = getScoreLabel(score);
  labelEl.style.color = getScoreColor(score);

  currentSentencesMeta = data.sentences_meta;
  renderDocumentPages(data.pages);

  resultsSection.classList.add('show');
  resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function renderDocumentPages(pages) {
  docViewer.innerHTML = '';
  docViewer.className = 'page-container';

  pages.forEach(page => {
    const wrapper = document.createElement('div');
    wrapper.className = 'page-wrapper';

    const box = document.createElement('div');
    box.className = 'page-box';
    // The backend safely escaped text and injected <span> tags
    box.innerHTML = page.html;

    const pageCount = document.createElement('div');
    pageCount.className = 'page-number';
    pageCount.textContent = `Page ${page.page_num}`;

    wrapper.appendChild(box);
    wrapper.appendChild(pageCount);
    docViewer.appendChild(wrapper);
  });

  // Attach interaction to highlighted spans
  const wraps = docViewer.querySelectorAll('.s-wrap');
  wraps.forEach(wrap => {
    const meta = currentSentencesMeta[wrap.id];
    if (!meta) return;

    // Create Tooltip DOM inside span
    const tooltip = document.createElement('div');
    tooltip.className = 's-tooltip';
    tooltip.innerHTML = `
      <div class="tooltip-score">
        <span class="tooltip-dot" style="background:${meta.color}"></span>
        <span class="tooltip-label" style="color:${meta.color}">${meta.label}</span>
        <span class="tooltip-pct">${meta.score}% match</span>
      </div>
    `;
    
    // Suggestion box (hidden initially, lives inside tooltip)
    const actionBox = document.createElement('div');
    actionBox.className = 's-action-box';
    actionBox.innerHTML = `
      <div class="suggest-result" style="display: none;" id="res-${wrap.id}">
        <div class="suggest-result-label" id="label-${wrap.id}">💡 Generating Rewrite...</div>
        <div class="suggest-text" id="text-${wrap.id}"></div>
      </div>
    `;
    tooltip.appendChild(actionBox);
    wrap.appendChild(tooltip);

    // Auto-fetch suggestion when hovered for the first time
    let hoverTimer = null;
    wrap.addEventListener('mouseenter', () => {
      if (!wrap.dataset.fetched) {
        // Debounce: only fetch if hovered for 300ms to avoid spamming the API
        hoverTimer = setTimeout(() => {
          wrap.dataset.fetched = "true";
          fetchSuggestionInline(wrap.id, meta.text);
        }, 300);
      }
    });
    wrap.addEventListener('mouseleave', () => {
      clearTimeout(hoverTimer);
    });
  });
}

async function fetchSuggestionInline(sId, sentenceText) {
  const resultBox = document.getElementById(`res-${sId}`);
  const labelEl = document.getElementById(`label-${sId}`);
  const textEl = document.getElementById(`text-${sId}`);

  if (!sentenceText) return;
  
  // Show loading state
  resultBox.style.display = 'block';
  resultBox.style.opacity = '0.6';
  labelEl.textContent = '💡 Generating Rewrite...';
  textEl.textContent = '';

  try {
    const res = await fetch('/suggest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sentence: sentenceText }),
    });
    const data = await res.json();
    textEl.textContent = data.suggestion || 'No suggestion available.';
    labelEl.textContent = '💡 Suggested Rewrite';
    resultBox.style.opacity = '1';
  } catch {
    textEl.textContent = 'Failed to fetch suggestion.';
    labelEl.textContent = '⚠️ Error';
    resultBox.style.opacity = '1';
    
    // Allow retrying on next hover if failed
    const wrap = document.getElementById(sId);
    if(wrap) wrap.dataset.fetched = "";
  }
}

// ---- Helpers ----
// Aligned with the new backend thresholds
function getScoreColor(score) {
  if (score >= 20) return '#ff4444';
  if (score >= 15) return '#ff8800';
  if (score >= 10) return '#f5c518';
  return '#00c853';
}

function getScoreLabel(score) {
  if (score >= 20) return 'Critical Plagiarized';
  if (score >= 15) return 'High Chance';
  if (score >= 10) return 'Maybe Plagiarized';
  return 'Mostly Original';
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1048576).toFixed(2) + ' MB';
}

function showError(msg) {
  errorBanner.textContent = '⚠️ ' + msg;
  errorBanner.classList.add('show');
}

function hideError() {
  errorBanner.classList.remove('show');
}

// ---- Theme Toggle ----
const themeBtn = document.getElementById('theme-toggle');
const rootEl = document.documentElement;

function applyTheme(mode) {
  if (mode === 'light') {
    rootEl.classList.add('light-mode');
    themeBtn.textContent = '☀️';
  } else {
    rootEl.classList.remove('light-mode');
    themeBtn.textContent = '🌙';
  }
}

themeBtn.addEventListener('click', () => {
  const isLight = rootEl.classList.contains('light-mode');
  const newMode = isLight ? 'dark' : 'light';
  applyTheme(newMode);
  localStorage.setItem('theme', newMode);
});

// Restore saved preference on load
const savedTheme = localStorage.getItem('theme');
if (savedTheme) applyTheme(savedTheme);
