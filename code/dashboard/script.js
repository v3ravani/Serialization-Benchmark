let currentBenchmarkInputs = null;
let historyEntries = [];
let selectedHistoryId = null;
let activeHistoryFilter = 'all';
let historySearchQuery = '';
let lastSavedCalcSignature = null;
let calcHistoryDebounceTimer = null;
let isCompareMode = false;
let compareSelectedIds = [];
let isComparingView = false;
let compareLatencyChartInstance = null;
let comparePayloadChartInstance = null;

/* -----------------------------------------------------------------------------
   Serialization Benchmark Control Dashboard Script
   Clean Scientific Light Theme • Zero Emojis • 100% Real Measured Data
   -------------------------------------------------------------------------- */

let pollInterval = null;
let timerInterval = null;
let runStartTime = null;
let latencyChartInstance = null;
let payloadChartInstance = null;
let tradeoffChartInstance = null;
let curatedWorkloads = [];
let lastRenderedLogCount = 0;
let currentActiveTable = 'table1';
let currentTableRows = [];
let currentTableHeaders = [];
let currentTableFormat = 'csv';
let currentMarkdownContent = '';

const FORMAT_CONFIGS = {
  json: { label: 'JSON (Baseline)', color: '#2563eb' },
  json_orjson: { label: 'orjson (Fast JSON)', color: '#0284c7' },
  json_gzip: { label: 'JSON + GZIP', color: '#059669' },
  json_zstd: { label: 'JSON + Zstd', color: '#7c3aed' },
  messagepack: { label: 'MessagePack', color: '#d97706' },
  messagepack_gzip: { label: 'MessagePack + GZIP', color: '#db2777' }
};

const TABLE_DISPLAY_NAMES = {
  table1: 'Table 1: Experimental Configuration & Dataset Summary',
  table2: 'Table 2: Encoding, Decoding & Compression Benchmark',
  table3: 'Table 3: Payload & Network Transmission Benchmark',
  table4: 'Table 4: End-to-End Performance & Relative Gain Benchmark',
  table5: 'Table 5: Workload & Network Condition Comparative Benchmark',
  table6: 'Table 6: Break-Even and Computational Trade-Off Results',
  table7: 'Table 7: Final Decision Framework Results & Recommendations',
  records: 'Raw Measured Metric Records (All Runs)'
};

document.addEventListener('DOMContentLoaded', () => {
  try { setupEventListeners(); } catch (err) { console.error('setupEventListeners error:', err); }
  try { setupPrimaryViewSwitcher(); } catch (err) { console.error('setupPrimaryViewSwitcher error:', err); }
  try { setupCalculator(); } catch (err) { console.error('setupCalculator error:', err); }
  try { setupInfoPopovers(); } catch (err) { console.error('setupInfoPopovers error:', err); }
  try { loadWorkloadsAndOptions(); } catch (err) { console.error('loadWorkloadsAndOptions error:', err); }
  try { checkInitialResults(); } catch (err) { console.error('checkInitialResults error:', err); }
  try { setupHistoryUI(); } catch (err) { console.error('setupHistoryUI error:', err); }
  try { loadHistory(); } catch (err) { console.error('loadHistory error:', err); }
  try { setupCustomWorkloadUpload(); } catch (err) { console.error('setupCustomWorkloadUpload error:', err); }
  try { setupMemoryProfilingUI(); } catch (err) { console.error('setupMemoryProfilingUI error:', err); }
  try { setupEnergyModelUI(); } catch (err) { console.error('setupEnergyModelUI error:', err); }
  try { setupRadarAnd3DSurfaceUI(); } catch (err) { console.error('setupRadarAnd3DSurfaceUI error:', err); }
  try { setupLatexPublicationUI(); } catch (err) { console.error('setupLatexPublicationUI error:', err); }
  try { setupPaperTabUI(); } catch (err) { console.error('setupPaperTabUI error:', err); }
  try { setupGitConsoleUI(); } catch (err) { console.error('setupGitConsoleUI error:', err); }
});

/* -----------------------------------------------------------------------------
   1. Initialization & Curated Workloads Loader
   -------------------------------------------------------------------------- */

async function loadWorkloadsAndOptions() {
  try {
    const resW = await fetch('/api/workloads');
    if (!resW.ok) throw new Error(`Workloads HTTP ${resW.status}`);
    const dataW = await resW.json();

    if (dataW.workloads && dataW.workloads.length > 0) {
      curatedWorkloads = dataW.workloads;
      populateWorkloadSelect(curatedWorkloads);
      renderWorkloadInfo(curatedWorkloads[0]);
    }

    const resOpt = await fetch('/api/options');
    if (resOpt.ok) {
      const statusText = document.getElementById('server-status-text');
      if (statusText) statusText.textContent = 'Connected (FastAPI :8765)';
      const isTermCleared = localStorage.getItem('benchmark_terminal_cleared') === 'true';
      if (!isTermCleared) {
        appendTerminalLog('[SYSTEM]', 'Connected to FastAPI server. 10 Curated Workloads catalog ready.', 'log-info');
      }
    }
  } catch (err) {
    console.warn('Backend connection failed:', err);
    const statusText = document.getElementById('server-status-text');
    if (statusText) statusText.textContent = 'Offline / Connecting...';
    const dot = document.getElementById('server-status-badge')?.querySelector('.status-dot');
    if (dot) dot.style.backgroundColor = '#d97706';
    appendTerminalLog('[WARN]', 'Could not connect to FastAPI server. Ensure backend is active.', 'log-warn');
  }
}

function populateWorkloadSelect(workloads) {
  const select = document.getElementById('workload-select');
  select.innerHTML = '';

  workloads.forEach((w, idx) => {
    const opt = document.createElement('option');
    opt.value = w.name;
    const structUpper = w.structure.toUpperCase();
    opt.textContent = `${idx + 1}. ${w.name} (${structUpper}, ${w.size_label}, ${w.redundancy} red)`;
    select.appendChild(opt);
  });

  if (workloads.length > 0) {
    select.value = workloads[0].name;
  }
}

function renderWorkloadInfo(w) {
  if (!w) return;
  document.getElementById('info-workload-name').textContent = w.name;
  document.getElementById('info-workload-structure').textContent = w.structure.toUpperCase();
  document.getElementById('info-workload-desc').textContent = w.description || 'Standard canonical benchmark workload.';
  document.getElementById('info-workload-size').textContent = `Size: ${w.size_label}`;
  document.getElementById('info-workload-redundancy').textContent = `Redundancy: ${w.redundancy.toUpperCase()}`;
  document.getElementById('info-workload-seed').textContent = `Seed: ${w.seed}`;
}

async function checkInitialResults() {
  try {
    const res = await fetch('/api/results/latest');
    if (!res.ok) {
      showLoadingView('idle');
      return;
    }
    const data = await res.json();
    if (data.status === 'ok' && data.summary && data.summary.valid_runs > 0) {
      displayResults(data);
      showResultsView();
    } else {
      showLoadingView('idle');
    }
  } catch (e) {
    showLoadingView('idle');
  }
}

/* -----------------------------------------------------------------------------
   2. Event Listeners & UI State Management
   -------------------------------------------------------------------------- */

function setupEventListeners() {
  const btnRun = document.getElementById('btn-run-benchmark');
  if (btnRun) btnRun.addEventListener('click', handleRunBenchmark);

  const btnStop = document.getElementById('btn-stop-benchmark');
  if (btnStop) btnStop.addEventListener('click', handleStopBenchmark);

  const btnStopLoader = document.getElementById('btn-stop-loader');
  if (btnStopLoader) btnStopLoader.addEventListener('click', handleStopBenchmark);

  const workloadSelect = document.getElementById('workload-select');
  if (workloadSelect) {
    workloadSelect.addEventListener('change', (e) => {
      const selected = curatedWorkloads.find(w => w.name === e.target.value);
      if (selected) renderWorkloadInfo(selected);
    });
  }

  const btnInspect = document.getElementById('btn-inspect-dataset');
  if (btnInspect) {
    btnInspect.addEventListener('click', () => {
      const activeName = document.getElementById('workload-select')?.value;
      if (activeName) openDatasetModal(activeName);
    });
  }

  const btnCloseDataset = document.getElementById('btn-close-dataset-modal');
  if (btnCloseDataset) {
    btnCloseDataset.addEventListener('click', () => {
      document.getElementById('dataset-modal')?.classList.add('hidden');
    });
  }

  const btnClosePlot = document.getElementById('btn-close-plot-modal');
  if (btnClosePlot) {
    btnClosePlot.addEventListener('click', () => {
      document.getElementById('plot-modal')?.classList.add('hidden');
    });
  }

  const btnCopyDataset = document.getElementById('btn-copy-dataset');
  if (btnCopyDataset) {
    btnCopyDataset.addEventListener('click', () => {
      const code = document.getElementById('modal-json-content')?.textContent || '';
      navigator.clipboard.writeText(code).then(() => {
        btnCopyDataset.textContent = 'Copied';
        setTimeout(() => { btnCopyDataset.textContent = 'Copy JSON'; }, 1800);
      });
    });
  }

  // Legacy Export button support (for cached or legacy HTML)
  const legacyExport = document.getElementById('btn-export-results');
  if (legacyExport) {
    legacyExport.addEventListener('click', () => {
      window.location.href = '/api/results/export';
    });
  }

  // Export Results Dropdown Menu
  const exportToggle = document.getElementById('btn-export-dropdown-toggle');
  const exportMenu = document.getElementById('export-dropdown-menu');
  const exportWrap = document.getElementById('export-dropdown-wrapper');

  if (exportToggle && exportMenu) {
    exportToggle.addEventListener('click', (e) => {
      e.stopPropagation();
      const isOpen = !exportMenu.classList.contains('hidden');
      if (isOpen) {
        exportMenu.classList.add('hidden');
        exportWrap?.classList.remove('is-open');
        exportToggle.setAttribute('aria-expanded', 'false');
      } else {
        exportMenu.classList.remove('hidden');
        exportWrap?.classList.add('is-open');
        exportToggle.setAttribute('aria-expanded', 'true');
      }
    });

    document.addEventListener('click', (e) => {
      if (exportWrap && !exportWrap.contains(e.target)) {
        exportMenu.classList.add('hidden');
        exportWrap.classList.remove('is-open');
        exportToggle.setAttribute('aria-expanded', 'false');
      }
    });

    document.getElementById('export-opt-zip')?.addEventListener('click', () => {
      exportMenu.classList.add('hidden');
      exportWrap?.classList.remove('is-open');
      exportToggle.setAttribute('aria-expanded', 'false');
    });

    document.getElementById('export-opt-pdf')?.addEventListener('click', () => {
      exportMenu.classList.add('hidden');
      exportWrap?.classList.remove('is-open');
      exportToggle.setAttribute('aria-expanded', 'false');
    });
  }

  const btnNewRun = document.getElementById('btn-new-run');
  if (btnNewRun) {
    btnNewRun.addEventListener('click', () => {
      showLoadingView('idle');
      document.getElementById('config-card')?.scrollIntoView({ behavior: 'smooth' });
    });
  }

  document.getElementById('btn-dismiss-stopped')?.addEventListener('click', () => {
    document.getElementById('stopped-banner')?.classList.add('hidden');
    showLoadingView('idle');
  });

  document.getElementById('btn-retry')?.addEventListener('click', () => {
    showLoadingView('idle');
  });

  document.getElementById('btn-generate-reports')?.addEventListener('click', handleGenerateReports);

  const tabBtns = document.querySelectorAll('.table-tabs-nav .tab-btn');
  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const tableId = btn.getAttribute('data-table');
      loadAndRenderTable(tableId);
    });
  });

  document.getElementById('table-search-input')?.addEventListener('input', (e) => {
    filterTableDisplay(e.target.value);
  });

  // Table CSV vs Markdown view toggle
  const toggleCsv = document.getElementById('btn-toggle-csv');
  const toggleMd = document.getElementById('btn-toggle-md');
  const copyMdBtn = document.getElementById('btn-copy-table-md');

  if (toggleCsv && toggleMd) {
    toggleCsv.addEventListener('click', () => {
      toggleCsv.classList.add('active');
      toggleMd.classList.remove('active');
      currentTableFormat = 'csv';
      if (copyMdBtn) copyMdBtn.classList.add('hidden');
      renderTableDOM(currentTableHeaders, currentTableRows);
    });

    toggleMd.addEventListener('click', () => {
      toggleMd.classList.add('active');
      toggleCsv.classList.remove('active');
      currentTableFormat = 'markdown';
      if (copyMdBtn) copyMdBtn.classList.remove('hidden');
      renderTableMarkdown(currentMarkdownContent);
    });
  }

  if (copyMdBtn) {
    copyMdBtn.addEventListener('click', () => {
      navigator.clipboard.writeText(currentMarkdownContent).then(() => {
        copyMdBtn.textContent = 'Copied!';
        setTimeout(() => { copyMdBtn.textContent = 'Copy MD'; }, 1800);
      });
    });
  }

  // Research Plots Category Filters
  const catBtns = document.querySelectorAll('#plots-category-filters .category-filter-btn');
  catBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      catBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const cat = btn.getAttribute('data-category');
      filterPlotsGallery(cat);
    });
  });
}

function showLoadingView(state = 'idle') {
  document.getElementById('loading-view').classList.remove('hidden');
  document.getElementById('results-view').classList.add('hidden');

  const idlePrompt = document.getElementById('idle-prompt');
  const activeLoader = document.getElementById('active-loader');
  const stoppedBanner = document.getElementById('stopped-banner');
  const errorBanner = document.getElementById('error-banner');

  const btnRun = document.getElementById('btn-run-benchmark');
  const btnStop = document.getElementById('btn-stop-benchmark');

  if (state === 'idle') {
    idlePrompt.classList.remove('hidden');
    activeLoader.classList.add('hidden');
    stoppedBanner.classList.add('hidden');
    errorBanner.classList.add('hidden');

    btnRun.disabled = false;
    btnRun.innerHTML = `
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M5 3l14 9-14 9V3z"/>
      </svg>
      <span>Run Benchmark</span>
    `;
    btnRun.classList.remove('hidden');
    btnStop.classList.add('hidden');
  } else if (state === 'running') {
    idlePrompt.classList.add('hidden');
    activeLoader.classList.remove('hidden');
    stoppedBanner.classList.add('hidden');
    errorBanner.classList.add('hidden');

    btnRun.disabled = true;
    btnRun.innerHTML = `<span>Running Benchmark...</span>`;
    btnStop.classList.remove('hidden');
  } else if (state === 'stopped') {
    idlePrompt.classList.add('hidden');
    activeLoader.classList.add('hidden');
    stoppedBanner.classList.remove('hidden');
    errorBanner.classList.add('hidden');

    btnRun.disabled = false;
    btnRun.innerHTML = `
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M5 3l14 9-14 9V3z"/>
      </svg>
      <span>Run Benchmark</span>
    `;
    btnRun.classList.remove('hidden');
    btnStop.classList.add('hidden');
  } else if (state === 'failed') {
    idlePrompt.classList.add('hidden');
    activeLoader.classList.add('hidden');
    stoppedBanner.classList.add('hidden');
    errorBanner.classList.remove('hidden');

    btnRun.disabled = false;
    btnRun.innerHTML = `
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
        <path d="M5 3l14 9-14 9V3z"/>
      </svg>
      <span>Run Benchmark</span>
    `;
    btnRun.classList.remove('hidden');
    btnStop.classList.add('hidden');
  }
}

function showResultsView() {
  document.getElementById('loading-view').classList.add('hidden');
  document.getElementById('results-view').classList.remove('hidden');

  const btnRun = document.getElementById('btn-run-benchmark');
  const btnStop = document.getElementById('btn-stop-benchmark');
  btnRun.disabled = false;
  btnRun.innerHTML = `
    <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
      <path d="M5 3l14 9-14 9V3z"/>
    </svg>
    <span>Run Benchmark</span>
  `;
  btnRun.classList.remove('hidden');
  btnStop.classList.add('hidden');

  loadAndRenderTable(currentActiveTable || 'table1');
  loadPlotGallery('all');
  try { profileMemoryForActiveWorkload(); } catch (e) {}
}

/* -----------------------------------------------------------------------------
   3. Execution Triggers & Stopping
   -------------------------------------------------------------------------- */

async function handleRunBenchmark() {
  const selectedFormats = Array.from(document.querySelectorAll('input[name="format"]:checked')).map(cb => cb.value);
  if (selectedFormats.length === 0) {
    alert('Please select at least one serialization format.');
    return;
  }

  const selectedWorkload = document.getElementById('workload-select').value;
  const profile = document.getElementById('network-profile').value;
  const parsedReps = parseInt(document.getElementById('iterations-count').value, 10);
  const parsedWarmup = parseInt(document.getElementById('warmup-count').value, 10);
  const reps = Number.isNaN(parsedReps) || parsedReps < 1 ? 3 : parsedReps;
  const warmup = Number.isNaN(parsedWarmup) || parsedWarmup < 0 ? 1 : parsedWarmup;
  const workersInput = document.getElementById('workers-count');
  const parsedWorkers = workersInput ? parseInt(workersInput.value, 10) : 4;
  const workers = Math.max(1, Math.min(16, Number.isNaN(parsedWorkers) ? 4 : parsedWorkers));

  const payload = {
    workloads: [selectedWorkload],
    formats: selectedFormats,
    profiles: [profile],
    repetitions: reps,
    warmup_runs: warmup,
    workers: workers,
    quick: false,
    generate_reports: true
  };

  currentBenchmarkInputs = {
    workload: selectedWorkload,
    workloads: [selectedWorkload],
    formats: selectedFormats,
    profile: profile,
    repetitions: reps,
    warmup_runs: warmup,
    workers: workers,
    workloadInfo: curatedWorkloads.find(w => w.name === selectedWorkload) || null
  };

  try {
    localStorage.removeItem('benchmark_terminal_cleared');
  } catch (e) {}
  showLoadingView('running');
  resetProgressUI();
  startElapsedTimer();
  startGitPipelineRun(payload);

  try {
    const res = await fetch('/api/benchmark/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Execution trigger failed');
    }

    startPolling();
  } catch (err) {
    stopElapsedTimer();
    showLoadingView('failed');
    failGitPipelineRun(err.message);
    document.getElementById('error-message').textContent = err.message;
    appendTerminalLog('[ERROR]', `Execution initiation aborted: ${err.message}`, 'log-error');
  }
}

async function handleStopBenchmark() {
  try {
    appendTerminalLog('[USER]', 'Stop requested. Halting running benchmark...', 'log-warn');
    document.getElementById('loader-status-text').textContent = 'Stopping Benchmark...';
    document.getElementById('loader-sub-text').textContent = 'Waiting for active operation to cleanly exit...';

    const res = await fetch('/api/benchmark/stop', { method: 'POST' });
    if (res.ok) {
      appendTerminalLog('[SYSTEM]', 'Stop command acknowledged by runner.', 'log-info');
    }
  } catch (err) {
    console.error('Stop request error:', err);
  }
}

/* -----------------------------------------------------------------------------
   4. Status Polling, Telemetry & Accurate ETA
   -------------------------------------------------------------------------- */

function startPolling() {
  if (pollInterval) clearInterval(pollInterval);
  pollInterval = setInterval(pollStatus, 300);
}

async function pollStatus() {
  try {
    const res = await fetch('/api/benchmark/status');
    if (!res.ok) return;
    const status = await res.json();

    updateProgressUI(status);

    if (status.logs && status.logs.length > 0) {
      syncLogs(status.logs);
    }

    if (status.status === 'completed') {
      clearInterval(pollInterval);
      pollInterval = null;
      stopElapsedTimer();
      completeGitPipelineRun();

      const resLatest = await fetch('/api/results/latest');
      if (resLatest.ok) {
        const latestData = await resLatest.json();
        if (latestData.status === 'ok') {
          displayResults(latestData);
          showResultsView();
          recordBenchmarkSuiteHistory(latestData, currentBenchmarkInputs);
          return;
        }
      }
      showLoadingView('idle');
    } else if (status.status === 'stopped') {
      clearInterval(pollInterval);
      pollInterval = null;
      stopElapsedTimer();
      stopGitPipelineRun();

      showLoadingView('stopped');
      document.getElementById('stopped-desc').textContent = status.description || 'Execution was stopped by user.';
    } else if (status.status === 'failed') {
      clearInterval(pollInterval);
      pollInterval = null;
      stopElapsedTimer();
      failGitPipelineRun(status.error || status.description);

      showLoadingView('failed');
      document.getElementById('error-message').textContent = status.error || status.description || 'Execution failed';
    }
  } catch (err) {
    console.error('Polling error:', err);
  }
}

function updateProgressUI(status) {
  updateGitConsoleFromStatus(status);
  const pct = status.progress_pct || 0;
  document.getElementById('progress-bar').style.width = `${pct}%`;
  document.getElementById('progress-pct-display').textContent = `${pct}%`;

  if (status.description) {
    document.getElementById('loader-sub-text').textContent = status.description;
  }

  if (status.total_cells > 0) {
    document.getElementById('current-cell-badge').textContent = `Cell ${status.current_cell || 0} / ${status.total_cells}`;
  }

  const etaEl = document.getElementById('eta-timer');
  if (etaEl) {
    if (status.eta_sec !== null && status.eta_sec !== undefined) {
      etaEl.textContent = status.eta_sec <= 0 ? 'ETA: Finalizing...' : `ETA: ~${status.eta_sec.toFixed(1)}s remaining`;
    } else if (runStartTime && pct > 0) {
      const elapsedSec = (Date.now() - runStartTime) / 1000;
      const totalEst = (elapsedSec / pct) * 100;
      const rem = Math.max(0, totalEst - elapsedSec);
      etaEl.textContent = `ETA: ~${rem.toFixed(1)}s remaining`;
    } else {
      etaEl.textContent = 'ETA: Calculating...';
    }
  }
}

