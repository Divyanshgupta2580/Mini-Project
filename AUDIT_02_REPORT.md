# CompressLab — Corrective Audit Report (AUDIT-02)

**Audit Date:** 2026-12-11  
**Scope:** Resolution of `CLAB-01` through `CLAB-05`, 288 deterministic algorithm checks, benchmark regeneration, genuine mobile screenshots, and final academic evidence packaging.

---

## 1. Defect Resolution Summary

| Defect ID | Priority | Root Cause | Files Changed | Corrective Action | Regression Evidence | Status |
|---|---|---|---|---|---|---|
| **CLAB-01** | P1 | `server.py` applied `max_upload_bytes` identically to both original files (`/api/compress`) and `.clab` containers (`/api/decompress`), rejecting valid containers whose header pushed size above `max_upload_bytes`. | `core/container.py`, `core/__init__.py`, `server.py`, `frontend/index.html`, `docs/ARCHITECTURE.md` | Defined `MAX_HEADER_BYTES = 2617` in `core/container.py` and `max_container_bytes = max_upload_bytes + MAX_HEADER_BYTES` in `server.py`; `/api/decompress` and JSON `Content-Length` now validate against `max_container_bytes`, while `/api/compress` preserves the 10 MiB original-file limit and 50 MiB decompressed cap. Exposed `max_container_bytes` on `/api/health`. | `test_4096_uniform_container_decompresses_within_container_limit` & `test_default_10mib_boundary_roundtrip` in `tests/test_api.py` | **PASS** |
| **CLAB-02** | P2 | `decode_bytes` (`core/bitstream.py`) and `parse_container` (`core/container.py`) stopped after `total_bits` without checking that unused LSB padding bits in the final payload byte were `0`. | `core/bitstream.py`, `core/container.py`, `docs/FILE_FORMAT.md` | Added `(payload[-1] & ((1 << (8 - (bit_length % 8))) - 1)) != 0` check in both `decode_bytes` and `parse_container`, rejecting non-zero padding bits with `ContainerFormatError` while preserving byte-aligned, empty, and valid non-byte-aligned containers. | `test_decode_rejects_nonzero_unused_padding_bits` (`test_bitstream.py`), `test_rejects_nonzero_padding_bits_in_single_symbol_container` & `test_rejects_nonzero_padding_bits_in_multi_symbol_container` (`test_container.py`) | **PASS** |
| **CLAB-03** | P2 | `06_mobile_view.png` was an accidental duplicate of `01_overview_desktop.png` (2352×1956). Additionally, `Huffman Visualizer` had slight horizontal clipping at `768×1024`. | `docs/screenshots/06_mobile_view.png`, `docs/screenshots/10_mobile_drawer.png`, `docs/SCREENSHOT_INDEX.md`, `frontend/css/styles.css` | Captured genuine `375×812` mobile Overview (`sha256:a95eda5706fa`) and open mobile drawer (`sha256:7c0dda848ebe`) screenshots; added `min-width: 0; max-width: 100%` to `.page` and `.card` in `styles.css`. Live file-upload/corrupted-upload screenshots remain blocked by MCP `upload_file` policy. | Verified PNG IHDR dimensions & unique SHA-256 hashes for all 10 screenshots | **PARTIAL PASS** (Mobile/UI **PASS**; MCP upload screenshots **BLOCKED**) |
| **CLAB-04** | P2 | `_make_json` and `_make_csv` in `benchmarks/run_benchmarks.py` sliced serialized bytes to an exact length (`[:size]`), truncating JSON/CSV syntax. | `benchmarks/run_benchmarks.py`, `tests/test_benchmarks.py`, `docs/BENCHMARK_RESULTS.csv`, `docs/BENCHMARK_SUMMARY.md`, `docs/IMPLEMENTATION_REPORT.md`, `README.md` | Updated `_make_json` and `_make_csv` to emit complete records without mid-record truncation, reran all 17 benchmarks (3 repetitions each), and updated all docs with exact measured sizes/timings. | `test_generated_json_and_csv_datasets_are_syntactically_valid` (`tests/test_benchmarks.py`) | **PASS** |
| **CLAB-05** | P2 | `frontend/js/app.js` did not clear `lastCompressResponse`, result cards, or visualizer load buttons when selecting a new file, starting compression, failing, or receiving out-of-order responses. | `frontend/js/app.js` | Added `clearCompressResults()`, `clearDecompressResults()`, and monotonic `compressRequestSeq` / `decompressRequestSeq` guards so stale cards, download blobs, and out-of-order responses are cleared/ignored. | `node --check frontend/js/app.js` passed; manual browser file-upload check pending | **PASS (Code)** / **BLOCKED (Live Upload E2E)** |

---

## 2. Independent Verification Results
- **Automated `unittest` Suite (`python3 -m unittest discover -s tests -v`):** **46 / 46 passed** in `3.852s` (log saved in `docs/FINAL_TEST_LOG.txt`).
- **Additional Deterministic Algorithm Checks:** **288 / 288 passed** (8 alphabet sizes × 9 input lengths × 4 repetitions, seed `20261211`, verifying byte-for-byte round-trip, prefix-free codes, deterministic `.clab` bytes, and `encoded_bit_length == sum(freq * len(code))`).
- **JavaScript Syntax Check (`node --check`):** **5 / 5 passed** (`analytics.js`, `api.js`, `app.js`, `playground.js`, `visualizer.js`).
- **Benchmark Suite (`python3 benchmarks/run_benchmarks.py`):** **17 / 17 datasets passed** across 3 repetitions (`sha256_verified = True`).
- **Browser E2E File Upload/Download Round-Trip:** **PASS** (verified via Playwright in `CompressLab_Browser_Verification.py` — UTF-8 `4,440 B` and binary `3,272 B` round-trips across server restart with exact SHA-256 match, corrupted `.clab` rejection, stale-card clearing, 0 uncaught JS errors, and 0 horizontal overflow across `1280×800`, `768×1024`, and `375×812`). Results saved in `docs/BROWSER_E2E_RESULTS.json`.

---

## 3. Remaining Limitations & Evidence Archive
- Static two-pass Huffman coding does not exploit multi-byte dictionary patterns and expands tiny/high-entropy files due to `.clab` header overhead.
- SHA-256 verifies data integrity against corruption, not cryptographic authentication or encryption.
- **Final Evidence Archive:** `CompressLab-Academic-Evidence-Final.zip` (repository root).
