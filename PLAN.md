# CompressLab — Implementation Plan & Acceptance Criteria

**Academic Title:** Design and Implementation of a File Compression and Decompression System Using Huffman Coding  
**Tagline:** Compress smarter. Understand every bit.  
**Target Level:** B.Tech 2nd Year, 3rd Semester CSE (AI/ML) Mini Project (AKTU)

## 1. Technology Stack (Strict Offline Compliance)
- **Backend & Core Engine:** Python 3 standard library (`heapq`, `collections`, `struct`, `hashlib`, `json`, `base64`, `pathlib`, `time`, `http.server`, `unittest`, `csv`, `math`, `os`, `io`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Inline SVG / Canvas (no external libraries, CDNs, or frameworks)

## 2. Architecture & Modules
1. `core/huffman.py`: Frequency counting, min-heap with deterministic tie-breaking, Huffman tree construction, prefix-free code generation, step-by-step trace recording for visualization, and tree reconstruction from frequency tables.
2. `core/bitstream.py`: Bit-level writer and reader packing/unpacking variable-length Huffman codes into/from `bytes` (MSB-first).
3. `core/container.py`: Versioned `.clab` binary container serialization/deserialization using `struct`, including magic (`CLAB`), version (`1`), sanitized filename, original size, distinct byte count, frequency table, exact payload bit length, SHA-256 digest, and packed payload.
4. `core/analytics.py`: Exact mathematical metrics (compression ratio, space saved %, average code length, Shannon entropy, header overhead) with zero-length edge-case handling.
5. `core/compressor.py` & `core/decompressor.py`: End-to-end in-memory compression and decompression pipelines with strict validation and SHA-256 verification.
6. `server.py` & `run.py`: Localhost-bound `http.server` serving static frontend assets and JSON/Base64 API endpoints (`/api/health`, `/api/compress`, `/api/decompress`, `/api/analyze`, `/api/playground`) with 10 MiB upload limit and decompressed size bounds.
7. `frontend/`: Responsive light-mode algorithm laboratory with 7 views: Overview, File Compression, File Decompression, Huffman Visualizer, Text Playground, Performance Lab, and Project Documentation.
8. `tests/`: Comprehensive `unittest` suite (30+ meaningful test cases covering edge cases, round-trips, determinism, corruption, and API contracts).
9. `benchmarks/`: Reproducible dataset generator and benchmark runner exporting `docs/BENCHMARK_RESULTS.csv`.
10. `docs/` & `README.md`: File format spec, architecture, algorithms, test report, implementation report, screenshots, and user guide.

## 3. Acceptance Criteria
- Starts cleanly via `python3 run.py` bound to `127.0.0.1` and works 100% offline.
- Compresses and decompresses arbitrary binary files (0–255 bytes), empty files, and single-unique-byte files with byte-for-byte fidelity and SHA-256 verification.
- `.clab` files are independently decompressible across process restarts without in-memory state.
- Corrupted, truncated, oversized, or malformed `.clab` files are rejected with clear errors.
- All 7 frontend pages are functional, responsive (desktop, tablet, mobile), accessible, and powered by real backend data.
- `python3 -m unittest discover -s tests -v` passes all 30+ tests.
- Benchmark results are genuinely measured and saved to CSV.
- All documentation accurately reflects the implemented code, tests, and measured benchmarks.