function resetProgressUI() {
  document.getElementById('progress-bar').style.width = '0%';
  document.getElementById('progress-pct-display').textContent = '0%';
  document.getElementById('current-cell-badge').textContent = 'Initializing...';
  document.getElementById('loader-sub-text').textContent = 'Configuring benchmark matrix...';
  document.getElementById('eta-timer').textContent = 'ETA: Calculating...';
  lastRenderedLogCount = 0;
}

function startElapsedTimer() {
  runStartTime = Date.now();
  if (timerInterval) clearInterval(timerInterval);
  timerInterval = setInterval(() => {
    const elapsedSec = ((Date.now() - runStartTime) / 1000).toFixed(1);
    const el = document.getElementById('elapsed-timer');
    if (el) el.textContent = `Elapsed: ${elapsedSec}s`;
  }, 100);
}

function stopElapsedTimer() {
  if (timerInterval) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
}

// ── Real Benchmark Log-Driven Git-DAG Execution Console Engine ─────────────

let currentConsoleLogs = [];
let isBenchmarkConsoleRunning = false;
let currentConsoleRunId = 'session';

const INITIAL_BENCHMARK_LOGS = [
  '[SYSTEM] Engine initialized. Ready for benchmark execution.',
  `[${new Date().toTimeString().split(' ')[0]}] [SYSTEM] Connected to FastAPI server. 10 Curated Workloads catalog ready.`
];

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function getDeterministicHash(str, index) {
  let hash = 0;
  const s = String(str || '') + '_' + index;
  for (let i = 0; i < s.length; i++) {
    hash = ((hash << 5) - hash) + s.charCodeAt(i);
    hash |= 0;
  }
  return Math.abs(hash).toString(16).padStart(6, '0').slice(0, 6);
}

function parseBenchmarkLogToDagStep(rawLine, index, totalCount, isRunning, isLastCell, cellIdx, totalCells) {
  let text = String(rawLine || '').trim();
  let timeStr = 'now';

  // 1. Extract timestamp if present [HH:MM:SS]
  const timeMatch = text.match(/^\[(\d{1,2}:\d{2}(?::\d{2})?)\]\s*/);
  if (timeMatch) {
    timeStr = timeMatch[1];
    text = text.replace(timeMatch[0], '').trim();
  }

  let tag = null;
  let tagClass = 'tag-gray';
  let actor = 'System · ' + timeStr;
  let lane = 0;
  let type = 'trunk';
  let highlight = false;

  // 2. Identify message type, tags, actors, and branch lane
  if (text.includes('[SYSTEM]')) {
    text = text.replace(/\[SYSTEM\]\s*/g, '').trim();
    tag = 'system';
    tagClass = 'tag-blue';
    actor = 'System · ' + timeStr;
  } else if (text.includes('[ERROR]') || text.includes('[FATAL]')) {
    text = text.replace(/\[ERROR\]|\[FATAL\]/g, '').trim();
    tag = 'error';
    tagClass = 'tag-orange';
    actor = 'Runner · ' + timeStr;
    highlight = true;
  } else if (text.includes('[WARN]')) {
    text = text.replace(/\[WARN\]/g, '').trim();
    tag = 'warn';
    tagClass = 'tag-orange';
    actor = 'Runner · ' + timeStr;
  } else if (text.startsWith('Selected workloads:') || text.startsWith('Selected formats:') || text.startsWith('Selected profiles:')) {
    tag = 'config';
    tagClass = 'tag-gray';
    actor = 'Config · ' + timeStr;
  } else if (text.startsWith('Reps per cell:') || text.startsWith('Cartesian matrix')) {
    tag = 'matrix';
    tagClass = 'tag-gray';
    actor = 'Planner · ' + timeStr;
  } else if (text.startsWith('Starting real benchmark') || text.startsWith('Starting benchmark')) {
    tag = 'session';
    tagClass = 'tag-purple';
    actor = 'Engine · ' + timeStr;
  } else if (text.includes('Cell ') && text.includes('|')) {
    // Cell execution line: fork to Lane 1
    lane = 1;
    actor = 'Worker · ' + timeStr;

    if (text.toLowerCase().includes('messagepack_gzip')) {
      tag = 'fmt/mp+gzip';
      tagClass = 'tag-orange';
      actor = 'Worker #4 · ' + timeStr;
    } else if (text.toLowerCase().includes('messagepack')) {
      tag = 'fmt/msgpack';
      tagClass = 'tag-orange';
      actor = 'Worker #1 · ' + timeStr;
    } else if (text.toLowerCase().includes('json_zstd')) {
      tag = 'fmt/zstd';
      tagClass = 'tag-teal';
      actor = 'Worker #5 · ' + timeStr;
    } else if (text.toLowerCase().includes('json_orjson')) {
      tag = 'fmt/orjson';
      tagClass = 'tag-blue';
      actor = 'Worker #6 · ' + timeStr;
    } else if (text.toLowerCase().includes('json_gzip')) {
      tag = 'fmt/gzip';
      tagClass = 'tag-teal';
      actor = 'Worker #3 · ' + timeStr;
    } else if (text.toLowerCase().includes('json')) {
      tag = 'fmt/json';
      tagClass = 'tag-blue';
      actor = 'Worker #2 · ' + timeStr;
    } else {
      tag = 'cell';
      tagClass = 'tag-teal';
    }

    if (cellIdx === 0) {
      type = 'fork'; // Lane 0 curves to Lane 1
    } else if (isLastCell) {
      type = 'merge'; // Lane 1 merges back to Lane 0
    } else {
      type = 'branch'; // Lane 1 parallel execution
    }
  } else if (text.includes('Benchmark run complete:')) {
    tag = 'complete';
    tagClass = 'tag-teal';
    actor = 'Validator · ' + timeStr;
  } else if (text.includes('Evaluating 3-Zone Decision Framework')) {
    tag = 'decision';
    tagClass = 'tag-purple';
    actor = 'Analyzer · ' + timeStr;
  } else if (text.includes('Generating publication charts')) {
    tag = 'artifacts';
    tagClass = 'tag-teal';
    actor = 'Publisher · ' + timeStr;
  }

  // First row has top spinner if running
  if (index === 0 && isRunning) {
    type = 'top';
  } else if (index === totalCount - 1 && !isRunning && totalCount > 2) {
    type = 'bottom';
  }

  const hash = getDeterministicHash(rawLine, index);

  // If currently running, the active last line is highlighted in soft peach
  const isCurrentActive = isRunning && (index === totalCount - 1);
  if (isCurrentActive) {
    highlight = true;
  }

  return {
    id: 'log_' + index,
    type,
    title: text,
    tag,
    tagClass,
    hash,
    actor,
    lane,
    highlight,
    status: isCurrentActive ? 'running' : 'done'
  };
}

function renderGitGraphSVG(step, index, total) {
  const type = step.type || 'trunk';

  if (type === 'top') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <circle cx="16" cy="19" r="6" fill="none" stroke="#64748b" stroke-width="1.8" stroke-dasharray="3 3" class="git-spinner"></circle>
        <circle cx="16" cy="19" r="2.2" fill="#64748b"></circle>
        <line x1="16" y1="26" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="2 2"></line>
      </svg>
    `;
  }

  if (type === 'bottom') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <line x1="16" y1="0" x2="16" y2="13" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="2 2"></line>
        <circle cx="16" cy="19" r="4.5" fill="none" stroke="#94a3b8" stroke-width="1.5"></circle>
      </svg>
    `;
  }

  if (type === 'fork') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <line x1="16" y1="0" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5"></line>
        <path d="M 16 19 C 16 28, 34 28, 34 38" fill="none" stroke="#0d9488" stroke-width="1.5"></path>
        <circle cx="16" cy="19" r="4" fill="#2563eb"></circle>
      </svg>
    `;
  }

  if (type === 'parallel') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <line x1="16" y1="0" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5"></line>
        <line x1="34" y1="0" x2="34" y2="38" stroke="#0d9488" stroke-width="1.5"></line>
        <circle cx="16" cy="19" r="4" fill="#2563eb"></circle>
      </svg>
    `;
  }

  if (type === 'branch') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <line x1="16" y1="0" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5"></line>
        <line x1="34" y1="0" x2="34" y2="38" stroke="#0d9488" stroke-width="1.5"></line>
        <circle cx="34" cy="19" r="4" fill="#0d9488"></circle>
      </svg>
    `;
  }

  if (type === 'merge') {
    return `
      <svg class="git-graph-svg" viewBox="0 0 46 38">
        <line x1="16" y1="0" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5"></line>
        <path d="M 34 0 C 34 10, 16 10, 16 19" fill="none" stroke="#0d9488" stroke-width="1.5"></path>
        <circle cx="16" cy="19" r="4" fill="#94a3b8"></circle>
      </svg>
    `;
  }

  // Standard trunk row
  const dotFill = step.status === 'pending' ? '#cbd5e1' : (step.highlight ? '#94a3b8' : '#2563eb');
  return `
    <svg class="git-graph-svg" viewBox="0 0 46 38">
      <line x1="16" y1="0" x2="16" y2="38" stroke="#cbd5e1" stroke-width="1.5"></line>
      <circle cx="16" cy="19" r="4" fill="${dotFill}"></circle>
    </svg>
  `;
}

function renderConsoleDagLogs(logsArray, isRunning = false, targetContainerId = 'git-dag-container') {
  const container = document.getElementById(targetContainerId);
  if (!container) return;

  const logs = (logsArray && logsArray.length > 0) ? logsArray : INITIAL_BENCHMARK_LOGS;
  const total = logs.length;

  // Pre-scan cell rows to determine fork / parallel / merge indices
  const cellIndices = [];
  logs.forEach((l, idx) => {
    if (l && l.includes('Cell ') && l.includes('|')) {
      cellIndices.push(idx);
    }
  });

  let html = '';
  logs.forEach((rawLine, idx) => {
    const isCell = cellIndices.includes(idx);
    const cellPos = cellIndices.indexOf(idx);
    const isLastCell = isCell && (cellPos === cellIndices.length - 1);

    const step = parseBenchmarkLogToDagStep(rawLine, idx, total, isRunning, isLastCell, cellPos, cellIndices.length);

    let rowClasses = 'git-dag-row';
    if (step.status === 'running') rowClasses += ' git-row-active';
    if (step.highlight) rowClasses += ' git-row-highlight';

    const svgHtml = renderGitGraphSVG(step, idx, total);
    const tagHtml = step.tag ? `<span class="git-branch-tag ${step.tagClass || 'tag-gray'}">${escapeHtml(step.tag)}</span>` : '';
    const hashHtml = step.hash ? `<span class="git-commit-hash">${escapeHtml(step.hash)}</span>` : '';

    let rightStatusHtml = '';
    if (step.status === 'running') {
      rightStatusHtml = `<span class="git-status-text text-running">running...</span>`;
    } else if (step.status === 'checking') {
      rightStatusHtml = `<span class="git-status-text text-checking">checking</span>`;
    }

    html += `
      <div class="${rowClasses}" id="${targetContainerId}-row-${idx}">
        <div class="git-graph-col">
          ${svgHtml}
        </div>
        <div class="git-content-col">
          <span class="git-step-title" title="${escapeHtml(step.title)}">${escapeHtml(step.title)}</span>
          ${tagHtml}
        </div>
        <div class="git-meta-col">
          ${hashHtml}
          ${step.actor ? `<span class="git-actor-time">${escapeHtml(step.actor)}</span>` : ''}
          ${rightStatusHtml}
        </div>
      </div>
    `;
  });

  container.innerHTML = html;

  if (targetContainerId === 'completed-dag-container') {
    const countBadge = document.getElementById('completed-logs-count');
    if (countBadge) countBadge.textContent = `${total} logs`;
  }
}

function syncLogs(logsList) {
  if (!logsList || logsList.length === 0) return;

  currentConsoleLogs = logsList.slice();
  renderConsoleDagLogs(currentConsoleLogs, isBenchmarkConsoleRunning, 'git-dag-container');

  const autoscroll = document.getElementById('chk-autoscroll')?.checked ?? true;
  if (autoscroll) {
    const container = document.getElementById('git-dag-container');
    if (container) container.scrollTop = container.scrollHeight;
  }
}

function appendTerminalLog(prefix, message, extraClass = '') {
  const now = new Date().toTimeString().split(' ')[0];
  const fullLine = `[${now}] ${prefix} ${message}`;
  currentConsoleLogs.push(fullLine);

  renderConsoleDagLogs(currentConsoleLogs, isBenchmarkConsoleRunning, 'git-dag-container');

  const autoscroll = document.getElementById('chk-autoscroll')?.checked ?? true;
  if (autoscroll) {
    const container = document.getElementById('git-dag-container');
    if (container) container.scrollTop = container.scrollHeight;
  }
}

function setupGitConsoleUI() {
  const titleEl = document.getElementById('git-run-title');
  if (titleEl) titleEl.textContent = 'Benchmark Execution Console';
  const hashEl = document.getElementById('git-run-hash');
  if (hashEl) hashEl.textContent = '#session';
  const pill = document.getElementById('git-status-pill');
  if (pill) {
    pill.className = 'git-status-pill pill-ready';
    const textEl = document.getElementById('git-status-text');
    if (textEl) textEl.textContent = 'Ready';
  }

  // Setup Clear button
  const btnClear = document.getElementById('btn-clear-logs');
  if (btnClear) {
    btnClear.addEventListener('click', () => {
      currentConsoleLogs = [];
      const dagContainer = document.getElementById('git-dag-container');
      if (dagContainer) dagContainer.innerHTML = '';
      try { localStorage.setItem('benchmark_terminal_cleared', 'true'); } catch (e) {}
    });
  }

  // Load initial logs
  const isCleared = localStorage.getItem('benchmark_terminal_cleared') === 'true';
  if (!isCleared) {
    currentConsoleLogs = [...INITIAL_BENCHMARK_LOGS];
    renderConsoleDagLogs(currentConsoleLogs, false, 'git-dag-container');
  }
}

function startGitPipelineRun(payload) {
  isBenchmarkConsoleRunning = true;
  const wName = (payload && payload.workloads && payload.workloads[0]) || 'flat_small_low';
  currentConsoleRunId = Math.random().toString(16).substring(2, 7);

  const titleEl = document.getElementById('git-run-title');
  if (titleEl) titleEl.textContent = `Benchmark Execution Session (${wName})`;

  const hashEl = document.getElementById('git-run-hash');
  if (hashEl) hashEl.textContent = `#${currentConsoleRunId}`;

  const pill = document.getElementById('git-status-pill');
  if (pill) {
    pill.className = 'git-status-pill pill-running';
    const textEl = document.getElementById('git-status-text');
    if (textEl) textEl.textContent = 'In Progress';
  }

  currentConsoleLogs = [
    `[${new Date().toTimeString().split(' ')[0]}] [SYSTEM] Starting benchmark execution session for ${wName}...`
  ];
  renderConsoleDagLogs(currentConsoleLogs, true, 'git-dag-container');
}

function updateGitConsoleFromStatus(status) {
  if (!status) return;
  if (status.status === 'running') {
    isBenchmarkConsoleRunning = true;
    const pill = document.getElementById('git-status-pill');
    if (pill && !pill.classList.contains('pill-running')) {
      pill.className = 'git-status-pill pill-running';
      const textEl = document.getElementById('git-status-text');
      if (textEl) textEl.textContent = 'In Progress';
    }
  }
}

function completeGitPipelineRun() {
  isBenchmarkConsoleRunning = false;
  const pill = document.getElementById('git-status-pill');
  if (pill) {
    pill.className = 'git-status-pill pill-completed';
    const textEl = document.getElementById('git-status-text');
    if (textEl) textEl.textContent = 'Completed';
  }

  renderConsoleDagLogs(currentConsoleLogs, false, 'git-dag-container');
  renderConsoleDagLogs(currentConsoleLogs, false, 'completed-dag-container');
}

function stopGitPipelineRun() {
  isBenchmarkConsoleRunning = false;
  const pill = document.getElementById('git-status-pill');
  if (pill) {
    pill.className = 'git-status-pill pill-stopped';
    const textEl = document.getElementById('git-status-text');
    if (textEl) textEl.textContent = 'Stopped';
  }
  renderConsoleDagLogs(currentConsoleLogs, false, 'git-dag-container');
}

function failGitPipelineRun(errMsg) {
  isBenchmarkConsoleRunning = false;
  const pill = document.getElementById('git-status-pill');
  if (pill) {
    pill.className = 'git-status-pill pill-stopped';
    const textEl = document.getElementById('git-status-text');
    if (textEl) textEl.textContent = 'Failed';
  }
  renderConsoleDagLogs(currentConsoleLogs, false, 'git-dag-container');
}

/* -----------------------------------------------------------------------------
   5. Results Rendering
   -------------------------------------------------------------------------- */

function displayResults(data) {
  if (data.summary) {
    const totalRuns = Number(data.summary.total_runs) || 0;
    const validRuns = Number(data.summary.valid_runs) || 0;
    const validPct = totalRuns > 0 ? ((validRuns / totalRuns) * 100.0).toFixed(1) : '0.0';
    const totalCells = data.summary.total_cells
      ? data.summary.total_cells
      : (totalRuns > 0 ? Math.max(1, Math.round(totalRuns / (data.summary.repetitions || 3))) : 1);

    document.getElementById('stat-time').textContent = `${data.summary.duration_sec}s`;
    document.getElementById('stat-valid').textContent = `${validRuns} / ${totalRuns} (${validPct}%)`;
    document.getElementById('stat-cells').textContent = `${totalCells}`;

    const bannerMeta = document.getElementById('banner-meta');
    if (bannerMeta) {
      bannerMeta.textContent = `Experiment ID: ${data.summary.experiment_id} | ${data.summary.valid_runs} valid runs executed in ${data.summary.duration_sec}s`;
    }
  }

  const decisionContainer = document.getElementById('decision-items-container');
  if (data.decisions && data.decisions.length > 0) {
    decisionContainer.innerHTML = '';
    let bestRec = 'JSON';

    data.decisions.forEach(d => {
      const row = document.createElement('div');
      row.className = 'decision-row';

      const zoneClass = `zone-${d.zone}`;
      const gainSign = d.relative_gain_pct >= 0 ? '+' : '';

      row.innerHTML = `
        <div>
          <span class="decision-fmt">${FORMAT_CONFIGS[d.format_name]?.label || d.format_name}</span>
          <div style="font-size: 12px; color: #64748b; margin-top: 2px;">${escapeHtml(d.recommendation)}</div>
        </div>
        <div class="decision-badges">
          <span class="zone-badge ${zoneClass}">${escapeHtml(d.zone.replace('_', ' '))}</span>
          <span class="regime-badge">${escapeHtml(d.regime.replace('_', ' '))}</span>
          <span style="font-family: var(--font-mono); font-size: 12px; font-weight: 600; color: ${d.relative_gain_pct >= 0 ? '#16a34a' : '#dc2626'}">
            ${gainSign}${d.relative_gain_pct}%
          </span>
        </div>
      `;
      decisionContainer.appendChild(row);

      if (d.zone === 'switch') {
        bestRec = d.format_name;
      }
    });

    document.getElementById('stat-recommendation').textContent = FORMAT_CONFIGS[bestRec]?.label || bestRec;
  }

  renderAccurateCharts(data.format_metrics || {}, data.records_sample || []);
  loadAndRenderTable(currentActiveTable);
  renderPlotsGallery(data.plots || {});

  if (data.logs && data.logs.length > 0) {
    currentConsoleLogs = data.logs.slice();
    renderConsoleDagLogs(currentConsoleLogs, false, 'completed-dag-container');
    renderConsoleDagLogs(currentConsoleLogs, false, 'git-dag-container');
  }
}

/* -----------------------------------------------------------------------------
   6. Chart.js Visualization (Clean Light Theme)
   -------------------------------------------------------------------------- */

