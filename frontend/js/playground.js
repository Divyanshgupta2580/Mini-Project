/* Interactive Text Playground */
window.CompressLabPlayground = (function () {
  "use strict";

  const API = window.CompressLabAPI;
  const VIZ = window.CompressLabVisualizer;

  function init() {
    document.getElementById("playground-run-btn").addEventListener("click", runPlayground);
  }

  async function runPlayground() {
    const errEl = document.getElementById("playground-error");
    const statusEl = document.getElementById("playground-status");
    const resultsEl = document.getElementById("playground-results");
    errEl.classList.add("hidden");
    statusEl.textContent = "Encoding & verifying...";

    const text = document.getElementById("playground-input").value;
    try {
      const res = await API.playground(text);
      statusEl.textContent = `Processed ${res.utf8_byte_count} UTF-8 bytes.`;
      renderResults(res);
      resultsEl.classList.remove("hidden");
    } catch (err) {
      statusEl.textContent = "";
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  }

  function renderResults(res) {
    const metricsGrid = document.getElementById("playground-metrics-grid");
    const payloadClass = res.payload_only_saved_pct >= 0 ? "positive" : "negative";
    const containerClass = res.container_saved_pct >= 0 ? "positive" : "negative";

    metricsGrid.innerHTML = `
      <div class="metric-card">
        <span class="metric-label">Fixed-Length (8b/byte)</span>
        <strong class="metric-value">${res.fixed_length_bits} bits</strong>
        <span class="stat-meta">${res.utf8_byte_count} UTF-8 bytes</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Huffman Payload Only</span>
        <strong class="metric-value ${payloadClass}">${res.huffman_payload_bits} bits</strong>
        <span class="stat-meta">${res.payload_only_saved_pct.toFixed(1)}% theoretical savings</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Full .clab Container</span>
        <strong class="metric-value ${containerClass}">${res.container_size} B</strong>
        <span class="stat-meta">Header ${res.header_size} B + Payload ${res.huffman_payload_bytes} B (${res.container_saved_pct.toFixed(1)}%)</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Entropy vs Avg Code</span>
        <strong class="metric-value">${res.shannon_entropy.toFixed(3)} / ${res.average_code_length.toFixed(3)}</strong>
        <span class="stat-meta">bits/byte (H vs L)</span>
      </div>
    `;

    const bytesEl = document.getElementById("playground-utf8-bytes");
    bytesEl.innerHTML = res.utf8_bytes_hex.length
      ? res.utf8_bytes_hex.map((h) => `<span class="byte-chip">${API.escapeHtml(h)}</span>`).join("") +
        (res.utf8_bytes_truncated ? `<span class="muted">... (showing first 256 bytes)</span>` : "")
      : `<span class="muted">Empty input (0 bytes)</span>`;

    document.getElementById("playground-decoded-text").textContent = res.decoded_text || "(empty)";
    const badge = document.getElementById("playground-verify-badge");
    badge.textContent = res.roundtrip_verified ? "Exact UTF-8 Match" : "Mismatch";

    const bitEl = document.getElementById("playground-bitstring");
    bitEl.textContent =
      (res.encoded_bitstring || "(0 bits)") +
      (res.encoded_bitstring_truncated ? " ... (preview truncated at 8192 bits)" : "");

    const tbody = document.querySelector("#playground-table tbody");
    const freqs = (res.trace && res.trace.initial_frequencies) || [];
    const codes = (res.trace && res.trace.codes) || {};
    tbody.innerHTML = freqs.length
      ? freqs
          .map((f) => {
            const code = codes[String(f.symbol)] || "";
            return `<tr>
              <td><code>${API.escapeHtml(f.label)}</code></td>
              <td>${f.freq}</td>
              <td><code>${API.escapeHtml(code)}</code></td>
              <td>${code.length}</td>
            </tr>`;
          })
          .join("")
      : `<tr><td colspan="4" class="empty-state">No symbols.</td></tr>`;

    VIZ.renderTreeSVG(document.getElementById("playground-tree-svg"), res.trace ? res.trace.tree : null, 4);
  }

  return { init };
})();
