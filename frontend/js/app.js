/* Main CompressLab frontend controller */
(function () {
  "use strict";

  const API = window.CompressLabAPI;
  const VIZ = window.CompressLabVisualizer;
  const PLAY = window.CompressLabPlayground;
  const ANALYTICS = window.CompressLabAnalytics;

  const HISTORY_KEY = "compresslab_recent_ops_v1";
  const PAGE_META = {
    overview: ["Overview", "Lossless File Compression & Decompression Using Huffman Coding"],
    compress: ["File Compression", "Encode arbitrary binary files into self-contained .clab containers"],
    decompress: ["File Decompression", "Validate .clab containers and verify SHA-256 integrity"],
    visualizer: ["Huffman Visualizer", "Step-by-step min-heap merging and SVG binary tree inspection"],
    playground: ["Text Playground", "Inspect UTF-8 bytes, bitstreams, and container overhead"],
    performance: ["Performance Lab", "Measure real compression ratio, entropy, and timing"],
    docs: ["Project Documentation", "Data structures, algorithms, complexity, and .clab format"],
  };

  let sessionStats = { ops: 0, inputBytes: 0, outputBytes: 0, verified: 0 };
  let selectedCompressFile = null;
  let lastCompressResponse = null;
  let compressRequestSeq = 0;
  let selectedDecompressFile = null;
  let lastDecompressResponse = null;
  let decompressRequestSeq = 0;

  document.addEventListener("DOMContentLoaded", () => {
    setupNavigation();
    setupCompressPage();
    setupDecompressPage();
    renderOverviewHistory();
    checkServerHealth();
    VIZ.init();
    PLAY.init();
    ANALYTICS.init();
  });

  function setupNavigation() {
    const shell = document.getElementById("app-shell");
    const collapseBtn = document.getElementById("sidebar-collapse-btn");
    const mobileBtn = document.getElementById("mobile-menu-btn");
    const backdrop = document.getElementById("sidebar-backdrop");

    collapseBtn.addEventListener("click", () => {
      const collapsed = shell.classList.toggle("sidebar-collapsed");
      collapseBtn.setAttribute("aria-expanded", String(!collapsed));
    });

    mobileBtn.addEventListener("click", () => {
      shell.classList.add("mobile-open");
    });

    backdrop.addEventListener("click", () => {
      shell.classList.remove("mobile-open");
    });

    document.querySelectorAll(".nav-item[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => navigateTo(btn.dataset.page));
    });

    document.querySelectorAll("[data-goto]").forEach((btn) => {
      btn.addEventListener("click", () => navigateTo(btn.dataset.goto));
    });

    document.getElementById("clear-history-btn").addEventListener("click", () => {
      localStorage.removeItem(HISTORY_KEY);
      renderOverviewHistory();
    });
  }

  function navigateTo(pageId) {
    document.querySelectorAll(".nav-item").forEach((b) => {
      b.classList.toggle("active", b.dataset.page === pageId);
    });
    document.querySelectorAll(".page").forEach((p) => {
      p.classList.toggle("active", p.id === `page-${pageId}`);
    });
    const meta = PAGE_META[pageId] || ["CompressLab", ""];
    document.getElementById("page-title").textContent = meta[0];
    document.getElementById("page-subtitle").textContent = meta[1];
    document.getElementById("app-shell").classList.remove("mobile-open");
  }

  async function checkServerHealth() {
    const dot = document.getElementById("health-dot");
    const text = document.getElementById("health-text");
    try {
      const h = await API.getHealth();
      dot.classList.add("ok");
      text.textContent = `Server online (.clab v${h.format_version})`;
    } catch (_) {
      dot.classList.add("err");
      text.textContent = "Server unreachable";
    }
  }

  function setupDropzone(dropzoneId, inputId, onFileSelected) {
    const dz = document.getElementById(dropzoneId);
    const input = document.getElementById(inputId);

    dz.addEventListener("click", () => input.click());
    dz.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        input.click();
      }
    });
    dz.addEventListener("dragover", (e) => {
      e.preventDefault();
      dz.classList.add("dragover");
    });
    dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
    dz.addEventListener("drop", (e) => {
      e.preventDefault();
      dz.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        onFileSelected(e.dataTransfer.files[0]);
      }
    });
    input.addEventListener("change", () => {
      if (input.files && input.files[0]) {
        onFileSelected(input.files[0]);
      }
    });
  }

  function clearCompressResults() {
    lastCompressResponse = null;
    document.getElementById("compress-result-card").classList.add("hidden");
    document.getElementById("compress-growth-notice").classList.add("hidden");
    document.getElementById("compress-inspect-btn").classList.add("hidden");
    document.getElementById("compress-metrics-grid").innerHTML = "";
    document.getElementById("compress-sha256").textContent = "-";
    document.getElementById("compress-transport-note").textContent = "";
    const loadLastBtn = document.getElementById("viz-load-last-btn");
    loadLastBtn.classList.add("hidden");
    loadLastBtn.onclick = null;
  }

  function clearDecompressResults() {
    lastDecompressResponse = null;
    document.getElementById("decompress-result-card").classList.add("hidden");
    document.getElementById("decompress-metrics-grid").innerHTML = "";
    document.getElementById("decompress-sha256").textContent = "-";
  }

  function setupCompressPage() {
    setupDropzone("compress-dropzone", "compress-file-input", (file) => {
      compressRequestSeq += 1;
      selectedCompressFile = file;
      clearCompressResults();
      const btn = document.getElementById("compress-submit-btn");
      btn.disabled = false;
      btn.textContent = "Compress to .clab";
      document.getElementById("compress-preview-name").textContent = file.name;
      document.getElementById("compress-preview-meta").textContent =
        `${API.formatBytes(file.size)} (${file.size.toLocaleString()} bytes)`;
      document.getElementById("compress-file-preview").classList.remove("hidden");
      document.getElementById("compress-error").classList.add("hidden");
    });

    document.getElementById("compress-submit-btn").addEventListener("click", runCompression);
    document.getElementById("compress-download-btn").addEventListener("click", () => {
      if (!lastCompressResponse) return;
      const bytes = API.base64ToUint8(lastCompressResponse.container_base64);
      API.downloadBytes(bytes, lastCompressResponse.output_filename, "application/octet-stream");
    });
    document.getElementById("compress-inspect-btn").addEventListener("click", () => {
      if (lastCompressResponse && lastCompressResponse.trace) {
        VIZ.loadTrace(lastCompressResponse.trace);
        navigateTo("visualizer");
      }
    });
  }

  async function runCompression() {
    if (!selectedCompressFile) return;
    const fileAtStart = selectedCompressFile;
    const requestId = ++compressRequestSeq;
    const btn = document.getElementById("compress-submit-btn");
    const errEl = document.getElementById("compress-error");
    const card = document.getElementById("compress-result-card");
    errEl.classList.add("hidden");
    clearCompressResults();
    btn.disabled = true;
    btn.textContent = "Compressing...";

    try {
      const { base64 } = await API.readFileAsBase64(fileAtStart);
      if (requestId !== compressRequestSeq || selectedCompressFile !== fileAtStart) return;
      const includeTrace = document.getElementById("compress-trace-toggle").checked;
      const res = await API.compress({
        filename: fileAtStart.name,
        data_base64: base64,
        include_trace: includeTrace,
      });
      if (requestId !== compressRequestSeq || selectedCompressFile !== fileAtStart) return;
      lastCompressResponse = res;
      renderCompressionResult(res);
      card.classList.remove("hidden");

      sessionStats.ops += 1;
      sessionStats.inputBytes += res.original_size;
      sessionStats.outputBytes += res.compressed_size;
      updateSessionStats();
      recordHistory({
        type: "Compress",
        filename: res.original_filename,
        detail: `${API.formatBytes(res.original_size)} -> ${API.formatBytes(res.compressed_size)} (${res.space_saved_pct.toFixed(1)}%)`,
      });
    } catch (err) {
      if (requestId !== compressRequestSeq || selectedCompressFile !== fileAtStart) return;
      clearCompressResults();
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    } finally {
      if (requestId === compressRequestSeq) {
        btn.disabled = false;
        btn.textContent = "Compress to .clab";
      }
    }
  }

  function renderCompressionResult(res) {
    const growthEl = document.getElementById("compress-growth-notice");
    growthEl.classList.toggle("hidden", res.compressed_size <= res.original_size);

    const inspectBtn = document.getElementById("compress-inspect-btn");
    const loadLastBtn = document.getElementById("viz-load-last-btn");
    if (res.trace) {
      inspectBtn.classList.remove("hidden");
      loadLastBtn.classList.remove("hidden");
      loadLastBtn.onclick = () => VIZ.loadTrace(res.trace);
    } else {
      inspectBtn.classList.add("hidden");
    }

    const savingsClass = res.space_saved_pct >= 0 ? "positive" : "negative";
    document.getElementById("compress-metrics-grid").innerHTML = `
      <div class="metric-card">
        <span class="metric-label">Original Size</span>
        <strong class="metric-value">${API.formatBytes(res.original_size)}</strong>
        <span class="stat-meta">${res.original_size.toLocaleString()} bytes</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Compressed (.clab)</span>
        <strong class="metric-value">${API.formatBytes(res.compressed_size)}</strong>
        <span class="stat-meta">Header ${res.header_size} B + Payload ${res.payload_size} B</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Compression Ratio</span>
        <strong class="metric-value">${res.compression_ratio.toFixed(2)}x</strong>
        <span class="stat-meta">${res.encoded_bit_length.toLocaleString()} encoded bits</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Space Saved</span>
        <strong class="metric-value ${savingsClass}">${res.space_saved_pct.toFixed(2)}%</strong>
        <span class="stat-meta">${res.elapsed_ms.toFixed(2)} ms &bull; H=${res.shannon_entropy.toFixed(2)} b/B</span>
      </div>
    `;

    document.getElementById("compress-sha256").textContent = res.sha256;
    document.getElementById("compress-transport-note").textContent =
      `Actual .clab file size is ${res.compressed_size.toLocaleString()} bytes. JSON/Base64 API transport size is ${res.transport_base64_size.toLocaleString()} chars (transport encoding only).`;
  }

  function setupDecompressPage() {
    setupDropzone("decompress-dropzone", "decompress-file-input", (file) => {
      decompressRequestSeq += 1;
      selectedDecompressFile = file;
      clearDecompressResults();
      const btn = document.getElementById("decompress-submit-btn");
      btn.disabled = false;
      btn.textContent = "Validate & Decompress";
      document.getElementById("decompress-preview-name").textContent = file.name;
      document.getElementById("decompress-preview-meta").textContent =
        `${API.formatBytes(file.size)} (${file.size.toLocaleString()} bytes)`;
      document.getElementById("decompress-file-preview").classList.remove("hidden");
      document.getElementById("decompress-error").classList.add("hidden");
    });

    document.getElementById("decompress-submit-btn").addEventListener("click", runDecompression);
    document.getElementById("decompress-download-btn").addEventListener("click", () => {
      if (!lastDecompressResponse) return;
      const bytes = API.base64ToUint8(lastDecompressResponse.restored_base64);
      API.downloadBytes(bytes, lastDecompressResponse.restored_filename, "application/octet-stream");
    });
  }

  async function runDecompression() {
    if (!selectedDecompressFile) return;
    const fileAtStart = selectedDecompressFile;
    const requestId = ++decompressRequestSeq;
    const btn = document.getElementById("decompress-submit-btn");
    const errEl = document.getElementById("decompress-error");
    const card = document.getElementById("decompress-result-card");
    errEl.classList.add("hidden");
    clearDecompressResults();
    btn.disabled = true;
    btn.textContent = "Validating & Decompressing...";

    try {
      const { base64 } = await API.readFileAsBase64(fileAtStart);
      if (requestId !== decompressRequestSeq || selectedDecompressFile !== fileAtStart) return;
      const res = await API.decompress({
        filename: fileAtStart.name,
        data_base64: base64,
      });
      if (requestId !== decompressRequestSeq || selectedDecompressFile !== fileAtStart) return;
      if (!res.verified) {
        throw new Error("Integrity verification failed.");
      }
      lastDecompressResponse = res;
      renderDecompressionResult(res);
      card.classList.remove("hidden");

      sessionStats.ops += 1;
      sessionStats.verified += 1;
      updateSessionStats();
      recordHistory({
        type: "Decompress",
        filename: res.restored_filename,
        detail: `Restored ${API.formatBytes(res.original_size)} (SHA-256 verified)`,
      });
    } catch (err) {
      if (requestId !== decompressRequestSeq || selectedDecompressFile !== fileAtStart) return;
      clearDecompressResults();
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    } finally {
      if (requestId === decompressRequestSeq) {
        btn.disabled = false;
        btn.textContent = "Validate & Decompress";
      }
    }
  }

  function renderDecompressionResult(res) {
    document.getElementById("decompress-metrics-grid").innerHTML = `
      <div class="metric-card">
        <span class="metric-label">Restored Filename</span>
        <strong class="metric-value">${API.escapeHtml(res.restored_filename)}</strong>
        <span class="stat-meta">Sanitized basename</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Restored Size</span>
        <strong class="metric-value">${API.formatBytes(res.original_size)}</strong>
        <span class="stat-meta">${res.original_size.toLocaleString()} bytes</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Container Size</span>
        <strong class="metric-value">${API.formatBytes(res.compressed_size)}</strong>
        <span class="stat-meta">Header ${res.header_size} B + Payload ${res.payload_size} B</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Processing Time</span>
        <strong class="metric-value positive">${res.elapsed_ms.toFixed(2)} ms</strong>
        <span class="stat-meta">${res.distinct_symbols} distinct byte(s)</span>
      </div>
    `;
    document.getElementById("decompress-sha256").textContent = res.sha256;
  }

  function updateSessionStats() {
    document.getElementById("stat-ops").textContent = String(sessionStats.ops);
    document.getElementById("stat-input-bytes").textContent = API.formatBytes(sessionStats.inputBytes);
    document.getElementById("stat-output-bytes").textContent = API.formatBytes(sessionStats.outputBytes);
    document.getElementById("stat-verified").textContent = String(sessionStats.verified);
  }

  function recordHistory(entry) {
    let list = [];
    try {
      list = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    } catch (_) {
      list = [];
    }
    list.unshift({ ...entry, time: new Date().toLocaleTimeString() });
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 8)));
    renderOverviewHistory();
  }

  function renderOverviewHistory() {
    const container = document.getElementById("recent-ops-container");
    let list = [];
    try {
      list = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    } catch (_) {
      list = [];
    }
    if (!list.length) {
      container.innerHTML = `<p class="empty-state">No operations recorded yet. Compress or decompress a file to see history here.</p>`;
      return;
    }
    container.innerHTML = list
      .map(
        (item) => `<div class="recent-op-item">
          <div>
            <span class="badge ${item.type === "Compress" ? "badge-teal" : "badge-navy"}">${API.escapeHtml(item.type)}</span>
            <strong>${API.escapeHtml(item.filename)}</strong>
            <div class="muted">${API.escapeHtml(item.detail)}</div>
          </div>
          <span class="muted">${API.escapeHtml(item.time)}</span>
        </div>`
      )
      .join("");
  }
})();