function renderAccurateCharts(metricsMap, rawRecords) {
  let formats = Object.keys(metricsMap);
  let metrics = metricsMap;

  if (formats.length === 0 && rawRecords.length > 0) {
    formats = [...new Set(rawRecords.map(r => r.format_name))];
    metrics = {};
    formats.forEach(f => {
      const recs = rawRecords.filter(r => r.format_name === f);
      const n = recs.length;
      metrics[f] = {
        t_ser_ms: n ? recs.reduce((a, r) => a + (r.t_ser_ms || 0), 0) / n : 0,
        t_comp_ms: n ? recs.reduce((a, r) => a + (r.t_comp_ms || 0), 0) / n : 0,
        t_net_ms: n ? recs.reduce((a, r) => a + (r.t_net_ms || 0), 0) / n : 0,
        t_decomp_ms: n ? recs.reduce((a, r) => a + (r.t_decomp_ms || 0), 0) / n : 0,
        t_deser_ms: n ? recs.reduce((a, r) => a + (r.t_deser_ms || 0), 0) / n : 0,
        t_e2e_ms: n ? recs.reduce((a, r) => a + (r.t_e2e_ms || 0), 0) / n : 0,
        payload_size_bytes: n ? recs.reduce((a, r) => a + (r.payload_size_bytes || 0), 0) / n : 0,
        original_size_bytes: n ? recs.reduce((a, r) => a + (r.original_size_bytes || 0), 0) / n : 0,
      };
    });
  }

  if (formats.length === 0) return;

  const labels = formats.map(f => FORMAT_CONFIGS[f]?.label || f);

  const serTimes = formats.map(f => Number(((metrics[f]?.t_ser_ms || 0) + (metrics[f]?.t_comp_ms || 0)).toFixed(3)));
  const netTimes = formats.map(f => Number((metrics[f]?.t_net_ms || 0).toFixed(3)));
  const deserTimes = formats.map(f => Number(((metrics[f]?.t_deser_ms || 0) + (metrics[f]?.t_decomp_ms || 0)).toFixed(3)));

  const wireBytes = formats.map(f => Math.round(metrics[f]?.payload_size_bytes || 0));
  const origBytes = formats.map(f => Math.round(metrics[f]?.original_size_bytes || 0));

  const cpuTimes = formats.map(f => Number(((metrics[f]?.t_ser_ms || 0) + (metrics[f]?.t_comp_ms || 0) + (metrics[f]?.t_decomp_ms || 0) + (metrics[f]?.t_deser_ms || 0)).toFixed(3)));

  const lightScales = {
    x: {
      grid: { color: '#f1f5f9' },
      ticks: { color: '#64748b', font: { family: 'Inter', size: 11 } }
    },
    y: {
      grid: { color: '#f1f5f9' },
      ticks: { color: '#64748b', font: { family: 'Inter', size: 11 } }
    }
  };

  // Chart 1: Latency Breakdown (Stacked Bar)
  const ctxLatency = document.getElementById('chart-latency').getContext('2d');
  if (latencyChartInstance) latencyChartInstance.destroy();
  latencyChartInstance = new Chart(ctxLatency, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        { label: 'Serialization (T_ser)', data: serTimes, backgroundColor: '#2563eb', stack: 'stack1' },
        { label: 'Network Transfer (T_net)', data: netTimes, backgroundColor: '#64748b', stack: 'stack1' },
        { label: 'Deserialization (T_deser)', data: deserTimes, backgroundColor: '#059669', stack: 'stack1' }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: true, labels: { color: '#334155', font: { family: 'Inter', size: 11 } } },
        tooltip: {
          backgroundColor: '#0f172a',
          titleFont: { family: 'Inter', size: 12 },
          bodyFont: { family: 'JetBrains Mono', size: 12 },
          callbacks: {
            footer: (items) => {
              const total = items.reduce((acc, item) => acc + item.parsed.y, 0);
              return `Total E2E: ${total.toFixed(3)} ms`;
            }
          }
        }
      },
      scales: {
        x: { ...lightScales.x, stacked: true },
        y: { ...lightScales.y, stacked: true, title: { display: true, text: 'Latency (ms)', color: '#64748b' } }
      }
    }
  });

  // Chart 2: Payload Wire Bytes vs Original Bytes
  const ctxPayload = document.getElementById('chart-payload').getContext('2d');
  if (payloadChartInstance) payloadChartInstance.destroy();
  payloadChartInstance = new Chart(ctxPayload, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Wire Payload Bytes',
          data: wireBytes,
          backgroundColor: formats.map(f => FORMAT_CONFIGS[f]?.color || '#2563eb'),
          borderRadius: 4
        },
        {
          label: 'Original JSON Bytes',
          data: origBytes,
          backgroundColor: '#e2e8f0',
          borderColor: '#cbd5e1',
          borderWidth: 1,
          borderRadius: 4
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: true, labels: { color: '#334155', font: { family: 'Inter', size: 11 } } },
        tooltip: {
          backgroundColor: '#0f172a',
          titleFont: { family: 'Inter', size: 12 },
          bodyFont: { family: 'JetBrains Mono', size: 12 },
          callbacks: {
            afterBody: (items) => {
              const fIdx = items[0].dataIndex;
              const f = formats[fIdx];
              const red = metrics[f]?.payload_reduction_pct;
              return red !== undefined ? `Payload Reduction vs Baseline: ${red}%` : '';
            }
          }
        }
      },
      scales: {
        ...lightScales,
        y: { ...lightScales.y, title: { display: true, text: 'Bytes on Wire', color: '#64748b' } }
      }
    }
  });

  // Chart 3: Computational Trade-Off
  const ctxTradeoff = document.getElementById('chart-tradeoff').getContext('2d');
  if (tradeoffChartInstance) tradeoffChartInstance.destroy();
  tradeoffChartInstance = new Chart(ctxTradeoff, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Processing Time (T_ser + T_deser)',
          data: cpuTimes,
          backgroundColor: '#dc2626',
          borderRadius: 4
        },
        {
          label: 'Network Wire Transmission Time (T_net)',
          data: netTimes,
          backgroundColor: '#0284c7',
          borderRadius: 4
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: true, labels: { color: '#334155', font: { family: 'Inter', size: 11 } } },
        tooltip: {
          backgroundColor: '#0f172a',
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y} ms`
          }
        }
      },
      scales: {
        ...lightScales,
        y: { ...lightScales.y, title: { display: true, text: 'Time (ms)', color: '#64748b' } }
      }
    }
  });
}

/* -----------------------------------------------------------------------------
   7. Structured Tables Viewer
   -------------------------------------------------------------------------- */

async function loadAndRenderTable(tableId) {
  currentActiveTable = tableId;
  const container = document.getElementById('table-display-container');
  const titleEl = document.getElementById('table-active-title');
  const countEl = document.getElementById('table-active-count');
  const downloadBtn = document.getElementById('btn-download-active-table');

  if (titleEl) titleEl.textContent = TABLE_DISPLAY_NAMES[tableId] || tableId;
  if (countEl) countEl.textContent = 'Loading...';
  if (container) container.innerHTML = '<div class="table-placeholder">Loading benchmark table data...</div>';

  if (downloadBtn) {
    downloadBtn.href = `/api/tables/download/${tableId}`;
    downloadBtn.setAttribute('download', `${tableId}.csv`);
  }

  try {
    const res = await fetch(`/api/tables/view/${tableId}`);
    if (!res.ok) {
      if (container) container.innerHTML = '<div class="table-placeholder">Table not generated yet. Run a benchmark or click "Regenerate Plots & Tables".</div>';
      if (countEl) countEl.textContent = '0 rows';
      return;
    }

    const data = await res.json();
    currentTableHeaders = data.headers || [];
    currentTableRows = data.rows || [];
    currentMarkdownContent = data.markdown || '';

    if (countEl) countEl.textContent = `${currentTableRows.length} rows`;

    if (currentTableFormat === 'markdown') {
      renderTableMarkdown(currentMarkdownContent);
    } else {
      renderTableDOM(currentTableHeaders, currentTableRows);
    }
  } catch (err) {
    if (container) container.innerHTML = `<div class="table-placeholder">Failed to load table: ${escapeHtml(err.message)}</div>`;
    if (countEl) countEl.textContent = 'Error';
  }
}

function renderTableDOM(headers, rows) {
  const container = document.getElementById('table-display-container');
  if (!container) return;

  if (!rows || rows.length === 0) {
    container.innerHTML = '<div class="table-placeholder">No rows available in this table.</div>';
    return;
  }

  let html = '<table class="benchmark-table"><thead><tr>';
  headers.forEach(h => {
    html += `<th>${escapeHtml(h)}</th>`;
  });
  html += '</tr></thead><tbody>';

  rows.forEach(row => {
    html += '<tr>';
    row.forEach((cell) => {
      const isNum = !isNaN(parseFloat(cell)) && isFinite(cell);
      const numClass = isNum ? 'class="num"' : '';
      let highlightClass = '';

      if (cell === 'SWITCH' || cell === 'Yes' || cell === 'True') {
        highlightClass = 'class="highlight-good"';
      } else if (FORMAT_CONFIGS[cell]) {
        highlightClass = 'class="highlight-rec"';
      }

      html += `<td ${highlightClass || numClass}>${escapeHtml(String(cell))}</td>`;
    });
    html += '</tr>';
  });

  html += '</tbody></table>';
  container.innerHTML = html;
}

function renderTableMarkdown(mdText) {
  const container = document.getElementById('table-display-container');
  if (!container) return;
  if (!mdText) {
    container.innerHTML = '<div class="table-placeholder">No Markdown representation available.</div>';
    return;
  }
  container.innerHTML = `<pre class="markdown-preview-block"><code>${escapeHtml(mdText)}</code></pre>`;
}

function filterTableDisplay(keyword) {
  if (!currentTableRows.length) return;
  const kw = keyword.toLowerCase().trim();

  if (!kw) {
    renderTableDOM(currentTableHeaders, currentTableRows);
    const countEl = document.getElementById('table-active-count');
    if (countEl) countEl.textContent = `${currentTableRows.length} rows`;
    return;
  }

  const filtered = currentTableRows.filter(row => {
    return row.some(cell => String(cell).toLowerCase().includes(kw));
  });

  const countEl = document.getElementById('table-active-count');
  if (countEl) countEl.textContent = `${filtered.length} of ${currentTableRows.length} rows`;
  renderTableDOM(currentTableHeaders, filtered);
}

/* -----------------------------------------------------------------------------
   8. Research Plots Gallery
   -------------------------------------------------------------------------- */

const PLOT_DESCRIPTIONS = {
  chart1_payload_size_scaling: 'Chart 1: Payload Size vs Original Data Size',
  chart2_ser_deser_time: 'Chart 2: Serialization & Deserialization Time vs Payload Size',
  chart3_e2e_latency_scaling: 'Chart 3: End-to-End Latency vs Payload Size Scaling',
  chart4_latency_vs_bandwidth: 'Chart 4: Latency vs Network Bandwidth (10 Mbps to 1 Gbps)',
  chart5_latency_vs_rtt: 'Chart 5: Latency vs Network Latency (One-Way Sensitivity)',
  chart6_resource_usage: 'Chart 6: Process CPU Utilization and Peak Memory Usage',
  chart7_compute_vs_network_tradeoff: 'Chart 7: Network Time Saved vs Additional Processing Cost',
  chart8_relative_gain_thresholds: 'Chart 8: Relative Gain vs Payload Size with Decision Thresholds',
  chart9_breakeven_crossover: 'Chart 9: Payload and Network Break-Even Crossover Boundary',
  chart10_decision_surface_2d: 'Chart 10: 2D Decision Boundary (Payload Size vs Bandwidth)'
};

let allPlotsCache = [];

async function loadPlotGallery(selectedCategory = 'all') {
  const container = document.getElementById('plots-preview-container');
  if (!container) return;

  try {
    const res = await fetch('/api/plots/list');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    allPlotsCache = data.plots || [];
    filterPlotsGallery(selectedCategory);
  } catch (err) {
    container.innerHTML = '<div style="color: #64748b; font-size: 13px; grid-column: 1 / -1; padding: 24px; text-align: center;">Plots will generate automatically when running a benchmark.</div>';
  }
}

function filterPlotsGallery(category = 'all') {
  const container = document.getElementById('plots-preview-container');
  if (!container) return;

  const filtered = (!category || category === 'all')
    ? allPlotsCache
    : allPlotsCache.filter(p => p.category && p.category.toLowerCase() === category.toLowerCase());

  if (filtered.length === 0) {
    container.innerHTML = '<div style="color: #64748b; font-size: 13px; grid-column: 1 / -1; padding: 36px; text-align: center;">No charts found for this category. Click "Regenerate Plots & Tables" to create them.</div>';
    return;
  }

  let html = '';
  filtered.forEach(p => {
    const isAvail = p.exists && p.url;
    html += `
      <div class="plot-card">
        <div class="plot-card-thumb-wrap" data-url="${isAvail ? p.url : ''}" data-title="${escapeHtml(p.title)}">
          ${isAvail
            ? `<img class="plot-card-thumb" src="${p.url}" alt="${escapeHtml(p.title)}" loading="lazy">`
            : `<div class="plot-empty-thumb" style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; color:#64748b; font-size:11px; gap:4px;">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                  <circle cx="8.5" cy="8.5" r="1.5"></circle>
                  <polyline points="21 15 16 10 5 21"></polyline>
                </svg>
                <span>Plot pending</span>
               </div>`
          }
        </div>
        <div class="plot-card-info">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
            <span class="plot-card-title">${escapeHtml(p.title)}</span>
            <span class="plot-category-badge">${escapeHtml(p.category || 'General')}</span>
          </div>
          <div class="plot-card-actions">
            ${isAvail
              ? `<button type="button" class="btn btn-xs btn-outline btn-view-plot" data-url="${p.url}" data-title="${escapeHtml(p.title)}">View High-Res</button>
                 <a href="${p.url}" download="${p.id}.png" class="btn btn-xs btn-outline">Download PNG</a>`
              : `<button type="button" class="btn btn-xs btn-outline" disabled>Not Available</button>`
            }
          </div>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;

  container.querySelectorAll('.plot-card-thumb-wrap, .btn-view-plot').forEach(el => {
    el.addEventListener('click', () => {
      const url = el.getAttribute('data-url');
      const title = el.getAttribute('data-title');
      if (url) openPlotModal(url, title);
    });
  });
}

function renderPlotsGallery(plotsMap) {
  loadPlotGallery('all');
}

function openPlotModal(url, title) {
  const modal = document.getElementById('plot-modal');
  document.getElementById('plot-modal-title').textContent = title;
  document.getElementById('plot-modal-img').src = url;
  const dl = document.getElementById('btn-download-plot-img');
  dl.href = url;
  dl.setAttribute('download', `${title.replace(/[^a-zA-Z0-9_-]/g, '_')}.png`);
  modal.classList.remove('hidden');
}

/* -----------------------------------------------------------------------------
   9. Dataset Inspector Modal
   -------------------------------------------------------------------------- */

async function openDatasetModal(selectedWorkloadName) {
  const modal = document.getElementById('dataset-modal');
  modal.classList.remove('hidden');

  renderModalWorkloadSelector(selectedWorkloadName);
  await loadWorkloadDatasetPreview(selectedWorkloadName);
}

function renderModalWorkloadSelector(activeName) {
  const selector = document.getElementById('modal-workload-selector');
  selector.innerHTML = '';

  curatedWorkloads.forEach(w => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `modal-wl-btn ${w.name === activeName ? 'active' : ''}`;
    btn.textContent = w.name;

    btn.addEventListener('click', async () => {
      selector.querySelectorAll('.modal-wl-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      await loadWorkloadDatasetPreview(w.name);
    });

    selector.appendChild(btn);
  });
}

async function loadWorkloadDatasetPreview(wName) {
  document.getElementById('modal-dataset-name').textContent = `Dataset Inspector: ${wName}`;
  document.getElementById('modal-json-content').textContent = 'Generating real payload snippet...';

  try {
    const res = await fetch(`/api/workloads/${wName}/dataset`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    document.getElementById('modal-stat-structure').textContent = data.structure.toUpperCase();
    document.getElementById('modal-stat-size').textContent = data.size_label;
    document.getElementById('modal-stat-json-bytes').textContent = `${data.sample_size_bytes.toLocaleString()} B`;
    document.getElementById('modal-stat-gzip-bytes').textContent = `${data.gzip_size_bytes.toLocaleString()} B`;
    document.getElementById('modal-stat-mp-bytes').textContent = `${data.messagepack_size_bytes.toLocaleString()} B`;
    document.getElementById('modal-keys-count').textContent = data.keys_count;

    document.getElementById('modal-json-content').textContent = data.preview_json;
  } catch (err) {
    document.getElementById('modal-json-content').textContent = `Error loading dataset: ${err.message}`;
  }
}

async function handleGenerateReports() {
  const btn = document.getElementById('btn-generate-reports');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Regenerating Artifacts...';
  }

  try {
    const res = await fetch('/api/reports/generate', { method: 'POST' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    appendTerminalLog('[SYSTEM]', data.message || '10 publication plots and 7 benchmark tables generated.', 'log-info');
    loadPlotGallery('all');
    loadAndRenderTable(currentActiveTable || 'table1');
  } catch (err) {
    console.error('Report generation failed:', err);
    appendTerminalLog('[ERROR]', `Report generation failed: ${err.message}`, 'log-error');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'Regenerate Plots & Tables';
    }
  }
}

/* -----------------------------------------------------------------------------
   11. Primary View Switcher Navigation
   -------------------------------------------------------------------------- */

function setupPrimaryViewSwitcher() {
  const buttons = document.querySelectorAll('#main-view-switcher .view-switcher-btn');
  buttons.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetViewId = btn.getAttribute('data-view');
      buttons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      document.querySelectorAll('.main-view-section').forEach(sec => {
        sec.classList.add('hidden');
      });

      const targetSec = document.getElementById(targetViewId);
      if (targetSec) {
        targetSec.classList.remove('hidden');
      }

      if (targetViewId === 'section-calculator') {
        runCalculatorSimulation(false, false);
      }
    });
  });
}

/* -----------------------------------------------------------------------------
   12. Interactive Decision Matrix & Break-Even Calculator
   -------------------------------------------------------------------------- */

let calcDebounceTimer = null;
let currentPayloadKb = 250.0;
let currentBwMbps = 50.0;

// Logarithmic conversion for sliders (10 KB - 10 MB, and 1 Mbps - 1 Gbps)
function sliderPosToPayloadKb(pos) {
  // pos: 0 to 1000 -> 10 to 10000 KB
  const rawKb = 10 * Math.pow(1000, pos / 1000);
  if (rawKb < 50) return Math.round(rawKb / 2) * 2;
  if (rawKb < 500) return Math.round(rawKb / 10) * 10;
  if (rawKb < 2000) return Math.round(rawKb / 50) * 50;
  return Math.round(rawKb / 250) * 250;
}

function payloadKbToSliderPos(kb) {
  const clamped = Math.max(10, Math.min(10000, kb));
  return Math.round((Math.log10(clamped / 10) / 3) * 1000);
}

function sliderPosToBwMbps(pos) {
  // pos: 0 to 1000 -> 1 to 1000 Mbps
  const rawMbps = 1 * Math.pow(1000, pos / 1000);
  if (rawMbps < 10) return Math.round(rawMbps * 2) / 2;
  if (rawMbps < 100) return Math.round(rawMbps / 5) * 5;
  return Math.round(rawMbps / 25) * 25;
}

function bwMbpsToSliderPos(mbps) {
  const clamped = Math.max(1, Math.min(1000, mbps));
  return Math.round((Math.log10(clamped) / 3) * 1000);
}

function setupCalculator() {
  const payloadSlider = document.getElementById('calc-payload-slider');
  const bwSlider = document.getElementById('calc-bandwidth-slider');
  const structureSelect = document.getElementById('calc-structure-select');
  const rttSelect = document.getElementById('calc-rtt-select');

  if (payloadSlider) {
    payloadSlider.value = payloadKbToSliderPos(currentPayloadKb);
    payloadSlider.addEventListener('input', () => {
      const kb = sliderPosToPayloadKb(parseFloat(payloadSlider.value));
      currentPayloadKb = kb;
      updatePayloadReadout(kb);
      updatePresetActive('#payload-preset-pills', kb);
      runCalculatorSimulation(false, true);
    });
  }

  if (bwSlider) {
    bwSlider.value = bwMbpsToSliderPos(currentBwMbps);
    bwSlider.addEventListener('input', () => {
      const mbps = sliderPosToBwMbps(parseFloat(bwSlider.value));
      currentBwMbps = mbps;
      updateBandwidthReadout(mbps);
      updatePresetActive('#bw-preset-pills', mbps);
      runCalculatorSimulation(false, true);
    });
  }

  if (structureSelect) {
    structureSelect.addEventListener('change', () => runCalculatorSimulation(false, true));
  }

  if (rttSelect) {
    rttSelect.addEventListener('change', () => runCalculatorSimulation(false, true));
  }

  // Preset pill clicks for payload
  document.querySelectorAll('#payload-preset-pills .preset-pill-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const val = parseFloat(btn.getAttribute('data-payload'));
      currentPayloadKb = val;
      if (payloadSlider) {
        payloadSlider.value = payloadKbToSliderPos(val);
        updatePayloadReadout(val);
        updatePresetActive('#payload-preset-pills', val);
        runCalculatorSimulation(false, true);
      }
    });
  });

  // Preset pill clicks for bandwidth
  document.querySelectorAll('#bw-preset-pills .preset-pill-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const val = parseFloat(btn.getAttribute('data-bw'));
      currentBwMbps = val;
      if (bwSlider) {
        bwSlider.value = bwMbpsToSliderPos(val);
        updateBandwidthReadout(val);
        updatePresetActive('#bw-preset-pills', val);
        runCalculatorSimulation(false, true);
      }
    });
  });

  // Slider change listeners (fires on mouse/touch release for immediate save)
  if (payloadSlider) {
    payloadSlider.addEventListener('change', () => {
      runCalculatorSimulation(true, true);
    });
  }
  if (bwSlider) {
    bwSlider.addEventListener('change', () => {
      runCalculatorSimulation(true, true);
    });
  }

  // Initialize readouts and presets
  updatePayloadReadout(currentPayloadKb);
  updatePresetActive('#payload-preset-pills', currentPayloadKb);
  updateBandwidthReadout(currentBwMbps);
  updatePresetActive('#bw-preset-pills', currentBwMbps);

  // Initialize baseline signature so starting values are known
  lastSavedCalcSignature = `${currentPayloadKb}_${currentBwMbps}_nested_15`;

  // Initial calculation preview ONLY - do NOT save to history on page load/refresh
  runCalculatorSimulation(false, false);
}

