/* Performance Lab: controlled experiments, SVG charts, and CSV export */
window.CompressLabAnalytics = (function () {
  "use strict";

  const API = window.CompressLabAPI;
  const rows = [];

  function init() {
    document.getElementById("perf-run-all-btn").addEventListener("click", runBundledDatasets);
    document.getElementById("perf-export-csv-btn").addEventListener("click", exportCSV);
    document.getElementById("perf-file-input").addEventListener("change", handleCustomFile);
  }

  async function runBundledDatasets() {
    const errEl = document.getElementById("perf-error");
    const statusEl = document.getElementById("perf-status");
    const btn = document.getElementById("perf-run-all-btn");
    errEl.classList.add("hidden");
    btn.disabled = true;

    try {
      const list = await API.getDatasets();
      for (const ds of list.datasets) {
        statusEl.textContent = `Running ${ds.name}...`;
        const res = await API.analyze({ dataset_id: ds.id, include_trace: false });
        addResult(res);
      }
      statusEl.textContent = `Completed ${list.datasets.length} bundled dataset experiments.`;
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
      statusEl.textContent = "Experiment failed.";
    } finally {
      btn.disabled = false;
    }
  }

  async function handleCustomFile(e) {
    const file = e.target.files[0];
    if (!file) return;
    const errEl = document.getElementById("perf-error");
    const statusEl = document.getElementById("perf-status");
    errEl.classList.add("hidden");
    statusEl.textContent = `Analyzing ${file.name}...`;
    try {
      const { base64 } = await API.readFileAsBase64(file);
      const res = await API.analyze({
        filename: file.name,
        data_base64: base64,
        include_trace: false,
      });
      addResult(res);
      statusEl.textContent = `Analyzed ${file.name}.`;
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
      statusEl.textContent = "Analysis failed.";
    } finally {
      e.target.value = "";
    }
  }

  function addResult(res) {
    rows.push(res);
    document.getElementById("perf-export-csv-btn").disabled = false;
    renderTable();
    renderSizeChart();
    renderEntropyChart();
  }

  function renderTable() {
    const tbody = document.querySelector("#perf-results-table tbody");
    tbody.innerHTML = rows
      .map(
        (r) => `<tr>
          <td><strong>${API.escapeHtml(r.filename)}</strong></td>
          <td>${API.formatBytes(r.original_size)}</td>
          <td>${API.formatBytes(r.compressed_size)}</td>
          <td>${r.compression_ratio.toFixed(2)}x</td>
          <td>${r.space_saved_pct.toFixed(2)}%</td>
          <td>${r.compress_time_ms.toFixed(2)}</td>
          <td>${r.decompress_time_ms.toFixed(2)}</td>
          <td>${r.average_code_length.toFixed(3)}</td>
          <td>${r.shannon_entropy.toFixed(3)}</td>
          <td><span class="badge ${r.verified ? "badge-success" : "badge-amber"}">${r.verified ? "Verified" : "Failed"}</span></td>
        </tr>`
      )
      .join("");
  }

  function renderSizeChart() {
    const container = document.getElementById("perf-size-chart");
    const maxVal = Math.max(1, ...rows.flatMap((r) => [r.original_size, r.compressed_size]));
    const barGroupH = 44;
    const width = 520;
    const height = Math.max(180, rows.length * barGroupH + 40);
    const labelW = 150;
    const chartW = width - labelW - 60;

    const parts = [`<svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="Original vs compressed size chart">`];
    rows.forEach((r, idx) => {
      const y = 16 + idx * barGroupH;
      const wOrig = (r.original_size / maxVal) * chartW;
      const wComp = (r.compressed_size / maxVal) * chartW;
      parts.push(
        `<text x="4" y="${y + 13}" font-size="11" fill="#102438" font-weight="600">${API.escapeHtml(r.filename.slice(0, 20))}</text>`,
        `<rect x="${labelW}" y="${y}" width="${Math.max(2, wOrig)}" height="12" rx="3" fill="#102438" />`,
        `<text x="${labelW + wOrig + 6}" y="${y + 10}" font-size="10" fill="#475569">${API.formatBytes(r.original_size)}</text>`,
        `<rect x="${labelW}" y="${y + 16}" width="${Math.max(2, wComp)}" height="12" rx="3" fill="#087466" />`,
        `<text x="${labelW + wComp + 6}" y="${y + 26}" font-size="10" fill="#087466">${API.formatBytes(r.compressed_size)}</text>`
      );
    });
    parts.push("</svg>");
    container.innerHTML = parts.join("");
  }

  function renderEntropyChart() {
    const container = document.getElementById("perf-entropy-chart");
    const barGroupH = 44;
    const width = 520;
    const height = Math.max(180, rows.length * barGroupH + 40);
    const labelW = 150;
    const chartW = width - labelW - 60;

    const parts = [`<svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="Shannon entropy vs average code length chart">`];
    rows.forEach((r, idx) => {
      const y = 16 + idx * barGroupH;
      const wEnt = (r.shannon_entropy / 8) * chartW;
      const wAvg = (r.average_code_length / 8) * chartW;
      parts.push(
        `<text x="4" y="${y + 13}" font-size="11" fill="#102438" font-weight="600">${API.escapeHtml(r.filename.slice(0, 20))}</text>`,
        `<rect x="${labelW}" y="${y}" width="${Math.max(2, wEnt)}" height="12" rx="3" fill="#087466" />`,
        `<text x="${labelW + wEnt + 6}" y="${y + 10}" font-size="10" fill="#087466">H=${r.shannon_entropy.toFixed(2)}</text>`,
        `<rect x="${labelW}" y="${y + 16}" width="${Math.max(2, wAvg)}" height="12" rx="3" fill="#d97706" />`,
        `<text x="${labelW + wAvg + 6}" y="${y + 26}" font-size="10" fill="#92400e">L=${r.average_code_length.toFixed(2)}</text>`
      );
    });
    parts.push("</svg>");
    container.innerHTML = parts.join("");
  }

  function exportCSV() {
    if (!rows.length) return;
    const headers = [
      "filename",
      "original_bytes",
      "compressed_bytes",
      "header_bytes",
      "payload_bytes",
      "compression_ratio",
      "space_saved_pct",
      "compress_time_ms",
      "decompress_time_ms",
      "average_code_length",
      "shannon_entropy",
      "verified",
      "sha256",
    ];
    const lines = [headers.join(",")];
    for (const r of rows) {
      lines.push(
        [
          `"${String(r.filename).replace(/"/g, '""')}"`,
          r.original_size,
          r.compressed_size,
          r.header_size,
          r.payload_size,
          r.compression_ratio.toFixed(6),
          r.space_saved_pct.toFixed(4),
          r.compress_time_ms.toFixed(4),
          r.decompress_time_ms.toFixed(4),
          r.average_code_length.toFixed(6),
          r.shannon_entropy.toFixed(6),
          r.verified,
          r.sha256,
        ].join(",")
      );
    }
    API.downloadBytes(new TextEncoder().encode(lines.join("\n")), "compresslab_performance.csv", "text/csv");
  }

  return { init };
})();
