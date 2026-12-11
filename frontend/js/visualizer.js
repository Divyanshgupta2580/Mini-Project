/* Interactive Huffman Visualizer driven by real Python engine traces */
window.CompressLabVisualizer = (function () {
  "use strict";

  const API = window.CompressLabAPI;
  let currentTrace = null;
  let currentStep = 0; // 0 = initial heap, 1..steps.length = after merge step i
  let playTimer = null;
  let subtreeMap = new Map();

  function init() {
    const runBtn = document.getElementById("viz-run-btn");
    const resetBtn = document.getElementById("viz-reset-btn");
    const prevBtn = document.getElementById("viz-prev-btn");
    const nextBtn = document.getElementById("viz-next-btn");
    const playBtn = document.getElementById("viz-play-btn");
    const pauseBtn = document.getElementById("viz-pause-btn");
    const subtreeSelect = document.getElementById("viz-subtree-select");

    runBtn.addEventListener("click", runFromInput);
    resetBtn.addEventListener("click", () => { stopPlay(); setStep(0); });
    prevBtn.addEventListener("click", () => { stopPlay(); setStep(currentStep - 1); });
    nextBtn.addEventListener("click", () => { stopPlay(); setStep(currentStep + 1); });
    playBtn.addEventListener("click", startPlay);
    pauseBtn.addEventListener("click", stopPlay);
    subtreeSelect.addEventListener("change", () => {
      const selected = subtreeSelect.value;
      const node = subtreeMap.get(selected) || (currentTrace ? currentTrace.tree : null);
      renderTreeSVG(document.getElementById("viz-svg-container"), node, 4);
    });

    // Load default sample on startup
    runFromInput();
  }

  async function runFromInput() {
    const errEl = document.getElementById("viz-error");
    errEl.classList.add("hidden");
    const text = document.getElementById("viz-text-input").value;
    try {
      const res = await API.playground(text);
      if (res.trace) {
        loadTrace(res.trace);
      }
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  }

  function loadTrace(trace) {
    stopPlay();
    currentTrace = trace;
    currentStep = 0;
    renderFrequencyTable(trace.initial_frequencies || []);
    renderCodesTable(trace.initial_frequencies || [], trace.codes || {});
    populateSubtreeSelector(trace.tree);
    setStep(0);

    const defaultNode = subtreeMap.get("root") || trace.tree;
    renderTreeSVG(document.getElementById("viz-svg-container"), defaultNode, 4);
  }

  function setStep(idx) {
    if (!currentTrace) return;
    const maxStep = (currentTrace.steps || []).length;
    currentStep = Math.max(0, Math.min(idx, maxStep));

    const indicator = document.getElementById("viz-step-indicator");
    const desc = document.getElementById("viz-step-desc");
    const chips = document.getElementById("viz-heap-chips");

    indicator.textContent = `Step ${currentStep} / ${maxStep}`;
    document.getElementById("viz-prev-btn").disabled = currentStep === 0;
    document.getElementById("viz-next-btn").disabled = currentStep === maxStep;

    let heapList = currentTrace.initial_heap || [];
    let highlightId = null;

    if (currentStep === 0) {
      desc.textContent = `Initial min-heap with ${heapList.length} leaf symbol(s).`;
    } else {
      const step = currentTrace.steps[currentStep - 1];
      heapList = step.heap_after || [];
      highlightId = step.merged.id;
      desc.textContent = `Merged ${step.left.label} (${step.left.freq}) + ${step.right.label} (${step.right.freq}) -> ${step.merged.label} (${step.merged.freq}).`;
    }

    chips.innerHTML = heapList.length
      ? heapList
          .map((n) => {
            const cls = n.id === highlightId ? "heap-chip highlight" : "heap-chip";
            return `<span class="${cls}">${API.escapeHtml(n.label)}: <strong>${n.freq}</strong></span>`;
          })
          .join("")
      : `<span class="muted">Empty heap (0 bytes)</span>`;
  }

  function startPlay() {
    if (!currentTrace) return;
    const maxStep = (currentTrace.steps || []).length;
    if (currentStep >= maxStep) setStep(0);
    document.getElementById("viz-play-btn").classList.add("hidden");
    document.getElementById("viz-pause-btn").classList.remove("hidden");
    playTimer = setInterval(() => {
      if (currentStep >= maxStep) {
        stopPlay();
        return;
      }
      setStep(currentStep + 1);
    }, 900);
  }

  function stopPlay() {
    if (playTimer) {
      clearInterval(playTimer);
      playTimer = null;
    }
    document.getElementById("viz-play-btn").classList.remove("hidden");
    document.getElementById("viz-pause-btn").classList.add("hidden");
  }

  function renderFrequencyTable(freqs) {
    const tbody = document.querySelector("#viz-freq-table tbody");
    if (!freqs.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty-state">No symbols (empty input).</td></tr>`;
      return;
    }
    tbody.innerHTML = freqs
      .slice(0, 128)
      .map(
        (f) => `<tr>
          <td><code>${API.escapeHtml(f.label)}</code></td>
          <td><code>${API.escapeHtml(f.hex)}</code></td>
          <td>${f.freq}</td>
          <td>${(f.probability * 100).toFixed(2)}%</td>
        </tr>`
      )
      .join("");
  }

  function renderCodesTable(freqs, codes) {
    const tbody = document.querySelector("#viz-codes-table tbody");
    const entries = Object.entries(codes);
    if (!entries.length) {
      tbody.innerHTML = `<tr><td colspan="3" class="empty-state">No codes generated.</td></tr>`;
      return;
    }
    const labelMap = new Map(freqs.map((f) => [String(f.symbol), f.label]));
    tbody.innerHTML = entries
      .slice(0, 128)
      .map(([sym, code]) => {
        const lbl = labelMap.get(sym) || `0x${Number(sym).toString(16).toUpperCase()}`;
        return `<tr>
          <td><code>${API.escapeHtml(lbl)}</code></td>
          <td><code>${API.escapeHtml(code)}</code></td>
          <td>${code.length}</td>
        </tr>`;
      })
      .join("");
  }

  function populateSubtreeSelector(root) {
    const select = document.getElementById("viz-subtree-select");
    subtreeMap = new Map();
    select.innerHTML = "";
    if (!root) {
      select.innerHTML = `<option value="root">Empty Tree</option>`;
      return;
    }
    subtreeMap.set("root", root);
    const optRoot = document.createElement("option");
    optRoot.value = "root";
    optRoot.textContent = `Full Tree (Root: ${root.freq})`;
    select.appendChild(optRoot);

    // Add internal branch options for easy navigation of large trees
    const queue = [{ node: root, path: "root" }];
    let count = 0;
    while (queue.length && count < 40) {
      const { node, path } = queue.shift();
      if (node.left && !node.left.is_leaf) {
        const p = path === "root" ? "0" : `${path}0`;
        subtreeMap.set(p, node.left);
        const opt = document.createElement("option");
        opt.value = p;
        opt.textContent = `Branch '${p}' (freq ${node.left.freq})`;
        select.appendChild(opt);
        queue.push({ node: node.left, path: p });
        count++;
      }
      if (node.right && !node.right.is_leaf) {
        const p = path === "root" ? "1" : `${path}1`;
        subtreeMap.set(p, node.right);
        const opt = document.createElement("option");
        opt.value = p;
        opt.textContent = `Branch '${p}' (freq ${node.right.freq})`;
        select.appendChild(opt);
        queue.push({ node: node.right, path: p });
        count++;
      }
    }
  }

  function countLeavesWithinDepth(node, maxDepth, depth) {
    if (!node) return 0;
    if (node.is_leaf || depth >= maxDepth) return 1;
    return (
      countLeavesWithinDepth(node.left, maxDepth, depth + 1) +
      countLeavesWithinDepth(node.right, maxDepth, depth + 1)
    );
  }

  function renderTreeSVG(container, root, maxDepth) {
    if (!root) {
      container.innerHTML = `<p class="empty-state">Empty tree (0-byte input has no symbols).</p>`;
      return;
    }

    const totalLeaves = countLeavesWithinDepth(root, maxDepth, 0);
    // If tree is still wide at maxDepth=4, cap depth to 3 for clean spacing
    const effectiveDepth = totalLeaves > 20 ? 3 : maxDepth;
    const leafCount = countLeavesWithinDepth(root, effectiveDepth, 0);
    const xSpacing = 88;
    const ySpacing = 74;
    const padX = 48;
    const padY = 38;
    const width = Math.max(460, leafCount * xSpacing + padX * 2);
    const height = (effectiveDepth + 1) * ySpacing + padY;

    let leafCursor = 0;
    const nodes = [];
    const edges = [];

    function layout(node, depth) {
      if (!node) return null;
      const isTruncated = !node.is_leaf && depth >= effectiveDepth;
      let x;
      const y = padY + depth * ySpacing;

      if (node.is_leaf || isTruncated) {
        x = padX + leafCursor * xSpacing;
        leafCursor += 1;
      } else {
        const leftPos = layout(node.left, depth + 1);
        const rightPos = layout(node.right, depth + 1);
        if (leftPos && rightPos) {
          x = (leftPos.x + rightPos.x) / 2;
          edges.push({ x1: x, y1: y, x2: leftPos.x, y2: leftPos.y, bit: "0" });
          edges.push({ x1: x, y1: y, x2: rightPos.x, y2: rightPos.y, bit: "1" });
        } else {
          x = padX + leafCursor * xSpacing;
          leafCursor += 1;
        }
      }

      nodes.push({ node, x, y, isTruncated });
      return { x, y };
    }

    layout(root, 0);

    const svgParts = [
      `<svg viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" role="img" aria-label="Huffman binary tree diagram">`,
    ];

    for (const e of edges) {
      const mx = (e.x1 + e.x2) / 2;
      const my = (e.y1 + e.y2) / 2;
      svgParts.push(
        `<line x1="${e.x1}" y1="${e.y1}" x2="${e.x2}" y2="${e.y2}" stroke="#94a3b8" stroke-width="1.8" />`,
        `<rect x="${mx - 9}" y="${my - 10}" width="18" height="18" rx="4" fill="#ffffff" stroke="#dbe3e8" />`,
        `<text x="${mx}" y="${my + 3}" text-anchor="middle" font-size="11" font-weight="700" fill="${e.bit === "0" ? "#087466" : "#d97706"}">${e.bit}</text>`
      );
    }

    for (const item of nodes) {
      const { node, x, y, isTruncated } = item;
      const fill = node.is_leaf ? "#087466" : isTruncated ? "#d97706" : "#102438";
      const shortLbl = node.is_leaf
        ? (node.symbol >= 33 && node.symbol <= 126 ? String.fromCharCode(node.symbol) : `0x${node.symbol.toString(16).toUpperCase()}`)
        : isTruncated
        ? "..."
        : String(node.freq);

      svgParts.push(
        `<circle cx="${x}" cy="${y}" r="18" fill="${fill}" />`,
        `<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="#ffffff">${API.escapeHtml(shortLbl)}</text>`
      );

      if (node.is_leaf) {
        svgParts.push(
          `<text x="${x}" y="${y + 32}" text-anchor="middle" font-size="10" fill="#475569">f=${node.freq} (${API.escapeHtml(node.code)})</text>`
        );
      } else if (isTruncated) {
        svgParts.push(
          `<text x="${x}" y="${y + 32}" text-anchor="middle" font-size="10" fill="#92400e">subtree f=${node.freq}</text>`
        );
      }
    }

    svgParts.push("</svg>");
    container.innerHTML = svgParts.join("");
  }

  return {
    init,
    loadTrace,
    renderTreeSVG,
  };
})();