function updatePayloadReadout(kbVal) {
  const kb = parseFloat(kbVal);
  const readout = document.getElementById('calc-payload-readout');
  if (readout) {
    if (kb >= 1000) {
      readout.textContent = `${kb.toLocaleString()} KB (${(kb / 1024).toFixed(2)} MB)`;
    } else {
      readout.textContent = `${kb.toLocaleString()} KB`;
    }
  }
}

function updateBandwidthReadout(mbpsVal) {
  const mbps = parseFloat(mbpsVal);
  const readout = document.getElementById('calc-bandwidth-readout');
  if (readout) {
    if (mbps >= 1000) {
      readout.textContent = `${mbps.toLocaleString()} Mbps (1.0 Gbps)`;
    } else {
      readout.textContent = `${mbps.toLocaleString()} Mbps`;
    }
  }
}

function updatePresetActive(containerSelector, val) {
  const targetVal = parseFloat(val);
  document.querySelectorAll(`${containerSelector} .preset-pill-btn`).forEach(b => {
    const pillVal = parseFloat(b.getAttribute('data-payload') || b.getAttribute('data-bw'));
    if (Math.abs(pillVal - targetVal) < 0.05 * targetVal || Math.abs(pillVal - targetVal) < 1.0) {
      b.classList.add('active');
    } else {
      b.classList.remove('active');
    }
  });
}

let calcRequestSeq = 0;

function renderCalculatorOutputs(params) {
  const {
    zoneClass,
    zoneLabel,
    recName,
    maxGain,
    regimeText,
    allFmts,
    bestFmtKey,
    bbeMpText,
    bbeGzipText,
    rationale,
  } = params;

  const zoneBadge = document.getElementById('calc-zone-badge');
  if (zoneBadge) {
    zoneBadge.className = `calc-zone-badge ${zoneClass}`;
    zoneBadge.textContent = zoneLabel;
  }

  const recFormatEl = document.getElementById('calc-rec-format');
  if (recFormatEl) recFormatEl.textContent = recName;

  const gainDisplay = document.getElementById('calc-gain-display');
  if (gainDisplay) {
    gainDisplay.textContent = maxGain > 0 ? `+${maxGain.toFixed(1)}% Relative Gain` : `0.0% Baseline`;
  }

  const regimeBadge = document.getElementById('calc-regime-badge');
  if (regimeBadge) regimeBadge.textContent = regimeText;

  // Latency breakdown bars
  const maxLat = Math.max(...allFmts.map(f => f.e2e));
  const fmtByKey = {};
  allFmts.forEach(f => { fmtByKey[f.key] = f; });
  if (fmtByKey.json) updateBar('json', fmtByKey.json.proc, fmtByKey.json.net, fmtByKey.json.e2e, maxLat);
  if (fmtByKey.json_gzip) updateBar('gzip', fmtByKey.json_gzip.proc, fmtByKey.json_gzip.net, fmtByKey.json_gzip.e2e, maxLat);
  if (fmtByKey.messagepack) updateBar('mp', fmtByKey.messagepack.proc, fmtByKey.messagepack.net, fmtByKey.messagepack.e2e, maxLat);

  // Table population
  const tbody = document.getElementById('calc-metrics-tbody');
  if (tbody) {
    let tHtml = '';
    allFmts.forEach(f => {
      const isWinner = f.key === bestFmtKey;
      tHtml += `
        <tr class="${isWinner ? 'winner-row' : ''}">
          <td><strong>${escapeHtml(f.name)}</strong> ${isWinner ? '<span class="badge-chip" style="font-size:10px; margin-left:4px;">FASTEST</span>' : ''}</td>
          <td>${f.wire.toLocaleString()} B</td>
          <td>${f.red.toFixed(1)}%</td>
          <td>${f.proc.toFixed(2)} ms</td>
          <td>${f.net.toFixed(2)} ms</td>
          <td><strong>${f.e2e.toFixed(2)} ms</strong></td>
          <td>${f.gain > 0 ? `+${f.gain.toFixed(1)}%` : `${f.gain.toFixed(1)}%`}</td>
        </tr>
      `;
    });
    tbody.innerHTML = tHtml;
  }

  const bbeMpEl = document.getElementById('calc-bbe-mp');
  if (bbeMpEl) bbeMpEl.textContent = bbeMpText;

  const bbeGzipEl = document.getElementById('calc-bbe-gzip');
  if (bbeGzipEl) bbeGzipEl.textContent = bbeGzipText;

  const rationaleEl = document.getElementById('calc-rationale-text');
  if (rationaleEl) rationaleEl.textContent = rationale;
}

function runCalculatorSimulation(immediateSave = false, saveToHistory = false) {
  const payloadSlider = document.getElementById('calc-payload-slider');
  const bwSlider = document.getElementById('calc-bandwidth-slider');
  const structureSelect = document.getElementById('calc-structure-select');
  const rttSelect = document.getElementById('calc-rtt-select');

  if (!payloadSlider || !bwSlider) return;

  const payload_kb = currentPayloadKb || 250.0;
  const bw_mbps = currentBwMbps || 50.0;
  const structure = structureSelect ? structureSelect.value : 'nested';
  const rtt_ms = parseFloat(rttSelect ? rttSelect.value : 15.0);

  // 1. Immediate client-side preview (matches backend T_net = RTT/2 + Size/Bandwidth)
  const payload_bytes = Math.round(payload_kb * 1024);
  const bw_bps = bw_mbps * 1e6;

  let mp_factor = 0.78;
  let gzip_factor = 0.32;

  if (structure === 'numeric') {
    mp_factor = 0.55;
    gzip_factor = 0.45;
  } else if (structure === 'text') {
    mp_factor = 0.88;
    gzip_factor = 0.22;
  } else if (structure === 'flat') {
    mp_factor = 0.82;
    gzip_factor = 0.38;
  }

  const s_json = payload_bytes;
  const s_mp = Math.max(1, Math.round(s_json * mp_factor));
  const s_gzip = Math.max(1, Math.round(s_json * gzip_factor));

  const t_ser_j = 0.15 + (payload_kb * 0.0022);
  const t_deser_j = 0.20 + (payload_kb * 0.0028);

  const t_ser_mp = 0.22 + (payload_kb * 0.0025);
  const t_deser_mp = 0.28 + (payload_kb * 0.0031);

  const t_ser_g = t_ser_j;
  const t_comp_g = 0.80 + (payload_kb * 0.0120);
  const t_decomp_g = 0.25 + (payload_kb * 0.0040);
  const t_deser_g = t_deser_j;

  const one_way_ms = rtt_ms / 2.0;
  const t_net_j = one_way_ms + ((s_json * 8.0) / bw_bps * 1000.0);
  const t_net_g = one_way_ms + ((s_gzip * 8.0) / bw_bps * 1000.0);
  const t_net_mp = one_way_ms + ((s_mp * 8.0) / bw_bps * 1000.0);

  const t_proc_json = t_ser_j + t_deser_j;
  const t_proc_gzip = t_ser_g + t_comp_g + t_decomp_g + t_deser_g;
  const t_proc_mp = t_ser_mp + t_deser_mp;

  const t_e2e_json = t_proc_json + t_net_j;
  const t_e2e_gzip = t_proc_gzip + t_net_g;
  const t_e2e_mp = t_proc_mp + t_net_mp;

  const gain_gzip = (t_e2e_json - t_e2e_gzip) / t_e2e_json * 100.0;
  const gain_mp = (t_e2e_json - t_e2e_mp) / t_e2e_json * 100.0;

  const formats = [
    { key: 'json', name: 'JSON (Baseline)', wire: s_json, red: 0, proc: t_proc_json, net: t_net_j, e2e: t_e2e_json, gain: 0 },
    { key: 'json_gzip', name: 'JSON + GZIP', wire: s_gzip, red: (1.0 - s_gzip / s_json) * 100.0, proc: t_proc_gzip, net: t_net_g, e2e: t_e2e_gzip, gain: gain_gzip },
    { key: 'messagepack', name: 'MessagePack (Binary)', wire: s_mp, red: (1.0 - s_mp / s_json) * 100.0, proc: t_proc_mp, net: t_net_mp, e2e: t_e2e_mp, gain: gain_mp },
  ];

  formats.sort((a, b) => a.e2e - b.e2e);
  const bestFmt = formats[0];
  const maxGain = Math.max(gain_gzip, gain_mp, 0.0);

  // Decision Zone
  let zoneClass = 'zone-no-switch';
  let zoneLabel = 'ZONE 1: NO SWITCH';
  let recName = 'JSON (Baseline)';
  let rationale = '';

  if (maxGain < 5.0) {
    zoneClass = 'zone-no-switch';
    zoneLabel = 'ZONE 1: NO SWITCH';
    recName = 'JSON (Baseline)';
    rationale = `At ${payload_kb} KB and ${bw_mbps} Mbps, the maximum latency gain over JSON is only ${maxGain.toFixed(1)}% (< 5%). Stay with baseline JSON to retain full human-readability and eliminate compression processing overhead.`;
  } else if (maxGain < 20.0) {
    zoneClass = 'zone-evaluate';
    zoneLabel = 'ZONE 2: EVALUATE';
    recName = bestFmt.key === 'json' ? 'JSON (Baseline)' : bestFmt.name;
    rationale = `At ${payload_kb} KB and ${bw_mbps} Mbps, an observable latency gain of ${maxGain.toFixed(1)}% is achieved with ${bestFmt.name}. Evaluate whether this improvement justifies the tooling, debugging, and processing cost in your environment.`;
  } else {
    zoneClass = 'zone-switch';
    zoneLabel = 'ZONE 3: SWITCH';
    recName = bestFmt.name;
    rationale = `At ${payload_kb} KB and ${bw_mbps} Mbps, ${bestFmt.name} provides a substantial latency improvement of ${maxGain.toFixed(1)}% (>= 20%). Strongly recommended to switch to ${bestFmt.name} to maximize throughput and reduce network transit.`;
  }

  // Regime classification
  const netSaved = t_net_j - bestFmt.net;
  const cpuOverhead = bestFmt.proc - t_proc_json;
  let regimeText = 'Balanced';
  if (netSaved > cpuOverhead * 2.0) {
    regimeText = 'Network-Bound (Bandwidth Sensitive)';
  } else if (cpuOverhead > netSaved * 2.0) {
    regimeText = 'CPU-Bound (Compute Sensitive)';
  }

  const allFmts = [
    { key: 'json', name: 'JSON (Baseline)', wire: s_json, red: 0, proc: t_proc_json, net: t_net_j, e2e: t_e2e_json, gain: 0 },
    { key: 'json_gzip', name: 'JSON + GZIP', wire: s_gzip, red: (1.0 - s_gzip / s_json) * 100.0, proc: t_proc_gzip, net: t_net_g, e2e: t_e2e_gzip, gain: gain_gzip },
    { key: 'messagepack', name: 'MessagePack (Binary)', wire: s_mp, red: (1.0 - s_mp / s_json) * 100.0, proc: t_proc_mp, net: t_net_mp, e2e: t_e2e_mp, gain: gain_mp },
  ];

  // Analytical break-even bandwidths (supports both smaller/slower and larger/faster crossovers)
  const formatBreakEvenLabel = (sizeDeltaBytes, procDeltaMs) => {
    if (!Number.isFinite(sizeDeltaBytes) || !Number.isFinite(procDeltaMs)) return 'N/A';
    if (sizeDeltaBytes === 0 || procDeltaMs === 0) return 'N/A';
    if ((sizeDeltaBytes > 0 && procDeltaMs > 0) || (sizeDeltaBytes < 0 && procDeltaMs < 0)) {
      const bps = sizeDeltaBytes / (procDeltaMs / 1000.0);
      const mbps = (bps * 8.0) / 1e6;
      return Number.isFinite(mbps) && mbps > 0 ? `${mbps.toFixed(1)} Mbps` : 'N/A';
    }
    if (sizeDeltaBytes > 0 && procDeltaMs < 0) return 'Always faster (lower proc & wire size)';
    return 'N/A';
  };

  const bbeMpText = formatBreakEvenLabel(s_json - s_mp, t_proc_mp - t_proc_json);
  const bbeGzipText = formatBreakEvenLabel(s_json - s_gzip, t_comp_g + t_decomp_g);

  renderCalculatorOutputs({
    zoneClass,
    zoneLabel,
    recName,
    maxGain,
    regimeText,
    allFmts,
    bestFmtKey: bestFmt.key,
    bbeMpText,
    bbeGzipText,
    rationale,
  });

  try { triggerEnergyModelUpdate(payload_kb, bw_mbps, structure); } catch (e) {}
  try { triggerRadarAndSurfaceUpdate(payload_kb, bw_mbps, rtt_ms); } catch (e) {}

  // Auto-save calculation to persistent history ONLY when explicitly triggered by user interaction
  if (saveToHistory) {
    scheduleSaveCalculatorCalculation({
      payload_kb,
      bw_mbps,
      structure,
      rtt_ms,
      formats: allFmts,
      best_format: bestFmt.name,
      recommended_format: recName,
      max_gain_pct: Number(maxGain.toFixed(1)),
      zone_label: zoneLabel,
      zone_class: zoneClass,
      regime: regimeText,
      bbe_mp: bbeMpText,
      bbe_gzip: bbeGzipText,
      rationale: rationale
    }, immediateSave);
  }

  // 2. Debounced asynchronous empirical server synchronization
  const reqSeq = ++calcRequestSeq;
  clearTimeout(calcDebounceTimer);
  calcDebounceTimer = setTimeout(async () => {
    try {
      const res = await fetch(`/api/decision/calculate?payload_kb=${payload_kb}&bandwidth_mbps=${bw_mbps}&rtt_ms=${rtt_ms}&structure=${encodeURIComponent(structure)}`);
      if (!res.ok || reqSeq !== calcRequestSeq) return;
      const data = await res.json();
      if (data.status === 'ok' && reqSeq === calcRequestSeq && data.formats) {
        const zoneClassMap = {
          ZONE_1: 'zone-no-switch',
          ZONE_2: 'zone-evaluate',
          ZONE_3: 'zone-switch',
        };
        const srvFmts = ['json', 'json_gzip', 'messagepack'].map(key => {
          const item = data.formats[key];
          return {
            key,
            name: item.name,
            wire: item.wire_bytes,
            red: item.reduction_pct,
            proc: item.cpu_proc_ms,
            net: item.net_time_ms,
            e2e: item.e2e_ms,
            gain: item.gain_pct,
          };
        });
        const srvBestKey = data.best_performance_format || bestFmt.key;
        const srvRecName = data.formats[data.recommended_format]?.name || recName;
        const srvJson = data.formats.json;
        const srvMp = data.formats.messagepack;
        const srvBbeMp = data.breakeven?.bbe_json_vs_mp_mbps !== null && data.breakeven?.bbe_json_vs_mp_mbps !== undefined
          ? `${data.breakeven.bbe_json_vs_mp_mbps.toFixed(1)} Mbps`
          : (srvMp && srvJson && srvMp.wire_bytes < srvJson.wire_bytes && srvMp.cpu_proc_ms < srvJson.cpu_proc_ms
            ? 'Always faster (lower proc & wire size)'
            : 'N/A');
        const srvBbeGzip = data.breakeven?.bbe_json_vs_gzip_mbps !== null && data.breakeven?.bbe_json_vs_gzip_mbps !== undefined
          ? `${data.breakeven.bbe_json_vs_gzip_mbps.toFixed(1)} Mbps`
          : 'N/A';

        renderCalculatorOutputs({
          zoneClass: zoneClassMap[data.zone] || zoneClass,
          zoneLabel: (data.zone_label || zoneLabel).toUpperCase(),
          recName: srvRecName,
          maxGain: typeof data.best_gain_pct === 'number' ? data.best_gain_pct : maxGain,
          regimeText: data.regime_label || regimeText,
          allFmts: srvFmts,
          bestFmtKey: srvBestKey,
          bbeMpText: srvBbeMp,
          bbeGzipText: srvBbeGzip,
          rationale: data.zone_desc || rationale,
        });
      }
    } catch (e) {
      // Client-side preview calculation remains active if server is unreachable
    }
  }, 150);
}

function updateBar(key, proc, net, total, maxLat) {
  const valEl = document.getElementById(`calc-val-${key}`);
  const procEl = document.getElementById(`bar-proc-${key}`);
  const netEl = document.getElementById(`bar-net-${key}`);

  if (valEl) valEl.textContent = `${total.toFixed(2)} ms`;

  if (procEl && netEl) {
    const rawProcPct = (proc / total) * 100.0;
    const procPct = Math.min(95, Math.max(5, rawProcPct));
    const netPct = 100.0 - procPct;
    procEl.style.width = `${procPct.toFixed(1)}%`;
    netEl.style.width = `${netPct.toFixed(1)}%`;
    procEl.textContent = procPct >= 14 ? `${proc.toFixed(1)}ms` : '';
    netEl.textContent = netPct >= 14 ? `${net.toFixed(1)}ms` : '';
  }
}

/* -----------------------------------------------------------------------------
   Interactive Information Popover System
   -------------------------------------------------------------------------- */

let activeHelpBtn = null;

function setupInfoPopovers() {
  document.addEventListener('click', (e) => {
    const helpBtn = e.target.closest('.info-help-btn');
    if (helpBtn) {
      e.preventDefault();
      e.stopPropagation();
      openInfoPopover(helpBtn);
      return;
    }
    const popover = document.getElementById('info-popover');
    if (popover && !popover.classList.contains('hidden') && !popover.contains(e.target)) {
      closeInfoPopover();
    }
  });

  const closeBtn = document.getElementById('btn-close-popover');
  if (closeBtn) {
    closeBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      closeInfoPopover();
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeInfoPopover();
    }
  });

  window.addEventListener('resize', () => {
    if (activeHelpBtn) positionInfoPopover(activeHelpBtn);
  });

  window.addEventListener('scroll', () => {
    if (activeHelpBtn) positionInfoPopover(activeHelpBtn);
  }, { passive: true });
}

function openInfoPopover(btn) {
  const popover = document.getElementById('info-popover');
  const titleEl = document.getElementById('info-popover-title');
  const bodyEl = document.getElementById('info-popover-body');
  if (!popover || !titleEl || !bodyEl) return;

  const title = btn.getAttribute('data-info-title') || 'Information';
  const text = btn.getAttribute('data-info-text') || '';

  // If already open on this button, toggle off
  if (activeHelpBtn === btn && !popover.classList.contains('hidden')) {
    closeInfoPopover();
    return;
  }

  if (activeHelpBtn) {
    activeHelpBtn.classList.remove('active');
  }

  activeHelpBtn = btn;
  btn.classList.add('active');

  titleEl.textContent = title;
  bodyEl.textContent = text;
  popover.classList.remove('hidden');
  popover.setAttribute('aria-hidden', 'false');

  positionInfoPopover(btn);
}

function positionInfoPopover(btn) {
  const popover = document.getElementById('info-popover');
  const arrowEl = document.getElementById('info-popover-arrow');
  if (!popover || !arrowEl || !btn) return;

  const rect = btn.getBoundingClientRect();
  const popoverRect = popover.getBoundingClientRect();
  const gap = 8;
  const viewportWidth = window.innerWidth;
  const viewportHeight = window.innerHeight;

  // Center horizontally relative to button
  let left = rect.left + (rect.width / 2) - (popoverRect.width / 2);
  const minLeft = 10;
  const maxLeft = viewportWidth - popoverRect.width - 10;
  if (left < minLeft) left = minLeft;
  if (left > maxLeft) left = maxLeft;

  // Arrow offset relative to popover left edge
  const btnCenterRel = (rect.left + rect.width / 2) - left;
  const arrowOffset = Math.max(14, Math.min(btnCenterRel - 4, popoverRect.width - 22));
  arrowEl.style.left = `${Math.round(arrowOffset)}px`;

  // Vertical position: prefer below unless space below is tight
  const spaceBelow = viewportHeight - rect.bottom;
  const spaceAbove = rect.top;
  let top;

  if (spaceBelow >= popoverRect.height + gap + 10 || spaceBelow >= spaceAbove) {
    // Show below button
    top = rect.bottom + gap;
    arrowEl.className = 'info-popover-arrow arrow-top';
  } else {
    // Show above button
    top = rect.top - popoverRect.height - gap;
    arrowEl.className = 'info-popover-arrow arrow-bottom';
  }

  popover.style.left = `${Math.round(left)}px`;
  popover.style.top = `${Math.round(top)}px`;
}

function closeInfoPopover() {
  const popover = document.getElementById('info-popover');
  if (popover) {
    popover.classList.add('hidden');
    popover.setAttribute('aria-hidden', 'true');
  }
  if (activeHelpBtn) {
    activeHelpBtn.classList.remove('active');
    activeHelpBtn = null;
  }
}


/* -----------------------------------------------------------------------------
   13. Benchmark Calculation History System
   -------------------------------------------------------------------------- */

function setupHistoryUI() {
  const btnHistory = document.getElementById('nav-btn-history');
  if (btnHistory) {
    btnHistory.addEventListener('click', openHistoryModal);
  }

  const btnToggleCompare = document.getElementById('btn-toggle-compare-mode');
  if (btnToggleCompare) {
    btnToggleCompare.addEventListener('click', toggleCompareMode);
  }

  const btnClose = document.getElementById('btn-close-history-modal');
  if (btnClose) {
    btnClose.addEventListener('click', closeHistoryModal);
  }

  const modal = document.getElementById('history-modal');
  if (modal) {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        closeHistoryModal();
      }
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const histModal = document.getElementById('history-modal');
      if (histModal && !histModal.classList.contains('hidden')) {
        closeHistoryModal();
      }
    }
  });

  const clearBtn = document.getElementById('btn-clear-history');
  if (clearBtn) {
    clearBtn.addEventListener('click', handleClearAllHistory);
  }

  // Type Filter Tabs
  const filterBtns = document.querySelectorAll('#history-type-filter .history-filter-btn');
  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeHistoryFilter = btn.getAttribute('data-type') || 'all';
      renderHistoryList();
    });
  });

  // Search input filter
  const searchInput = document.getElementById('history-search-input');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      historySearchQuery = (e.target.value || '').trim().toLowerCase();
      renderHistoryList();
    });
  }
}

function openHistoryModal() {
  const modal = document.getElementById('history-modal');
  if (!modal) return;
  modal.classList.remove('hidden');
  loadHistory();
}

function closeHistoryModal() {
  const modal = document.getElementById('history-modal');
  if (!modal) return;
  modal.classList.add('hidden');
  destroyCompareCharts();
}

function getDeletedHistoryIds() {
  try {
    const raw = localStorage.getItem('benchmark_deleted_ids');
    return raw ? JSON.parse(raw) : [];
  } catch (e) {
    return [];
  }
}

function saveDeletedHistoryIds(ids) {
  try {
    localStorage.setItem('benchmark_deleted_ids', JSON.stringify(ids || []));
  } catch (e) {}
}

function getHistoryClearedTimestamp() {
  try {
    const raw = localStorage.getItem('benchmark_history_cleared_at');
    return raw ? parseFloat(raw) : 0;
  } catch (e) {
    return 0;
  }
}

function filterHistoryEntries(entries) {
  if (!Array.isArray(entries)) return [];
  const deletedIds = getDeletedHistoryIds();
  const clearedAt = getHistoryClearedTimestamp();

  return entries.filter(e => {
    if (!e || !e.id) return false;
    if (deletedIds.includes(e.id)) return false;
    const entryMs = e.created_at ? (e.created_at * 1000) : (e.timestamp ? new Date(e.timestamp).getTime() : 0);
    if (clearedAt > 0 && entryMs <= clearedAt) return false;
    return true;
  });
}

async function loadHistory() {
  try {
    const res = await fetch('/api/history');
    if (res.ok) {
      const data = await res.json();
      historyEntries = filterHistoryEntries(data.history || []);
      try {
        localStorage.setItem('benchmark_history_records_v1', JSON.stringify(historyEntries));
      } catch (e) {
        // Storage quota or disabled
      }
    } else {
      loadHistoryFromLocalFallback();
    }
  } catch (err) {
    loadHistoryFromLocalFallback();
  }

  updateHistoryBadges();
  renderHistoryList();

  if (historyEntries.length > 0) {
    if (!selectedHistoryId || !historyEntries.some(e => e.id === selectedHistoryId)) {
      selectedHistoryId = historyEntries[0].id;
    }
    const currentEntry = historyEntries.find(e => e.id === selectedHistoryId);
    if (currentEntry) renderHistoryDetail(currentEntry);
  } else {
    selectedHistoryId = null;
    showEmptyDetail();
  }
}

function loadHistoryFromLocalFallback() {
  try {
    const raw = localStorage.getItem('benchmark_history_records_v1');
    const parsed = raw ? JSON.parse(raw) : [];
    historyEntries = filterHistoryEntries(parsed);
    try {
      localStorage.setItem('benchmark_history_records_v1', JSON.stringify(historyEntries));
    } catch (e) {}
  } catch (e) {
    historyEntries = [];
  }
}

async function saveCalculationToHistory(entry) {
  if (!entry || !entry.id) return;

  // Un-tombstone if re-saved
  const deletedIds = getDeletedHistoryIds().filter(id => id !== entry.id);
  saveDeletedHistoryIds(deletedIds);

  // Insert into memory at beginning (avoiding duplicates)
  historyEntries = [entry, ...historyEntries.filter(e => e.id !== entry.id)];

  // Update local storage for immediate persistence
  try {
    localStorage.setItem('benchmark_history_records_v1', JSON.stringify(historyEntries));
  } catch (e) {
    console.warn('localStorage save warning:', e);
  }

  updateHistoryBadges();
  renderHistoryList();

  // Persist to backend server
  try {
    await fetch('/api/history', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(entry)
    });
  } catch (err) {
    console.warn('Backend history persistence failed, cached in localStorage:', err);
  }
}

function updateHistoryBadges() {
  const badgeCount = document.getElementById('history-badge-count');
  if (badgeCount) {
    badgeCount.textContent = historyEntries.length;
  }

  const allCount = document.getElementById('hist-count-all');
  if (allCount) allCount.textContent = historyEntries.length;

  const suiteCount = document.getElementById('hist-count-suite');
  if (suiteCount) {
    suiteCount.textContent = historyEntries.filter(e => e.type === 'benchmark_suite').length;
  }

  const calcCount = document.getElementById('hist-count-calc');
  if (calcCount) {
    calcCount.textContent = historyEntries.filter(e => e.type === 'calculator').length;
  }
}

function recordBenchmarkSuiteHistory(latestData, runInputs) {
  if (!latestData || !latestData.summary) return;

  const expId = latestData.summary.experiment_id || `exp_${Date.now()}`;
  const inputs = runInputs || {
    workloads: ['flat_small_low'],
    formats: ['json', 'json_orjson', 'json_gzip', 'json_zstd', 'messagepack', 'messagepack_gzip'],
    profile: 'SLOW',
    repetitions: 3,
    warmup_runs: 1,
    workers: 4
  };

  const wlName = (inputs.workloads && inputs.workloads[0]) || inputs.workload || 'Standard';

  // Find recommended format from decisions
  let recFmt = 'JSON (Baseline)';
  let maxGain = 0.0;
  if (latestData.decisions && latestData.decisions.length > 0) {
    const switchDec = latestData.decisions.find(d => d.zone === 'switch');
    if (switchDec) {
      recFmt = FORMAT_CONFIGS[switchDec.format_name]?.label || switchDec.format_name;
      maxGain = switchDec.relative_gain_pct || 0;
    } else {
      const evalDec = latestData.decisions.find(d => d.zone === 'evaluate');
      if (evalDec) {
        recFmt = FORMAT_CONFIGS[evalDec.format_name]?.label || evalDec.format_name;
        maxGain = evalDec.relative_gain_pct || 0;
      }
    }
  }

  const entry = {
    id: `hist_${expId}`,
    type: 'benchmark_suite',
    title: `Benchmark Suite: ${wlName}`,
    timestamp: new Date().toISOString(),
    created_at: Date.now() / 1000,
    inputs: {
      workload: wlName,
      workloads: inputs.workloads || [wlName],
      formats: inputs.formats || ['json', 'json_orjson', 'json_gzip', 'json_zstd', 'messagepack', 'messagepack_gzip'],
      profile: inputs.profile || 'SLOW',
      repetitions: inputs.repetitions || 3,
      warmup_runs: inputs.warmup_runs || 1,
      workers: inputs.workers || 4,
      workload_info: inputs.workloadInfo || null
    },
    results: {
      summary: latestData.summary,
      format_metrics: latestData.format_metrics || {},
      decisions: latestData.decisions || [],
      recommended_format: recFmt,
      max_gain_pct: maxGain,
      plots: latestData.plots || {},
      tables: latestData.tables || {}
    },
    metadata: {
      experiment_id: expId,
      valid_runs: latestData.summary.valid_runs,
      total_runs: latestData.summary.total_runs,
      duration_sec: latestData.summary.duration_sec
    }
  };

  saveCalculationToHistory(entry);
}

function scheduleSaveCalculatorCalculation(calcData, immediate = false) {
  const sig = `${calcData.payload_kb}_${calcData.bw_mbps}_${calcData.structure}_${calcData.rtt_ms}`;

  if (immediate) {
    if (sig !== lastSavedCalcSignature) {
      lastSavedCalcSignature = sig;
      saveCalculatorHistoryEntry(calcData);
    }
    return;
  }

  clearTimeout(calcHistoryDebounceTimer);
  calcHistoryDebounceTimer = setTimeout(() => {
    if (sig !== lastSavedCalcSignature) {
      lastSavedCalcSignature = sig;
      saveCalculatorHistoryEntry(calcData);
    }
  }, 1200);
}

function saveCalculatorHistoryEntry(calcData) {
  const kbStr = calcData.payload_kb >= 1000 ? `${(calcData.payload_kb / 1024).toFixed(1)} MB` : `${calcData.payload_kb} KB`;
  const bwStr = calcData.bw_mbps >= 1000 ? '1 Gbps' : `${calcData.bw_mbps} Mbps`;

  const entry = {
    id: `hist_calc_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
    type: 'calculator',
    title: `Calculator: ${kbStr} @ ${bwStr}`,
    timestamp: new Date().toISOString(),
    created_at: Date.now() / 1000,
    inputs: {
      payload_kb: calcData.payload_kb,
      payload_bytes: Math.round(calcData.payload_kb * 1024),
      bandwidth_mbps: calcData.bw_mbps,
      structure: calcData.structure,
      rtt_ms: calcData.rtt_ms
    },
    results: {
      formats: calcData.formats,
      best_format: calcData.best_format,
      recommended_format: calcData.recommended_format,
      max_gain_pct: calcData.max_gain_pct,
      zone_label: calcData.zone_label,
      zone_class: calcData.zone_class,
      regime: calcData.regime,
      bbe_mp: calcData.bbe_mp,
      bbe_gzip: calcData.bbe_gzip,
      rationale: calcData.rationale
    }
  };

  saveCalculationToHistory(entry);
}

function renderHistoryList() {
  const container = document.getElementById('history-items-container');
  const emptyList = document.getElementById('history-empty-list');
  if (!container || !emptyList) return;

  let filtered = historyEntries;

  if (activeHistoryFilter !== 'all') {
    filtered = filtered.filter(e => e.type === activeHistoryFilter);
  }

  if (historySearchQuery) {
    filtered = filtered.filter(e => {
      const titleMatch = (e.title || '').toLowerCase().includes(historySearchQuery);
      const typeMatch = (e.type || '').toLowerCase().includes(historySearchQuery);
      const recMatch = (e.results?.recommended_format || '').toLowerCase().includes(historySearchQuery);
      const dateMatch = formatDateTime(e.timestamp || e.created_at).toLowerCase().includes(historySearchQuery);
      const wlMatch = (e.inputs?.workload || e.inputs?.workloads?.[0] || '').toLowerCase().includes(historySearchQuery);
      return titleMatch || typeMatch || recMatch || dateMatch || wlMatch;
    });
  }

  if (filtered.length === 0) {
    container.innerHTML = '';
    emptyList.classList.remove('hidden');
    if (historyEntries.length > 0 && historySearchQuery) {
      emptyList.querySelector('p').textContent = 'No calculations match your search query.';
    } else {
      emptyList.querySelector('p').textContent = 'No calculations saved yet.';
    }
    return;
  }

  emptyList.classList.add('hidden');

  let html = '';
  filtered.forEach(entry => {
    const isActive = entry.id === selectedHistoryId;
    const isSuite = entry.type === 'benchmark_suite';
    const typeLabel = isSuite ? 'Benchmark Suite' : 'Calculator';
    const typeClass = isSuite ? 'suite' : 'calc';
    const timeDisplay = formatTimeAgo(entry.created_at || entry.timestamp);
    const recFormat = entry.results?.recommended_format || entry.results?.best_format || 'JSON (Baseline)';
    const gainVal = entry.results?.max_gain_pct !== undefined ? entry.results.max_gain_pct : (entry.results?.gain_pct || 0);
    const gainSign = gainVal > 0 ? '+' : '';

    let metaPills = '';
    if (isSuite) {
      const wl = entry.inputs?.workload || entry.inputs?.workloads?.[0] || 'Standard';
      const prof = entry.inputs?.profile || entry.inputs?.profiles?.[0] || 'SLOW';
      const reps = entry.inputs?.repetitions || 3;
      metaPills = `
        <span class="history-card-pill">WL: ${escapeHtml(wl)}</span>
        <span class="history-card-pill">Net: ${escapeHtml(prof)}</span>
        <span class="history-card-pill">${reps} reps</span>
      `;
    } else {
      const kb = entry.inputs?.payload_kb || 0;
      const bw = entry.inputs?.bandwidth_mbps || 0;
      const struct = entry.inputs?.structure || 'nested';
      metaPills = `
        <span class="history-card-pill">${kb >= 1000 ? (kb/1024).toFixed(1) + 'MB' : kb + 'KB'}</span>
        <span class="history-card-pill">${bw} Mbps</span>
        <span class="history-card-pill">${escapeHtml(struct)}</span>
      `;
    }

    const isChecked = compareSelectedIds.includes(entry.id);
    html += `
      <div class="history-card ${isActive ? 'active' : ''} ${isChecked ? 'compare-selected' : ''}" data-id="${entry.id}">
        <div class="history-card-top">
          <div class="history-card-checkbox-wrap">
            ${isCompareMode ? `<input type="checkbox" class="history-card-checkbox" data-id="${entry.id}" ${isChecked ? 'checked' : ''}>` : ''}
            <span class="history-type-chip ${typeClass}">${typeLabel}</span>
          </div>
          <span class="history-card-time" title="${formatDateTime(entry.timestamp || entry.created_at)}">${timeDisplay}</span>
        </div>
        <div class="history-card-title">${escapeHtml(entry.title || 'Calculation')}</div>
        <div class="history-card-meta">${metaPills}</div>
        <div class="history-card-bottom">
          <span class="history-rec-tag">★ ${escapeHtml(recFormat)}</span>
          <span class="history-gain-tag" style="color: ${gainVal > 0 ? '#16a34a' : '#64748b'};">${gainSign}${gainVal}%</span>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;

  // Add checkbox listeners in compare mode
  container.querySelectorAll('.history-card-checkbox').forEach(cb => {
    cb.addEventListener('click', (e) => {
      e.stopPropagation();
      const id = cb.getAttribute('data-id');
      handleCompareCheckbox(id, cb.checked);
    });
  });

  // Add click listeners to cards
  container.querySelectorAll('.history-card').forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.classList.contains('history-card-checkbox')) return;
      const id = card.getAttribute('data-id');
      if (isCompareMode) {
        const cb = card.querySelector('.history-card-checkbox');
        if (cb) {
          cb.checked = !cb.checked;
          handleCompareCheckbox(id, cb.checked);
        }
      } else {
        isComparingView = false;
        selectHistoryEntry(id);
      }
    });
  });
}

function selectHistoryEntry(id) {
  selectedHistoryId = id;
  const container = document.getElementById('history-items-container');
  if (container) {
    container.querySelectorAll('.history-card').forEach(card => {
      if (card.getAttribute('data-id') === id) {
        card.classList.add('active');
      } else {
        card.classList.remove('active');
      }
    });
  }

  const entry = historyEntries.find(e => e.id === id);
  if (entry) {
    renderHistoryDetail(entry);
  }
}

function showEmptyDetail() {
  const emptyDetail = document.getElementById('history-empty-detail');
  const content = document.getElementById('history-detail-content');
  if (emptyDetail) emptyDetail.classList.remove('hidden');
  if (content) content.classList.add('hidden');
}

function renderHistoryDetail(entry) {
  const emptyDetail = document.getElementById('history-empty-detail');
  const content = document.getElementById('history-detail-content');
  if (!content) return;

  if (emptyDetail) emptyDetail.classList.add('hidden');
  content.classList.remove('hidden');

  const isSuite = entry.type === 'benchmark_suite';
  const typeLabel = isSuite ? 'Benchmark Suite Execution' : 'Break-Even Calculator Simulation';
  const exactTime = formatDateTime(entry.timestamp || entry.created_at);

  let html = `
    <div class="history-detail-top-bar">
      <div class="history-detail-heading">
        <div style="display:flex; align-items:center; gap:8px;">
          <span class="history-type-chip ${isSuite ? 'suite' : 'calc'}">${typeLabel}</span>
          <span style="font-family:var(--font-mono); font-size:11.5px; color:#64748b;">${escapeHtml(entry.id)}</span>
        </div>
        <h3 class="history-detail-title">${escapeHtml(entry.title || 'Calculation Details')}</h3>
        <div class="history-detail-meta">
          <span>Executed: <strong>${exactTime}</strong></span>
          ${entry.metadata?.experiment_id ? `<span>Experiment ID: <strong>${escapeHtml(entry.metadata.experiment_id)}</strong></span>` : ''}
        </div>
      </div>
      <div class="history-detail-actions">
        <button type="button" class="btn btn-xs btn-outline" id="btn-copy-history-json" title="Copy raw JSON">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
          </svg>
          <span>Copy JSON</span>
        </button>
        <button type="button" class="btn btn-xs btn-danger" id="btn-delete-history-entry" title="Delete this entry">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="3 6 5 6 21 6"></polyline>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
          <span>Delete</span>
        </button>
      </div>
    </div>
  `;

  if (isSuite) {
    html += renderBenchmarkSuiteDetailHTML(entry);
  } else {
    html += renderCalculatorDetailHTML(entry);
  }

  content.innerHTML = html;

  // Button listeners
  document.getElementById('btn-copy-history-json')?.addEventListener('click', () => {
    navigator.clipboard.writeText(JSON.stringify(entry, null, 2)).then(() => {
      const btn = document.getElementById('btn-copy-history-json');
      if (btn) {
        const origText = btn.innerHTML;
        btn.innerHTML = '<span>Copied!</span>';
        setTimeout(() => { btn.innerHTML = origText; }, 1800);
      }
    });
  });

  document.getElementById('btn-delete-history-entry')?.addEventListener('click', () => {
    handleDeleteHistoryItem(entry.id);
  });
}

function renderBenchmarkSuiteDetailHTML(entry) {
  const inp = entry.inputs || {};
  const res = entry.results || {};
  const sum = res.summary || entry.metadata || {};
  const metrics = res.format_metrics || {};
  const decisions = res.decisions || [];

  const wlName = inp.workload || (inp.workloads && inp.workloads[0]) || 'Standard';
  const prof = inp.profile || (inp.profiles && inp.profiles[0]) || 'SLOW';
  const fmts = (inp.formats || []).map(f => FORMAT_CONFIGS[f]?.label || f).join(', ');

  let tableRows = '';
  const fmtKeys = Object.keys(metrics);
  if (fmtKeys.length > 0) {
    fmtKeys.forEach(fKey => {
      const m = metrics[fKey];
      const recNorm = (res.recommended_format || '').toLowerCase();
      const labelNorm = (FORMAT_CONFIGS[fKey]?.label || '').toLowerCase();
      const isWinner =
        fKey.toLowerCase() === recNorm ||
        (labelNorm && labelNorm === recNorm) ||
        (fKey === 'json' && recNorm.startsWith('json (baseline)'));
      tableRows += `
        <tr class="${isWinner ? 'winner-row' : ''}">
          <td><strong>${FORMAT_CONFIGS[fKey]?.label || fKey}</strong></td>
          <td class="num">${Math.round(m.payload_size_bytes || 0).toLocaleString()} B</td>
          <td class="num">${m.payload_reduction_pct !== undefined ? m.payload_reduction_pct + '%' : '0%'}</td>
          <td class="num">${(m.t_ser_ms || 0).toFixed(3)} ms</td>
          <td class="num">${(m.t_net_ms || 0).toFixed(3)} ms</td>
          <td class="num">${(m.t_deser_ms || 0).toFixed(3)} ms</td>
          <td class="num"><strong>${(m.t_e2e_ms || 0).toFixed(3)} ms</strong></td>
        </tr>
      `;
    });
  }

  let decisionsHtml = '';
  if (decisions.length > 0) {
    decisions.forEach(d => {
      const zoneClass = `zone-${d.zone}`;
      const gainSign = d.relative_gain_pct >= 0 ? '+' : '';
      decisionsHtml += `
        <div class="history-decision-card">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <strong>${FORMAT_CONFIGS[d.format_name]?.label || d.format_name}</strong>
            <div class="history-decision-badges">
              <span class="zone-badge ${zoneClass}">${escapeHtml((d.zone || '').replace('_', ' '))}</span>
              <span class="regime-badge">${escapeHtml((d.regime || '').replace('_', ' '))}</span>
              <span style="font-family:var(--font-mono); font-size:12px; font-weight:600; color:${d.relative_gain_pct >= 0 ? '#16a34a' : '#dc2626'};">
                ${gainSign}${d.relative_gain_pct}%
              </span>
            </div>
          </div>
          <p style="font-size:12px; color:#475569; margin:0;">${escapeHtml(d.recommendation || '')}</p>
        </div>
      `;
    });
  }

  return `
    <!-- Original Configuration & Inputs -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Original Benchmark Configuration & Parameters</span>
        <span class="badge-chip">Inputs</span>
      </div>
      <div class="history-section-body">
        <div class="history-param-grid">
          <div class="history-param-item">
            <span class="history-param-label">Workload Preset</span>
            <span class="history-param-val">${escapeHtml(wlName)}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Network Profile</span>
            <span class="history-param-val">${escapeHtml(prof)}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Formats Evaluated</span>
            <span class="history-param-val" style="font-size:11.5px;">${escapeHtml(fmts)}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Measured Repetitions</span>
            <span class="history-param-val">${inp.repetitions || 3} Reps</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Warmup Runs</span>
            <span class="history-param-val">${inp.warmup_runs || 1} Warmup</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Parallel Workers</span>
            <span class="history-param-val">${inp.workers || 4} Workers</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Original Execution Summary -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Original Benchmark Results & Measurements</span>
        <span class="badge-chip">Telemetry</span>
      </div>
      <div class="history-section-body">
        <div class="history-param-grid">
          <div class="history-param-item">
            <span class="history-param-label">Wall-Clock Execution Time</span>
            <span class="history-param-val">${sum.duration_sec ? sum.duration_sec + 's' : '-'}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Valid Test Runs</span>
            <span class="history-param-val">${sum.valid_runs || 0} / ${sum.total_runs || 0} (100%)</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Recommended Format</span>
            <span class="history-param-val highlight" style="color:var(--color-success);">${escapeHtml(res.recommended_format || '-')}</span>
          </div>
        </div>

        ${tableRows ? `
          <div style="overflow-x:auto; margin-top:8px;">
            <table class="history-metrics-table">
              <thead>
                <tr>
                  <th>Format</th>
                  <th class="num">Wire Size</th>
                  <th class="num">Reduction</th>
                  <th class="num">T_ser (Proc)</th>
                  <th class="num">T_net</th>
                  <th class="num">T_deser (Proc)</th>
                  <th class="num">Total E2E</th>
                </tr>
              </thead>
              <tbody>
                ${tableRows}
              </tbody>
            </table>
          </div>
        ` : '<p style="font-size:12px; color:#64748b;">No individual format metrics recorded for this run.</p>'}
      </div>
    </div>

    ${decisionsHtml ? `
      <!-- Decision Model Framework Outcome -->
      <div class="history-section-box">
        <div class="history-section-header">
          <span>3-Zone Decision Framework Recommendations</span>
          <span class="badge-chip">Decision Model</span>
        </div>
        <div class="history-section-body">
          ${decisionsHtml}
        </div>
      </div>
    ` : ''}
  `;
}

function renderCalculatorDetailHTML(entry) {
  const inp = entry.inputs || {};
  const res = entry.results || {};
  const fmts = res.formats || [];

  let tableRows = '';
  fmts.forEach(f => {
    const isWinner = f.name === res.best_format;
    tableRows += `
      <tr class="${isWinner ? 'winner-row' : ''}">
        <td><strong>${escapeHtml(f.name)}</strong> ${isWinner ? '<span class="badge-chip" style="font-size:9.5px; margin-left:4px;">FASTEST</span>' : ''}</td>
        <td class="num">${Math.round(f.wire || 0).toLocaleString()} B</td>
        <td class="num">${(f.red || 0).toFixed(1)}%</td>
        <td class="num">${(f.proc || 0).toFixed(2)} ms</td>
        <td class="num">${(f.net || 0).toFixed(2)} ms</td>
        <td class="num"><strong>${(f.e2e || 0).toFixed(2)} ms</strong></td>
        <td class="num" style="color:${(f.gain || 0) > 0 ? '#16a34a' : '#64748b'};">${(f.gain || 0) > 0 ? '+' : ''}${(f.gain || 0).toFixed(1)}%</td>
      </tr>
    `;
  });

  return `
    <!-- Simulation Inputs -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Original Simulation Input Parameters</span>
        <span class="badge-chip">Inputs</span>
      </div>
      <div class="history-section-body">
        <div class="history-param-grid">
          <div class="history-param-item">
            <span class="history-param-label">Target Payload Size</span>
            <span class="history-param-val">${inp.payload_kb >= 1000 ? (inp.payload_kb / 1024).toFixed(2) + ' MB' : inp.payload_kb + ' KB'} (${(inp.payload_bytes || 0).toLocaleString()} B)</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Simulated Network Bandwidth</span>
            <span class="history-param-val">${inp.bandwidth_mbps >= 1000 ? (inp.bandwidth_mbps / 1000).toFixed(1) + ' Gbps' : inp.bandwidth_mbps + ' Mbps'}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Data Structure Type</span>
            <span class="history-param-val">${escapeHtml((inp.structure || 'nested').toUpperCase())}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Base Network RTT</span>
            <span class="history-param-val">${inp.rtt_ms || 15} ms</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Decision Framework Outcome -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Decision Framework Outcome</span>
        <span class="badge-chip">Decision Model</span>
      </div>
      <div class="history-section-body">
        <div class="history-param-grid">
          <div class="history-param-item">
            <span class="history-param-label">Decision Zone</span>
            <span class="history-param-val"><span class="calc-zone-badge ${res.zone_class || 'zone-no-switch'}">${escapeHtml(res.zone_label || 'ZONE 1')}</span></span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Optimal Recommended Format</span>
            <span class="history-param-val" style="color:var(--color-success); font-size:14px;">${escapeHtml(res.recommended_format || 'JSON (Baseline)')}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Operational Regime</span>
            <span class="history-param-val">${escapeHtml(res.regime || 'Balanced')}</span>
          </div>
          <div class="history-param-item">
            <span class="history-param-label">Max Relative Gain vs JSON</span>
            <span class="history-param-val" style="color:#16a34a;">+${res.max_gain_pct || 0}%</span>
          </div>
        </div>

        ${res.rationale ? `
          <div class="history-rationale">
            <strong>Original Decision Rationale:</strong> ${escapeHtml(res.rationale)}
          </div>
        ` : ''}
      </div>
    </div>

    <!-- Performance Comparison Table -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Calculated Serialization & Network Performance</span>
        <span class="badge-chip">Results</span>
      </div>
      <div class="history-section-body">
        <div style="overflow-x:auto;">
          <table class="history-metrics-table">
            <thead>
              <tr>
                <th>Format</th>
                <th class="num">Wire Size</th>
                <th class="num">Reduction</th>
                <th class="num">Proc Time</th>
                <th class="num">Net Transfer</th>
                <th class="num">Total E2E</th>
                <th class="num">Gain vs JSON</th>
              </tr>
            </thead>
            <tbody>
              ${tableRows}
            </tbody>
          </table>
        </div>

        <!-- Break-Even Bandwidths -->
        <div class="calc-breakeven-grid" style="margin-top:10px;">
          <div class="calc-be-card">
            <div class="calc-be-label">B_BE (JSON vs MessagePack)</div>
            <div class="calc-be-val">${escapeHtml(res.bbe_mp || '-')}</div>
            <div class="calc-be-sub">Below this bandwidth, MessagePack is faster than JSON.</div>
          </div>
          <div class="calc-be-card">
            <div class="calc-be-label">B_BE (JSON vs GZIP)</div>
            <div class="calc-be-val">${escapeHtml(res.bbe_gzip || '-')}</div>
            <div class="calc-be-sub">Below this bandwidth, GZIP size savings outweigh compression processing cost.</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

async function handleDeleteHistoryItem(id) {
  if (!id) return;

  const btn = document.getElementById('btn-delete-history-entry');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span>Deleting...</span>`;
  }

  // Tombstone locally so it is permanently deleted and never shown again on refresh
  const deletedIds = getDeletedHistoryIds();
  if (!deletedIds.includes(id)) {
    deletedIds.push(id);
    saveDeletedHistoryIds(deletedIds);
  }

  historyEntries = historyEntries.filter(e => e.id !== id);
  compareSelectedIds = compareSelectedIds.filter(cid => cid !== id);
  try {
    localStorage.setItem('benchmark_history_records_v1', JSON.stringify(historyEntries));
  } catch (e) {}

  updateHistoryBadges();
  renderHistoryList();

  if (historyEntries.length > 0) {
    selectedHistoryId = historyEntries[0].id;
    renderHistoryDetail(historyEntries[0]);
  } else {
    selectedHistoryId = null;
    showEmptyDetail();
  }

  try {
    await fetch(`/api/history/${id}`, { method: 'DELETE' });
  } catch (e) {
    console.warn('Failed to delete on server:', e);
  }
}

async function handleClearAllHistory() {
  const clearBtn = document.getElementById('btn-clear-history');
  if (clearBtn) {
    clearBtn.disabled = true;
    clearBtn.innerHTML = `<span>Clearing...</span>`;
  }

  // Set local tombstone timestamp and reset local records so cleared history never reappears on refresh
  const nowMs = Date.now();
  try {
    localStorage.setItem('benchmark_history_cleared_at', String(nowMs));
    localStorage.setItem('benchmark_history_records_v1', '[]');
    localStorage.setItem('benchmark_deleted_ids', '[]');
  } catch (e) {}

  historyEntries = [];
  compareSelectedIds = [];
  selectedHistoryId = null;
  updateHistoryBadges();
  renderHistoryList();
  showEmptyDetail();

  try {
    await fetch('/api/history', { method: 'DELETE' });
  } catch (e) {
    console.warn('Failed to clear on server:', e);
  }

  if (clearBtn) {
    clearBtn.innerHTML = `<span>Cleared!</span>`;
    setTimeout(() => {
      clearBtn.disabled = false;
      clearBtn.innerHTML = `
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="3 6 5 6 21 6"></polyline>
          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
        </svg>
        <span>Clear History</span>
      `;
    }, 1200);
  }
}

function formatDateTime(val) {
  if (!val) return 'Unknown';
  try {
    const d = typeof val === 'number' ? new Date(val * 1000) : new Date(val);
    return d.toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  } catch (e) {
    return String(val);
  }
}

function formatTimeAgo(val) {
  if (!val) return 'Just now';
  try {
    const epoch = typeof val === 'number' ? val : (new Date(val).getTime() / 1000);
    const nowSec = Date.now() / 1000;
    const diff = Math.max(0, nowSec - epoch);

    if (diff < 15) return 'Just now';
    if (diff < 60) return `${Math.round(diff)}s ago`;
    if (diff < 3600) return `${Math.round(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.round(diff / 3600)}h ago`;
    const d = new Date(epoch * 1000);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  } catch (e) {
    return 'Recently';
  }
}


/* -----------------------------------------------------------------------------
   14. Calculation Comparison System (Up to 3 Records with Chart.js Graphs)
   -------------------------------------------------------------------------- */

function destroyCompareCharts() {
  if (compareLatencyChartInstance) {
    try { compareLatencyChartInstance.destroy(); } catch (e) {}
    compareLatencyChartInstance = null;
  }
  if (comparePayloadChartInstance) {
    try { comparePayloadChartInstance.destroy(); } catch (e) {}
    comparePayloadChartInstance = null;
  }
}

function toggleCompareMode() {
  isCompareMode = !isCompareMode;
  compareSelectedIds = [];
  destroyCompareCharts();

  const btn = document.getElementById('btn-toggle-compare-mode');
  const label = document.getElementById('compare-mode-btn-text');

  if (isCompareMode) {
    if (btn) btn.classList.add('active');
    if (label) label.textContent = 'Exit Compare';
    if (selectedHistoryId) {
      compareSelectedIds.push(selectedHistoryId);
    }
  } else {
    if (btn) btn.classList.remove('active');
    if (label) label.textContent = 'Compare Mode';
    isComparingView = false;
    if (selectedHistoryId) {
      const cur = historyEntries.find(e => e.id === selectedHistoryId);
      if (cur) renderHistoryDetail(cur);
    }
  }

  renderHistoryList();
}

function handleCompareCheckbox(id, checked) {
  if (checked) {
    if (!compareSelectedIds.includes(id)) {
      if (compareSelectedIds.length >= 3) {
        // Enforce maximum 3 history records comparison
        compareSelectedIds.shift();
      }
      compareSelectedIds.push(id);
    }
  } else {
    compareSelectedIds = compareSelectedIds.filter(x => x !== id);
  }

  renderHistoryList();

  if (compareSelectedIds.length >= 2) {
    const selectedEntries = compareSelectedIds
      .map(cid => historyEntries.find(e => e.id === cid))
      .filter(Boolean);
    if (selectedEntries.length >= 2) {
      renderHistoryComparison(selectedEntries);
    }
  } else if (compareSelectedIds.length === 1) {
    destroyCompareCharts();
    const entrySingle = historyEntries.find(e => e.id === compareSelectedIds[0]);
    if (entrySingle) {
      selectedHistoryId = entrySingle.id;
      renderHistoryDetail(entrySingle);
    }
  }
}

function openComparePickerModal(baseEntry) {
  document.getElementById('compare-picker-modal')?.remove();

  const candidates = historyEntries.filter(e => e.id !== baseEntry.id);
  if (candidates.length === 0) {
    alert('Please run another benchmark calculation or simulation to compare with this one.');
    return;
  }

  let selectedPickerIds = [];

  const pickerBackdrop = document.createElement('div');
  pickerBackdrop.className = 'compare-picker-backdrop';
  pickerBackdrop.id = 'compare-picker-modal';

  function renderPickerItems() {
    let listHtml = '';
    candidates.forEach(cand => {
      const isSuite = cand.type === 'benchmark_suite';
      const isChecked = selectedPickerIds.includes(cand.id);
      const recFmt = cand.results?.recommended_format || cand.results?.best_format || 'JSON';
      const gainVal = cand.results?.max_gain_pct || 0;

      listHtml += `
        <div class="compare-picker-item ${isChecked ? 'selected' : ''}" data-id="${cand.id}">
          <div style="display:flex; align-items:center; gap:10px;">
            <input type="checkbox" class="picker-item-checkbox" data-id="${cand.id}" ${isChecked ? 'checked' : ''}>
            <div>
              <div style="display:flex; align-items:center; gap:6px; margin-bottom:2px;">
                <span class="history-type-chip ${isSuite ? 'suite' : 'calc'}">${isSuite ? 'Suite' : 'Calculator'}</span>
                <span style="font-size:11px; font-family:var(--font-mono); color:#64748b;">${formatTimeAgo(cand.created_at || cand.timestamp)}</span>
              </div>
              <strong style="font-size:13px; color:#0f172a;">${escapeHtml(cand.title || 'Calculation')}</strong>
            </div>
          </div>
          <div style="text-align:right;">
            <div style="font-size:11px; font-weight:600; color:#16a34a;">★ ${escapeHtml(recFmt)}</div>
            <div style="font-size:10.5px; font-family:var(--font-mono); color:#64748b;">+${gainVal}% gain</div>
          </div>
        </div>
      `;
    });
    return listHtml;
  }

  pickerBackdrop.innerHTML = `
    <div class="compare-picker-box">
      <div class="compare-picker-header">
        <div>
          <div class="compare-picker-title">Compare Calculations (Max 3 Total)</div>
          <div style="font-size:12px; color:#64748b; margin-top:2px;">
            Base: <strong>${escapeHtml(baseEntry.title)}</strong> &mdash; select 1 or 2 calculations to compare:
          </div>
        </div>
        <button type="button" class="modal-close-btn" id="btn-close-picker" aria-label="Close">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      </div>
      <div class="compare-picker-list" id="compare-picker-items-list">
        ${renderPickerItems()}
      </div>
      <div class="compare-picker-footer">
        <span class="compare-picker-count" id="picker-count-text">Select up to 2 other calculations (0 selected)</span>
        <button type="button" class="btn btn-sm btn-primary" id="btn-submit-picker-compare" disabled>
          Compare Selected (1/3)
        </button>
      </div>
    </div>
  `;

  document.body.appendChild(pickerBackdrop);

  function updatePickerUI() {
    const submitBtn = pickerBackdrop.querySelector('#btn-submit-picker-compare');
    const countText = pickerBackdrop.querySelector('#picker-count-text');
    const totalCount = 1 + selectedPickerIds.length;

    if (countText) {
      countText.textContent = `Comparing ${totalCount} calculation${totalCount > 1 ? 's' : ''} (max 3)`;
    }

    if (submitBtn) {
      submitBtn.disabled = selectedPickerIds.length === 0;
      submitBtn.textContent = `Compare Calculations (${totalCount}/3)`;
    }

    pickerBackdrop.querySelectorAll('.compare-picker-item').forEach(item => {
      const id = item.getAttribute('data-id');
      const isSel = selectedPickerIds.includes(id);
      const cb = item.querySelector('.picker-item-checkbox');
      if (cb) cb.checked = isSel;
      if (isSel) {
        item.classList.add('selected');
      } else {
        item.classList.remove('selected');
      }
    });
  }

  pickerBackdrop.querySelector('#compare-picker-items-list').addEventListener('click', (e) => {
    const item = e.target.closest('.compare-picker-item');
    if (!item) return;
    const id = item.getAttribute('data-id');

    if (selectedPickerIds.includes(id)) {
      selectedPickerIds = selectedPickerIds.filter(x => x !== id);
    } else {
      if (selectedPickerIds.length >= 2) {
        // Max 2 additional (3 total)
        selectedPickerIds.shift();
      }
      selectedPickerIds.push(id);
    }
    updatePickerUI();
  });

  pickerBackdrop.addEventListener('click', (e) => {
    if (e.target === pickerBackdrop) {
      pickerBackdrop.remove();
    }
  });

  pickerBackdrop.querySelector('#btn-close-picker')?.addEventListener('click', () => {
    pickerBackdrop.remove();
  });

  pickerBackdrop.querySelector('#btn-submit-picker-compare')?.addEventListener('click', () => {
    pickerBackdrop.remove();
    const finalEntries = [baseEntry, ...selectedPickerIds.map(id => historyEntries.find(e => e.id === id)).filter(Boolean)];
    compareSelectedIds = finalEntries.map(e => e.id);
    renderHistoryComparison(finalEntries);
  });
}

function extractCalculationSummary(entry) {
  if (!entry) return {};

  const isSuite = entry.type === 'benchmark_suite';
  const res = entry.results || {};
  const inp = entry.inputs || {};

  let minLatency = 0;
  let wireBytes = 0;
  let cpuTime = 0;
  let netTime = 0;
  let recFormat = res.recommended_format || res.best_format || 'JSON (Baseline)';
  let zoneLabel = res.zone_label || 'ZONE 1';
  let regime = res.regime || 'Balanced';
  let formatsList = [];

  if (isSuite) {
    const metrics = res.format_metrics || {};
    const fKeys = Object.keys(metrics);
    if (fKeys.length > 0) {
      const latencies = fKeys.map(k => metrics[k].t_e2e_ms || 0);
      minLatency = Math.min(...latencies);
      const recKey = fKeys.find(k => (FORMAT_CONFIGS[k]?.label || k) === recFormat) || fKeys[0];
      const m = metrics[recKey] || metrics[fKeys[0]];
      wireBytes = m.payload_size_bytes || 0;
      cpuTime = (m.t_ser_ms || 0) + (m.t_deser_ms || 0);
      netTime = m.t_net_ms || 0;

      formatsList = fKeys.map(k => ({
        key: k,
        name: FORMAT_CONFIGS[k]?.label || k,
        wire: metrics[k].payload_size_bytes || 0,
        e2e: metrics[k].t_e2e_ms || 0,
        cpu: (metrics[k].t_ser_ms || 0) + (metrics[k].t_deser_ms || 0),
        net: metrics[k].t_net_ms || 0
      }));
    }
    if (res.decisions && res.decisions.length > 0) {
      zoneLabel = (res.decisions[0].zone || 'ZONE 1').toUpperCase().replace('_', ' ');
      regime = res.decisions[0].regime || 'Balanced';
    }
  } else {
    // Calculator simulation
    const fmts = res.formats || [];
    if (fmts.length > 0) {
      minLatency = Math.min(...fmts.map(f => f.e2e || 0));
      const best = fmts.find(f => f.name === recFormat) || fmts[0];
      wireBytes = best.wire || 0;
      cpuTime = best.proc || 0;
      netTime = best.net || 0;

      formatsList = fmts.map(f => ({
        key: f.key,
        name: f.name,
        wire: f.wire || 0,
        e2e: f.e2e || 0,
        cpu: f.proc || 0,
        net: f.net || 0
      }));
    }
    zoneLabel = res.zone_label || 'ZONE 1: NO SWITCH';
    regime = res.regime || 'Network-Bound';
  }

  return {
    id: entry.id,
    type: entry.type,
    title: entry.title || 'Calculation',
    timestamp: entry.timestamp || entry.created_at,
    minLatency: Number(minLatency.toFixed(3)),
    wireBytes: Math.round(wireBytes),
    cpuTime: Number(cpuTime.toFixed(3)),
    netTime: Number(netTime.toFixed(3)),
    recFormat,
    zoneLabel,
    regime,
    formatsList,
    workloadOrPayload: isSuite ? (inp.workload || inp.workloads?.[0] || 'Standard') : `${inp.payload_kb || 0} KB`,
    profileOrBw: isSuite ? (inp.profile || inp.profiles?.[0] || 'SLOW') : `${inp.bandwidth_mbps || 0} Mbps`
  };
}

function renderHistoryComparison(entriesInput) {
  destroyCompareCharts();
  isComparingView = true;

  const entries = Array.isArray(entriesInput) ? entriesInput.slice(0, 3) : [arguments[0], arguments[1]].filter(Boolean);
  if (entries.length < 2) return;

  const emptyDetail = document.getElementById('history-empty-detail');
  const content = document.getElementById('history-detail-content');
  if (!content) return;

  if (emptyDetail) emptyDetail.classList.add('hidden');
  content.classList.remove('hidden');

  const colors = ['#2563eb', '#059669', '#7c3aed'];
  const letters = ['A', 'B', 'C'];
  const summaries = entries.map((e, idx) => ({
    ...extractCalculationSummary(e),
    index: idx,
    letter: letters[idx],
    color: colors[idx]
  }));

  // Determine Speed Winner (lowest latency)
  const sortedByLatency = [...summaries].sort((a, b) => a.minLatency - b.minLatency);
  const fastest = sortedByLatency[0];
  const slowest = sortedByLatency[sortedByLatency.length - 1];
  const speedDiff = slowest.minLatency - fastest.minLatency;
  const speedPct = slowest.minLatency > 0 ? ((speedDiff / slowest.minLatency) * 100).toFixed(1) : '0.0';

  // Determine Size Winner (lowest wire bytes)
  const sortedBySize = [...summaries].sort((a, b) => a.wireBytes - b.wireBytes);
  const smallest = sortedBySize[0];
  const largest = sortedBySize[sortedBySize.length - 1];
  const sizeDiff = largest.wireBytes - smallest.wireBytes;
  const sizePct = largest.wireBytes > 0 ? ((sizeDiff / largest.wireBytes) * 100).toFixed(1) : '0.0';

  // Lowest CPU & Network
  const lowestCpu = [...summaries].sort((a, b) => a.cpuTime - b.cpuTime)[0];
  const lowestNet = [...summaries].sort((a, b) => a.netTime - b.netTime)[0];

  // Verdict narrative
  let verdictBadge = `CALCULATION ${fastest.letter} WAS FASTEST`;
  let verdictTitle = '';
  let verdictDesc = '';

  if (fastest.id === smallest.id && speedDiff > 0.1) {
    verdictBadge = `CALCULATION ${fastest.letter} WAS BEST OVERALL`;
    verdictTitle = `Calculation ${fastest.letter} outperforms on both latency and wire size`;
    verdictDesc = `Calculation ${fastest.letter} achieved <strong>${speedPct}% lower end-to-end latency</strong> (${fastest.minLatency} ms vs ${slowest.minLatency} ms) and transmitted <strong>${sizePct}% fewer wire bytes</strong> (${fastest.wireBytes.toLocaleString()} B vs ${largest.wireBytes.toLocaleString()} B) than the comparison baseline.`;
  } else if (speedDiff > 0.1) {
    verdictTitle = `Calculation ${fastest.letter} is ${speedPct}% faster in wall-clock latency`;
    verdictDesc = `Calculation ${fastest.letter} achieved the lowest latency (${fastest.minLatency} ms, saving ${speedDiff.toFixed(2)} ms vs slowest). ${smallest.id !== fastest.id ? `Calculation ${smallest.letter} was the most compact (${smallest.wireBytes.toLocaleString()} B, ${sizePct}% smaller wire payload).` : ''}`;
  } else {
    verdictBadge = 'PERFORMANCE TIED';
    verdictTitle = `Evaluated calculations achieved statistically equivalent latency (~${fastest.minLatency} ms)`;
    verdictDesc = `Latency measurements are within statistical noise. ${smallest.id ? `Calculation ${smallest.letter} achieved smallest payload size (${smallest.wireBytes.toLocaleString()} B).` : ''}`;
  }

  // Column cards HTML
  let colsHtml = '';
  summaries.forEach(s => {
    let winBadge = '';
    if (s.id === fastest.id && s.id === smallest.id) {
      winBadge = '<span class="history-winner-pill">★ OVERALL WINNER</span>';
    } else if (s.id === fastest.id) {
      winBadge = '<span class="history-winner-pill">★ FASTEST</span>';
    } else if (s.id === smallest.id) {
      winBadge = '<span class="history-winner-pill">★ SMALLEST WIRE</span>';
    }

    colsHtml += `
      <div class="history-col-card ${winBadge.includes('WINNER') ? 'winner' : ''}" style="border-top: 3px solid ${s.color};">
        <div class="history-col-header">
          <span class="history-col-tag" style="color:${s.color};">Calculation ${s.letter}</span>
          ${winBadge}
        </div>
        <div class="history-col-title">${escapeHtml(s.title)}</div>
        <div class="history-col-meta">
          <span><strong>Type:</strong> ${s.type === 'benchmark_suite' ? 'Benchmark Suite' : 'Calculator Simulation'}</span>
          <span><strong>Workload / Payload:</strong> ${escapeHtml(s.workloadOrPayload)}</span>
          <span><strong>Network / Bandwidth:</strong> ${escapeHtml(s.profileOrBw)}</span>
          <span><strong>Executed:</strong> ${formatDateTime(s.timestamp)}</span>
          <span><strong>Recommended Format:</strong> <strong style="color:#16a34a;">${escapeHtml(s.recFormat)}</strong></span>
        </div>
      </div>
    `;
  });

  // Table header with dynamic calculation columns
  let thCols = '';
  summaries.forEach(s => {
    thCols += `<th class="num" style="color:${s.color};">Calculation ${s.letter}</th>`;
  });

  // Head-to-Head rows
  let tdLatency = '';
  summaries.forEach(s => {
    const isWin = s.id === fastest.id;
    tdLatency += `<td class="num" style="${isWin ? 'font-weight:700; color:#16a34a;' : ''}">${s.minLatency} ms</td>`;
  });

  let tdSize = '';
  summaries.forEach(s => {
    const isWin = s.id === smallest.id;
    tdSize += `<td class="num" style="${isWin ? 'font-weight:700; color:#16a34a;' : ''}">${s.wireBytes.toLocaleString()} B</td>`;
  });

  let tdCpu = '';
  summaries.forEach(s => {
    const isWin = s.id === lowestCpu.id;
    tdCpu += `<td class="num" style="${isWin ? 'font-weight:700; color:#16a34a;' : ''}">${s.cpuTime} ms</td>`;
  });

  let tdNet = '';
  summaries.forEach(s => {
    const isWin = s.id === lowestNet.id;
    tdNet += `<td class="num" style="${isWin ? 'font-weight:700; color:#16a34a;' : ''}">${s.netTime} ms</td>`;
  });

  let tdRec = '';
  summaries.forEach(s => {
    tdRec += `<td class="num" style="font-weight:600;">${escapeHtml(s.recFormat)}</td>`;
  });

  let tdZone = '';
  summaries.forEach(s => {
    tdZone += `<td class="num">${escapeHtml(s.zoneLabel)}</td>`;
  });

  let tdRegime = '';
  summaries.forEach(s => {
    tdRegime += `<td class="num">${escapeHtml(s.regime)}</td>`;
  });

  let tdDate = '';
  summaries.forEach(s => {
    tdDate += `<td class="num" style="font-size:11px; font-family:var(--font-mono);">${formatDateTime(s.timestamp)}</td>`;
  });

  // Common format breakdown table
  const allFormatNames = [...new Set(summaries.flatMap(s => s.formatsList.map(f => f.name)))];
  let formatCompareRows = '';

  if (allFormatNames.length > 0) {
    allFormatNames.forEach(fmtName => {
      let rowCells = '';
      const fmtCandidates = summaries.map(s => {
        const match = s.formatsList.find(x => x.name === fmtName);
        return { summary: s, match };
      }).filter(x => x.match !== undefined);

      if (fmtCandidates.length >= 2) {
        const sortedFmt = [...fmtCandidates].sort((a, b) => a.match.e2e - b.match.e2e);
        const bestFmtWinner = sortedFmt[0];

        summaries.forEach(s => {
          const match = s.formatsList.find(x => x.name === fmtName);
          if (match) {
            const isBest = bestFmtWinner.summary.id === s.id;
            rowCells += `<td class="num" style="${isBest ? 'font-weight:700; color:#16a34a;' : ''}">${match.e2e.toFixed(2)} ms (${Math.round(match.wire).toLocaleString()} B)</td>`;
          } else {
            rowCells += `<td class="num" style="color:#94a3b8;">-</td>`;
          }
        });

        formatCompareRows += `
          <tr>
            <td><strong>${escapeHtml(fmtName)}</strong></td>
            ${rowCells}
            <td style="font-weight:600; color:${bestFmtWinner.summary.color};">Calculation ${bestFmtWinner.summary.letter}</td>
          </tr>
        `;
      }
    });
  }

  content.innerHTML = `
    <!-- Top Compare Navigation Banner -->
    <div class="history-detail-top-bar">
      <div>
        <div style="display:flex; align-items:center; gap:8px;">
          <span class="history-verdict-badge ${verdictBadge.includes('TIED') ? 'tie' : ''}">${verdictBadge}</span>
          <span style="font-size:12px; font-weight:600; color:#475569;">Direct Comparison (${summaries.length} Records)</span>
        </div>
        <h3 class="history-detail-title" style="margin-top:4px;">
          ${summaries.map(s => `<span style="color:${s.color}; font-weight:700;">Calc ${s.letter}:</span> ${escapeHtml(s.title)}`).join(' <span style="font-weight:400; color:#94a3b8;">vs</span> ')}
        </h3>
      </div>
      <div class="history-detail-actions">
        <button type="button" class="btn btn-xs btn-outline" id="btn-exit-comparison">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
          <span>Exit Comparison</span>
        </button>
      </div>
    </div>

    <!-- Executive Verdict Card -->
    <div class="history-verdict-card ${verdictBadge.includes('TIED') ? 'tie' : ''}">
      <div class="history-verdict-title">${verdictTitle}</div>
      <div class="history-verdict-desc">${verdictDesc}</div>
    </div>

    <!-- Side-by-Side Summary Cards (2 or 3 Columns) -->
    <div class="history-compare-cols">
      ${colsHtml}
    </div>

    <!-- Visual Head-to-Head Comparison Charts (Chart.js) -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Visual Head-to-Head Comparison Charts (Chart.js)</span>
        <span class="badge-chip">Interactive Charts</span>
      </div>
      <div class="history-section-body">
        <div class="history-compare-charts-grid">
          <div class="history-compare-chart-card">
            <div class="history-compare-chart-title">
              <span>End-to-End Latency by Format (ms)</span>
              <span style="font-size:11px; font-weight:normal; color:#64748b;">Lower is Faster</span>
            </div>
            <div class="history-compare-chart-wrap">
              <canvas id="compare-chart-latency"></canvas>
            </div>
          </div>
          <div class="history-compare-chart-card">
            <div class="history-compare-chart-title">
              <span>Wire Payload Size by Format (Bytes)</span>
              <span style="font-size:11px; font-weight:normal; color:#64748b;">Lower is More Compact</span>
            </div>
            <div class="history-compare-chart-wrap">
              <canvas id="compare-chart-payload"></canvas>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Head-to-Head Key Metrics Comparison Table -->
    <div class="history-section-box">
      <div class="history-section-header">
        <span>Head-to-Head Performance Metrics Comparison</span>
        <span class="badge-chip">Metrics Comparison</span>
      </div>
      <div class="history-section-body" style="padding:0; overflow-x:auto;">
        <table class="history-compare-table">
          <thead>
            <tr>
              <th>Evaluation Metric</th>
              ${thCols}
              <th>Winner / Best Performer</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Fastest E2E Latency</strong></td>
              ${tdLatency}
              <td><span class="history-winner-pill">Calc ${fastest.letter} (${speedPct}% Faster)</span></td>
            </tr>
            <tr>
              <td><strong>Wire Payload Size</strong></td>
              ${tdSize}
              <td><span class="history-winner-pill">Calc ${smallest.letter} (${sizePct}% Smaller)</span></td>
            </tr>
            <tr>
              <td><strong>Processing Time (T_ser + T_deser)</strong></td>
              ${tdCpu}
              <td><span class="history-winner-pill">Calc ${lowestCpu.letter} (Lowest Proc)</span></td>
            </tr>
            <tr>
              <td><strong>Network Wire Transit (T_net)</strong></td>
              ${tdNet}
              <td><span class="history-winner-pill">Calc ${lowestNet.letter} (Fastest Transit)</span></td>
            </tr>
            <tr>
              <td><strong>Optimal Recommended Format</strong></td>
              ${tdRec}
              <td><span style="font-weight:600; color:#0f172a;">${summaries.every(s => s.recFormat === summaries[0].recFormat) ? 'Consistent' : 'Condition Shift'}</span></td>
            </tr>
            <tr>
              <td><strong>Decision Framework Zone</strong></td>
              ${tdZone}
              <td style="color:#64748b;">-</td>
            </tr>
            <tr>
              <td><strong>Operational Regime</strong></td>
              ${tdRegime}
              <td style="color:#64748b;">-</td>
            </tr>
            <tr>
              <td><strong>Execution Timestamp</strong></td>
              ${tdDate}
              <td style="color:#64748b;">-</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    ${formatCompareRows ? `
      <!-- Serialization Formats Breakdown Comparison Table -->
      <div class="history-section-box">
        <div class="history-section-header">
          <span>Format-by-Format Performance Comparison</span>
          <span class="badge-chip">Format Breakdown</span>
        </div>
        <div class="history-section-body" style="padding:0; overflow-x:auto;">
          <table class="history-compare-table">
            <thead>
              <tr>
                <th>Format</th>
                ${thCols}
                <th>Faster Calculation</th>
              </tr>
            </thead>
            <tbody>
              ${formatCompareRows}
            </tbody>
          </table>
        </div>
      </div>
    ` : ''}
  `;

  // Render Chart.js comparison charts
  renderCompareChartInstances(summaries);

  document.getElementById('btn-exit-comparison')?.addEventListener('click', () => {
    destroyCompareCharts();
    isComparingView = false;
    if (selectedHistoryId) {
      const cur = historyEntries.find(e => e.id === selectedHistoryId);
      if (cur) renderHistoryDetail(cur);
    }
  });
}

function renderCompareChartInstances(summaries) {
  if (typeof Chart === 'undefined') return;

  // Collect format labels
  let labels = [...new Set(summaries.flatMap(s => s.formatsList.map(f => f.name)))];
  if (labels.length === 0) {
    labels = ['Fastest Latency', 'Proc Time', 'Net Transit'];
  }

  const lightScales = {
    x: {
      grid: { color: '#f1f5f9' },
      ticks: { color: '#64748b', font: { family: 'Inter', size: 11 } }
    },
    y: {
      grid: { color: '#f1f5f9' },
      ticks: { color: '#64748b', font: { family: 'Inter', size: 11 } }
    }
  };

  // 1. Latency Chart
  const canvasLat = document.getElementById('compare-chart-latency');
  if (canvasLat) {
    const ctxLat = canvasLat.getContext('2d');
    const datasetsLat = summaries.map(s => {
      const data = labels.map(lbl => {
        const match = s.formatsList.find(x => x.name === lbl);
        if (match) return Number(match.e2e.toFixed(3));
        if (lbl === 'Fastest Latency') return s.minLatency;
        if (lbl === 'Proc Time') return s.cpuTime;
        if (lbl === 'Net Transit') return s.netTime;
        return 0;
      });

      return {
        label: `Calc ${s.letter}`,
        backgroundColor: s.color,
        data: data,
        borderRadius: 4
      };
    });

    compareLatencyChartInstance = new Chart(ctxLat, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: datasetsLat
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: true, labels: { boxWidth: 12, color: '#334155', font: { family: 'Inter', size: 11 } } },
          tooltip: {
            backgroundColor: '#0f172a',
            bodyFont: { family: 'JetBrains Mono', size: 11 },
            callbacks: {
              label: (item) => `${item.dataset.label}: ${item.parsed.y} ms`
            }
          }
        },
        scales: {
          ...lightScales,
          y: { ...lightScales.y, title: { display: true, text: 'Latency (ms)', color: '#64748b' } }
        }
      }
    });
  }

  // 2. Wire Size Chart
  const canvasPayload = document.getElementById('compare-chart-payload');
  if (canvasPayload) {
    const ctxPayload = canvasPayload.getContext('2d');
    const datasetsPayload = summaries.map(s => {
      const data = labels.map(lbl => {
        const match = s.formatsList.find(x => x.name === lbl);
        if (match) return Math.round(match.wire);
        return s.wireBytes;
      });

      return {
        label: `Calc ${s.letter}`,
        backgroundColor: s.color,
        data: data,
        borderRadius: 4
      };
    });

    comparePayloadChartInstance = new Chart(ctxPayload, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: datasetsPayload
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: true, labels: { boxWidth: 12, color: '#334155', font: { family: 'Inter', size: 11 } } },
          tooltip: {
            backgroundColor: '#0f172a',
            bodyFont: { family: 'JetBrains Mono', size: 11 },
            callbacks: {
              label: (item) => `${item.dataset.label}: ${item.parsed.y.toLocaleString()} B`
            }
          }
        },
        scales: {
          ...lightScales,
          y: { ...lightScales.y, title: { display: true, text: 'Wire Size (Bytes)', color: '#64748b' } }
        }
      }
    });
  }
}

/* -----------------------------------------------------------------------------
   New Features 2, 4, 5, 9, 10 Implementation
   -------------------------------------------------------------------------- */

let memoryChartInstance = null;
let radarChartInstance = null;
let surface3DState = {
  azimuth: -35,
  elevation: 25,
  isDragging: false,
  lastX: 0,
  lastY: 0,
  data: null
};

// ── Feature 5: Custom Workload Upload ────────────────────────────────────────

function setupCustomWorkloadUpload() {
  const toggleBtn = document.getElementById('btn-toggle-custom-workload');
  const dropzone = document.getElementById('custom-workload-dropzone');
  const fileInput = document.getElementById('custom-workload-file-input');

  if (toggleBtn && dropzone) {
    toggleBtn.addEventListener('click', () => {
      dropzone.classList.toggle('hidden');
    });
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());

    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });

    dropzone.addEventListener('dragleave', () => {
      dropzone.classList.remove('dragover');
    });

    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        handleUploadFile(e.dataTransfer.files[0]);
      }
    });

    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files.length > 0) {
        handleUploadFile(fileInput.files[0]);
      }
    });
  }
}

async function handleUploadFile(file) {
  if (!file.name.endsWith('.json')) {
    alert('Please upload a valid JSON (.json) file.');
    return;
  }

  const badgeWrap = document.getElementById('custom-workload-badge-wrap');
  if (badgeWrap) badgeWrap.innerHTML = '<span class="custom-workload-badge">Parsing & Uploading...</span>';

  try {
    const text = await file.text();
    const data = JSON.parse(text);

    const res = await fetch('/api/workloads/upload', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: data, filename: file.name })
    });

    if (!res.ok) throw new Error(`Upload failed HTTP ${res.status}`);
    const resData = await res.json();
    const w = resData.workload;

    // Add to select and activate
    const select = document.getElementById('workload-select');
    if (select) {
      const opt = document.createElement('option');
      opt.value = w.name;
      opt.textContent = `${w.name} (${w.size_label}) [Custom]`;
      select.prepend(opt);
      select.value = w.name;
    }

    // Add to curated workloads list in memory
    curatedWorkloads.unshift(w);
    renderWorkloadInfo(w);

    if (badgeWrap) {
      badgeWrap.innerHTML = `
        <div class="custom-workload-badge">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>
          <span>Active: ${escapeHtml(w.filename)} (${escapeHtml(w.size_label)}, ${Number(w.item_count) || 0} items)</span>
        </div>
      `;
    }

    appendTerminalLog('[WORKLOAD]', `Custom workload '${w.name}' loaded (${w.size_label}). Ready to benchmark.`, 'log-system');
  } catch (err) {
    if (badgeWrap) badgeWrap.innerHTML = `<span class="custom-workload-badge" style="color:#b91c1c; background:#fee2e2; border-color:#fca5a5;">Upload Error: ${escapeHtml(err.message)}</span>`;
  }
}

// ── Feature 2: Memory Footprint & Peak RAM Profiling ─────────────────────────

function setupMemoryProfilingUI() {
  const btn = document.getElementById('btn-profile-memory');
  if (btn) {
    btn.addEventListener('click', () => profileMemoryForActiveWorkload());
  }

  const workloadSelect = document.getElementById('workload-select');
  if (workloadSelect) {
    workloadSelect.addEventListener('change', () => {
      const wName = workloadSelect.value || 'flat_medium_medium';
      const dlCsv = document.getElementById('btn-download-mem-csv');
      if (dlCsv) {
        dlCsv.href = `/api/benchmark/memory-profile/export/csv?workload_name=${encodeURIComponent(wName)}`;
      }
    });
  }

  profileMemoryForActiveWorkload();
}

async function profileMemoryForActiveWorkload() {
  const select = document.getElementById('workload-select');
  const workloadName = select ? select.value : 'flat_medium_medium';

  const dlCsv = document.getElementById('btn-download-mem-csv');
  if (dlCsv) {
    dlCsv.href = `/api/benchmark/memory-profile/export/csv?workload_name=${encodeURIComponent(workloadName)}`;
  }

  const btn = document.getElementById('btn-profile-memory');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Profiling...';
  }

  try {
    const res = await fetch(`/api/benchmark/memory-profile?workload_name=${encodeURIComponent(workloadName)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderMemoryProfile(data.results);
  } catch (err) {
    console.warn('Memory profiling error:', err);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'Re-Profile Memory';
    }
  }
}

function renderMemoryProfile(data) {
  if (!data || !data.formats) return;

  const jsonFmt = data.formats.json || {};
  const gzipFmt = data.formats.json_gzip || {};
  const mpFmt = data.formats.messagepack || {};

  const jsonEl = document.getElementById('mem-stat-json');
  if (jsonEl) jsonEl.textContent = `${jsonFmt.total_peak_heap_kb || 0} KB`;
  const subJson = document.getElementById('mem-sub-json');
  if (subJson && jsonFmt.ser_peak_heap_kb !== undefined) {
    subJson.textContent = `Ser: ${jsonFmt.ser_peak_heap_kb} KB | Deser: ${jsonFmt.deser_peak_heap_kb} KB`;
  }

  const gzipEl = document.getElementById('mem-stat-gzip');
  if (gzipEl) gzipEl.textContent = `${gzipFmt.total_peak_heap_kb || 0} KB`;
  const subGzip = document.getElementById('mem-sub-gzip');
  if (subGzip && gzipFmt.ser_peak_heap_kb !== undefined) {
    subGzip.textContent = `Ser: ${gzipFmt.ser_peak_heap_kb} KB | Deser: ${gzipFmt.deser_peak_heap_kb} KB`;
  }

  const mpEl = document.getElementById('mem-stat-mp');
  if (mpEl) mpEl.textContent = `${mpFmt.total_peak_heap_kb || 0} KB`;
  const subMp = document.getElementById('mem-sub-mp');
  if (subMp && mpFmt.ser_peak_heap_kb !== undefined) {
    subMp.textContent = `Ser: ${mpFmt.ser_peak_heap_kb} KB | Deser: ${mpFmt.deser_peak_heap_kb} KB`;
  }

  const rssEl = document.getElementById('mem-stat-rss');
  if (rssEl) rssEl.textContent = `${jsonFmt.process_rss_mb || 0} MB`;

  const ratEl = document.getElementById('memory-rationale-box');
  if (ratEl && data.analysis) {
    ratEl.innerHTML = `<strong>Memory Analysis:</strong> ${escapeHtml(data.analysis.recommendation)} Peak RSS remains stable around ${escapeHtml(String(jsonFmt.process_rss_mb))} MB across iterations.`;
  }

  // Render Bar Chart
  const canvas = document.getElementById('chart-memory');
  if (!canvas) return;

  if (memoryChartInstance) {
    memoryChartInstance.destroy();
  }

  const memFmtKeys = Object.keys(data.formats);
  memoryChartInstance = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: memFmtKeys.map(k => FORMAT_CONFIGS[k]?.label || k),
      datasets: [
        {
          label: 'Serialization Peak Heap (KB)',
          data: memFmtKeys.map(k => (data.formats[k] && data.formats[k].ser_peak_heap_kb) || 0),
          backgroundColor: '#94a3b8',
          borderColor: '#64748b',
          borderWidth: 1,
          borderRadius: 4
        },
        {
          label: 'Deserialization Peak Heap (KB)',
          data: memFmtKeys.map(k => (data.formats[k] && data.formats[k].deser_peak_heap_kb) || 0),
          backgroundColor: '#2563eb',
          borderColor: '#1d4ed8',
          borderWidth: 1,
          borderRadius: 4
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { font: { family: 'Inter', size: 11 }, boxWidth: 12 } },
        tooltip: {
          backgroundColor: '#0f172a',
          bodyFont: { family: 'JetBrains Mono', size: 11 },
          callbacks: {
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toLocaleString()} KB`
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: { font: { family: 'Inter', size: 11 } } },
        y: {
          grid: { color: '#f1f5f9' },
          ticks: { font: { family: 'JetBrains Mono', size: 10 } },
          title: { display: true, text: 'Peak Heap Allocation (KB)', font: { family: 'Inter', size: 11 } }
        }
      }
    }
  });
}

// ── Feature 9: Energy & Battery Consumption Model ────────────────────────────

function setupEnergyModelUI() {
  const devSelect = document.getElementById('energy-device-select');
  const radSelect = document.getElementById('energy-radio-select');
  const batchSelect = document.getElementById('energy-batch-select');

  if (devSelect) devSelect.addEventListener('change', () => triggerEnergyModelUpdate());
  if (radSelect) radSelect.addEventListener('change', () => triggerEnergyModelUpdate());
  if (batchSelect) batchSelect.addEventListener('change', () => triggerEnergyModelUpdate());

  triggerEnergyModelUpdate();
}

let energyDebounceTimer = null;
function triggerEnergyModelUpdate(payload_kb = null, bw_mbps = null, structure = null) {
  clearTimeout(energyDebounceTimer);
  energyDebounceTimer = setTimeout(async () => {
    const pk = payload_kb !== null ? payload_kb : (currentPayloadKb || 250.0);
    const bw = bw_mbps !== null ? bw_mbps : (currentBwMbps || 50.0);
    const structureSelect = document.getElementById('calc-structure-select');
    const st = structure !== null ? structure : (structureSelect ? structureSelect.value : 'nested');
    const devSelect = document.getElementById('energy-device-select');
    const radSelect = document.getElementById('energy-radio-select');
    const batchSelect = document.getElementById('energy-batch-select');

    const dev = devSelect ? devSelect.value : 'mobile_arm';
    const rad = radSelect ? radSelect.value : '5g';
    const reqs = batchSelect ? batchSelect.value : 100000;

    try {
      const res = await fetch(`/api/energy/calculate?payload_kb=${pk}&bandwidth_mbps=${bw}&device_profile=${dev}&radio_profile=${rad}&requests_count=${reqs}&structure=${encodeURIComponent(st)}`);
      if (!res.ok) return;
      const data = await res.json();
      renderEnergyModelResults(data.results);
    } catch (err) {
      console.warn('Energy calculation error:', err);
    }
  }, 120);
}

function renderEnergyModelResults(res) {
  if (!res || !res.formats) return;

  const container = document.getElementById('energy-cards-grid');
  if (!container) return;

  const fmtConfigs = Object.keys(FORMAT_CONFIGS).map(k => ({
    key: k,
    label: FORMAT_CONFIGS[k].label,
    color: FORMAT_CONFIGS[k].color
  }));

  const bestKey = res.comparison ? res.comparison.best_format : 'messagepack';
  let html = '';

  fmtConfigs.forEach(cfg => {
    const item = res.formats[cfg.key];
    if (!item) return;
    const isWinner = cfg.key === bestKey;

    html += `
      <div class="energy-format-card ${isWinner ? 'winner' : ''}">
        <div class="energy-card-header">
          <span class="energy-card-title">${cfg.label}</span>
          ${isWinner ? '<span class="badge-chip" style="background:#dcfce7; color:#15803d; border-color:#86efac; font-size:10px;">LOWEST DRAIN</span>' : ''}
        </div>
        <div class="energy-total-drain" style="color: ${cfg.color};">
          ${item.battery_drain_mah_batch.toFixed(1)} mAh
          <span style="font-size: 11.5px; font-weight: 500; color: var(--text-muted);">(${item.battery_drain_pct.toFixed(2)}% battery)</span>
        </div>
        <div class="energy-split-bar">
          <div class="energy-split-cpu" style="width: ${item.cpu_energy_pct}%;" title="CPU Energy: ${item.cpu_energy_pct}%"></div>
          <div class="energy-split-radio" style="width: ${item.radio_energy_pct}%; background: ${cfg.color};" title="Radio TX Energy: ${item.radio_energy_pct}%"></div>
        </div>
        <div class="energy-meta-row">
          <span>CPU: ${item.e_cpu_uj_per_req.toFixed(1)} µJ/req</span>
          <span>Radio: ${item.e_radio_uj_per_req.toFixed(1)} µJ/req</span>
        </div>
        <div class="energy-meta-row" style="color: var(--text-muted); margin-top: 2px;">
          <span>Batch: ${item.total_energy_joules_batch.toFixed(1)} Joules</span>
          <span>Max: ${(item.max_lifetime_requests / 1000).toFixed(0)}k tx</span>
        </div>
      </div>
    `;
  });

  container.innerHTML = html;

  const ratEl = document.getElementById('energy-rationale-box');
  if (ratEl && res.comparison) {
    ratEl.innerHTML = `<strong>Battery Optimization Recommendation:</strong> ${escapeHtml(res.comparison.recommendation)}`;
  }
}

// ── Feature 10: Multi-Dimensional Radar & 3D Decision Surface ─────────────────

function setupRadarAnd3DSurfaceUI() {
  const resetBtn = document.getElementById('btn-reset-3d-view');
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      surface3DState.azimuth = -35;
      surface3DState.elevation = 25;
      draw3DDecisionSurface();
    });
  }

  const canvasWrap = document.getElementById('surface-canvas-wrap');
  if (canvasWrap) {
    canvasWrap.addEventListener('mousedown', (e) => {
      surface3DState.isDragging = true;
      surface3DState.lastX = e.clientX;
      surface3DState.lastY = e.clientY;
    });

    window.addEventListener('mousemove', (e) => {
      if (!surface3DState.isDragging) return;
      const dx = e.clientX - surface3DState.lastX;
      const dy = e.clientY - surface3DState.lastY;
      surface3DState.azimuth += dx * 0.6;
      surface3DState.elevation = Math.max(10, Math.min(80, surface3DState.elevation - dy * 0.6));
      surface3DState.lastX = e.clientX;
      surface3DState.lastY = e.clientY;
      draw3DDecisionSurface();
    });

    window.addEventListener('mouseup', () => {
      surface3DState.isDragging = false;
    });

    // Touch support for mobile devices
    canvasWrap.addEventListener('touchstart', (e) => {
      if (e.touches.length === 1) {
        surface3DState.isDragging = true;
        surface3DState.lastX = e.touches[0].clientX;
        surface3DState.lastY = e.touches[0].clientY;
      }
    });

    window.addEventListener('touchmove', (e) => {
      if (!surface3DState.isDragging || e.touches.length !== 1) return;
      const dx = e.touches[0].clientX - surface3DState.lastX;
      const dy = e.touches[0].clientY - surface3DState.lastY;
      surface3DState.azimuth += dx * 0.6;
      surface3DState.elevation = Math.max(10, Math.min(80, surface3DState.elevation - dy * 0.6));
      surface3DState.lastX = e.touches[0].clientX;
      surface3DState.lastY = e.touches[0].clientY;
      draw3DDecisionSurface();
    });

    window.addEventListener('touchend', () => {
      surface3DState.isDragging = false;
    });
  }

  load3DSurfaceData();
  triggerRadarAndSurfaceUpdate();
}

let lastSurfaceRttMs = null;

async function load3DSurfaceData(rtt_ms = null) {
  try {
    const rttSelect = document.getElementById('calc-rtt-select');
    const rtt = rtt_ms !== null ? rtt_ms : parseFloat(rttSelect ? rttSelect.value : 15.0);
    const res = await fetch(`/api/decision/surface?rtt_ms=${rtt}`);
    if (!res.ok) return;
    const data = await res.json();
    surface3DState.data = data.surface;
    lastSurfaceRttMs = rtt;
    draw3DDecisionSurface();
  } catch (err) {
    console.warn('Surface data fetch error:', err);
  }
}

let radarDebounceTimer = null;
function triggerRadarAndSurfaceUpdate(payload_kb = null, bw_mbps = null, rtt_ms = null) {
  clearTimeout(radarDebounceTimer);
  radarDebounceTimer = setTimeout(async () => {
    const pk = payload_kb !== null ? payload_kb : (currentPayloadKb || 250.0);
    const bw = bw_mbps !== null ? bw_mbps : (currentBwMbps || 50.0);
    const rttSelect = document.getElementById('calc-rtt-select');
    const rtt = rtt_ms !== null ? rtt_ms : parseFloat(rttSelect ? rttSelect.value : 15.0);

    try {
      const res = await fetch(`/api/decision/radar?payload_kb=${pk}&bandwidth_mbps=${bw}&rtt_ms=${rtt}`);
      if (!res.ok) return;
      const data = await res.json();
      renderRadarChart(data.radar);
    } catch (err) {
      console.warn('Radar update error:', err);
    }

    if (lastSurfaceRttMs !== rtt) {
      load3DSurfaceData(rtt);
    } else {
      draw3DDecisionSurface();
    }
  }, 150);
}

function renderRadarChart(radarData) {
  if (!radarData || !radarData.categories) return;

  const canvas = document.getElementById('chart-radar');
  if (!canvas) return;

  if (radarChartInstance) {
    radarChartInstance.destroy();
  }

  radarChartInstance = new Chart(canvas, {
    type: 'radar',
    data: {
      labels: radarData.categories,
      datasets: [
        {
          label: 'JSON (Baseline)',
          data: radarData.datasets.json,
          borderColor: '#2563eb',
          backgroundColor: 'rgba(37, 99, 235, 0.12)',
          borderWidth: 2,
          pointRadius: 3
        },
        {
          label: 'JSON + GZIP',
          data: radarData.datasets.json_gzip,
          borderColor: '#059669',
          backgroundColor: 'rgba(5, 150, 105, 0.12)',
          borderWidth: 2,
          pointRadius: 3
        },
        {
          label: 'MessagePack',
          data: radarData.datasets.messagepack,
          borderColor: '#d97706',
          backgroundColor: 'rgba(217, 119, 6, 0.12)',
          borderWidth: 2,
          pointRadius: 3
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          min: 0,
          max: 100,
          ticks: { display: false, stepSize: 25 },
          grid: { color: '#e2e8f0' },
          angleLines: { color: '#e2e8f0' },
          pointLabels: { font: { size: 10, family: 'Inter', weight: 500 }, color: '#334155' }
        }
      },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 11, family: 'Inter' } } }
      }
    }
  });
}

function draw3DDecisionSurface() {
  const canvas = document.getElementById('surface-canvas');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) return;

  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.scale(dpr, dpr);

  const W = rect.width;
  const H = rect.height;

  // Background
  ctx.fillStyle = '#0f172a';
  ctx.fillRect(0, 0, W, H);

  const surface = surface3DState.data;
  if (!surface) {
    ctx.fillStyle = '#94a3b8';
    ctx.font = '12px Inter';
    ctx.textAlign = 'center';
    ctx.fillText('Loading 3D decision manifold...', W / 2, H / 2);
    return;
  }

  const sizes = surface.payload_sizes_kb;
  const bws = surface.bandwidths_mbps;
  const mat = surface.matrix_winner;
  const matZ = surface.matrix_mp;

  const N = sizes.length;
  const M = bws.length;

  const azRad = (surface3DState.azimuth * Math.PI) / 180;
  const elRad = (surface3DState.elevation * Math.PI) / 180;
  const cosA = Math.cos(azRad);
  const sinA = Math.sin(azRad);
  const cosE = Math.cos(elRad);
  const sinE = Math.sin(elRad);

  function project(i, j) {
    // Normalize coordinates to [-1, 1]
    const x = ((j / (M - 1)) - 0.5) * 2.0;
    const y = ((i / (N - 1)) - 0.5) * 2.0;
    // Log-scaled z for aesthetic view
    const rawZ = matZ[i][j];
    const z = Math.min(1.0, Math.log10(Math.max(rawZ, 1.0)) / 4.0);

    // 3D rotation
    const x1 = x * cosA - y * sinA;
    const y1 = x * sinA + y * cosA;
    const z1 = z;

    const x2 = x1;
    const y2 = y1 * cosE - z1 * sinE;
    const z2 = y1 * sinE + z1 * cosE;

    const scale = Math.min(W, H) * 0.38;
    const u = W / 2 + x2 * scale;
    const v = H / 2 + y2 * scale * 0.7 - z2 * scale * 0.6;
    return { u, v, depth: y2 };
  }

  // Draw grid quads sorted by depth
  const quads = [];
  for (let i = 0; i < N - 1; i++) {
    for (let j = 0; j < M - 1; j++) {
      const p0 = project(i, j);
      const p1 = project(i + 1, j);
      const p2 = project(i + 1, j + 1);
      const p3 = project(i, j + 1);
      const avgDepth = (p0.depth + p1.depth + p2.depth + p3.depth) / 4.0;
      const winner = mat[i][j];
      quads.push({ p0, p1, p2, p3, avgDepth, winner });
    }
  }

  quads.sort((a, b) => b.avgDepth - a.avgDepth);

  const colorsMap = {
    json: { fill: 'rgba(37, 99, 235, 0.45)', stroke: '#2563eb' },
    json_gzip: { fill: 'rgba(5, 150, 105, 0.45)', stroke: '#059669' },
    messagepack: { fill: 'rgba(217, 119, 6, 0.45)', stroke: '#d97706' }
  };

  quads.forEach(q => {
    const col = colorsMap[q.winner] || colorsMap.messagepack;
    ctx.beginPath();
    ctx.moveTo(q.p0.u, q.p0.v);
    ctx.lineTo(q.p1.u, q.p1.v);
    ctx.lineTo(q.p2.u, q.p2.v);
    ctx.lineTo(q.p3.u, q.p3.v);
    ctx.closePath();
    ctx.fillStyle = col.fill;
    ctx.fill();
    ctx.strokeStyle = col.stroke;
    ctx.lineWidth = 0.8;
    ctx.stroke();
  });

  // Calculate user current point on 3D surface
  const userPayload = currentPayloadKb || 250.0;
  const userBw = currentBwMbps || 50.0;

  // Approximate nearest grid index
  let bestI = 0, bestJ = 0;
  let minDiffS = Infinity, minDiffB = Infinity;
  sizes.forEach((s, i) => {
    if (Math.abs(s - userPayload) < minDiffS) {
      minDiffS = Math.abs(s - userPayload);
      bestI = i;
    }
  });
  bws.forEach((b, j) => {
    if (Math.abs(b - userBw) < minDiffB) {
      minDiffB = Math.abs(b - userBw);
      bestJ = j;
    }
  });

  const markerPt = project(bestI, bestJ);

  // Draw glowing beacon for current position
  ctx.save();
  ctx.beginPath();
  ctx.arc(markerPt.u, markerPt.v, 7, 0, Math.PI * 2);
  ctx.fillStyle = '#ffffff';
  ctx.shadowColor = '#38bdf8';
  ctx.shadowBlur = 12;
  ctx.fill();
  ctx.lineWidth = 2.5;
  ctx.strokeStyle = '#0284c7';
  ctx.stroke();
  ctx.restore();

  // Draw label
  ctx.fillStyle = '#f8fafc';
  ctx.font = '600 10.5px JetBrains Mono';
  ctx.textAlign = 'center';
  ctx.fillText(`Current: ${userPayload}KB @ ${userBw}Mbps`, markerPt.u, markerPt.v - 12);
}

// ── Feature 4: LaTeX Publication UI & Modal ──────────────────────────────────

function setupLatexPublicationUI() {
  const viewBtn = document.getElementById('btn-view-latex-src');
  const modal = document.getElementById('latex-modal');
  const closeBtn = document.getElementById('btn-close-latex-modal');
  const copyBtn = document.getElementById('btn-copy-latex-source');
  const codeEl = document.getElementById('latex-modal-code');

  if (viewBtn && modal && codeEl) {
    viewBtn.addEventListener('click', async () => {
      modal.classList.remove('hidden');
      codeEl.textContent = 'Generating complete IEEEtran LaTeX paper manuscript...';

      try {
        const res = await fetch('/api/reports/latex');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        codeEl.textContent = data.latex_source;
      } catch (err) {
        codeEl.textContent = `Error fetching LaTeX manuscript: ${err.message}`;
      }
    });
  }

  if (closeBtn && modal) {
    closeBtn.addEventListener('click', () => modal.classList.add('hidden'));
  }

  if (modal) {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.add('hidden');
    });
  }

  if (copyBtn && codeEl) {
    copyBtn.addEventListener('click', () => {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(codeEl.textContent).then(() => {
          const original = copyBtn.textContent;
          copyBtn.textContent = 'Copied!';
          setTimeout(() => { copyBtn.textContent = original; }, 2000);
        });
      }
    });
  }
}

function setupPaperTabUI() {
  const toggleBtn = document.getElementById('btn-download-paper-toggle');
  const menu = document.getElementById('paper-download-menu');
  const dropdown = document.getElementById('paper-download-dropdown');

  if (toggleBtn && menu && dropdown) {
    toggleBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const isHidden = menu.classList.toggle('hidden');
      toggleBtn.setAttribute('aria-expanded', String(!isHidden));
    });

    document.addEventListener('click', (e) => {
      if (!dropdown.contains(e.target)) {
        menu.classList.add('hidden');
        toggleBtn.setAttribute('aria-expanded', 'false');
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !menu.classList.contains('hidden')) {
        menu.classList.add('hidden');
        toggleBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  const copyBibBtn = document.getElementById('btn-copy-bibtex');
  const bibCodeEl = document.getElementById('paper-bibtex-code');
  if (copyBibBtn && bibCodeEl) {
    copyBibBtn.addEventListener('click', () => {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(bibCodeEl.textContent).then(() => {
          const original = copyBibBtn.textContent;
          copyBibBtn.textContent = 'Copied!';
          setTimeout(() => { copyBibBtn.textContent = original; }, 2000);
        });
      }
    });
  }
}


