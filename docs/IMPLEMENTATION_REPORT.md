# CompressLab — Technical Implementation Report

**Academic Title:** Design and Implementation of a File Compression and Decompression System Using Huffman Coding  
**Application Name:** CompressLab  
**Tagline:** Compress smarter. Understand every bit.  
**Domain:** Data Structures and Algorithms (B.Tech 2nd Year, 3rd Semester CSE (AI/ML) Mini Project)

---

## 1. Problem Statement & Objectives
Uncompressed files often contain statistical redundancy across byte values (0–255). Fixed-length 8-bit encoding assigns the same bit width to frequent and rare bytes alike. The objective of **CompressLab** is to design and implement a complete, offline, lossless file compression and decompression system using Huffman coding from scratch, paired with an interactive algorithm laboratory for visualizing min-heap construction, prefix-free binary trees, and Shannon entropy metrics.

### Core Objectives
1. Implement byte-level (0–255) Huffman coding from scratch using Python's `heapq` min-heap with deterministic tie-breaking.
2. Pack variable-length prefix-free codes into actual binary bytes (MSB-first) inside a self-contained, versioned `.clab` container.
3. Guarantee independent decompression after process restarts with strict header validation and SHA-256 integrity verification.
4. Provide a responsive, offline HTML5/CSS3/Vanilla JS web interface with step-by-step tree visualization, a text playground, and a benchmarking lab.

## 2. Scope & Technology Stack
- **Backend & Core Engine:** Python 3.14.6 standard library (`heapq`, `collections`, `struct`, `hashlib`, `json`, `base64`, `pathlib`, `time`, `http.server`, `unittest`, `csv`, `math`).
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Inline SVG (zero external frameworks, CDNs, or databases).
- **Domain Note:** CompressLab is strictly a data structures and algorithms project; no AI or machine learning models are used.

## 3. System Architecture & Module Descriptions
See [architecture_diagram.svg](architecture_diagram.svg) and [huffman_flowchart.svg](huffman_flowchart.svg).

| Module | Responsibility |
|---|---|
| `core/huffman.py` | Byte frequency histogram, deterministic `(freq, order_id)` min-heap tree builder, prefix-free code generation, and visualization step trace. |
| `core/bitstream.py` | MSB-first `BitWriter` / `BitReader` and fast integer-accumulator `encode_bytes` / `decode_bytes`. |
| `core/container.py` | Big-endian `struct` serialization/parsing for `.clab` v1 containers, filename sanitization, and safety validation. |
| `core/analytics.py` | Compression ratio, space saved (%), average code length, and Shannon entropy calculations. |
| `core/compressor.py` | End-to-end in-memory compression pipeline timed with `time.perf_counter()`. |
| `core/decompressor.py` | End-to-end validation, tree reconstruction, decoding, and SHA-256 verification. |
| `server.py` / `run.py` | Localhost-bound `ThreadingHTTPServer` serving `frontend/` and JSON/Base64 APIs with a 10 MiB upload limit. |

## 4. Data Structures & Algorithms
- **Hash Map / Counter (`dict[int, int]`):** Stores byte frequencies in $O(n)$ time.
- **Binary Min-Heap (`heapq`):** Stores `(freq, order_id, HuffmanNode)` tuples for $O(k \log k)$ tree construction ($k \le 256$).
- **Binary Tree (`HuffmanNode`):** Leaves store byte symbols `0..255`; internal nodes store merged frequencies; left edges = `0`, right edges = `1`.
- **Mathematical Formulas & Complexity:** Detailed in [ALGORITHMS.md](ALGORITHMS.md).

## 5. `.clab` File Format Specification
Full binary layout and validation rules are documented in [FILE_FORMAT.md](FILE_FORMAT.md).

## 6. Hardware & Software Requirements
- **Software:** Python 3.10+ (tested on Python 3.14.6), modern web browser (Chrome/Firefox/Safari/Edge).
- **Hardware:** Any standard laptop/desktop (tested on macOS arm64; runs 100% offline).

## 7. Key Source Code Excerpts
- Deterministic min-heap merge loop: `core/huffman.py` (`build_huffman_tree`)
- Integer bit-accumulator encoder & MSB-first decoder: `core/bitstream.py` (`encode_bytes`, `decode_bytes`)
- Binary container parser & validator: `core/container.py` (`parse_container`, `sanitize_filename`)
- SHA-256 & frequency integrity check: `core/decompressor.py` (`decompress_bytes`)

## 8. Testing Methodology & Actual Results
Executed `python3 -m unittest discover -s tests -v`:
- **46 / 46 automated tests passed** in `3.852s` (0 failures, 0 skipped), plus **288 / 288** separate deterministic algorithm checks across 8 alphabet sizes and 9 input lengths.
- Covers empty files, single-byte files, Hindi/UTF-8 text, all 256 byte values, BMP binary image, non-byte-aligned bitstreams, non-zero padding rejection, independent subprocess decompression, corrupted headers, SHA-256 mismatch, oversized files, 10 MiB boundary round-trip, malicious filenames, benchmark dataset validity, and HTTP API endpoints. See [TEST_REPORT.md](TEST_REPORT.md).

## 9. Actual Benchmark Results
Executed `python3 benchmarks/run_benchmarks.py` (3 repetitions per dataset on Python 3.14.6 Darwin arm64). Full CSV saved at [BENCHMARK_RESULTS.csv](BENCHMARK_RESULTS.csv):

| Dataset | Original (B) | Compressed (B) | Savings (%) | Comp (ms) | Decomp (ms) | Entropy (b/B) | Verified |
|---|---:|---:|---:|---:|---:|---:|---|
| `repetitive_1kb.txt` | 1,024 | 405 | 60.45% | 0.201 | 0.343 | 2.1813 | True |
| `repetitive_1mb.txt` | 1,048,576 | 290,352 | 72.31% | 124.414 | 342.098 | 2.1820 | True |
| `english_10kb.txt` | 10,240 | 5,947 | 41.92% | 1.711 | 5.445 | 4.3184 | True |
| `english_1mb.txt` | 1,048,576 | 570,501 | 45.59% | 225.265 | 573.571 | 4.3186 | True |
| `telemetry_100kb.csv` | 102,417 | 53,207 | 48.05% | 17.783 | 52.727 | 4.0781 | True |
| `records_100kb.json` | 102,400 | 59,310 | 42.08% | 16.716 | 59.122 | 4.5694 | True |
| `uniform_10kb.bin` | 10,240 | 12,618 | -23.22% | 2.267 | 9.519 | 8.0000 | True |
| `random_1mb.bin` | 1,048,576 | 1,050,952 | -0.23% | 168.664 | 1013.672 | 7.9998 | True |

**Analysis:** Repetitive and structured text/CSV/JSON files achieve 39%–72% space savings because their byte distributions are skewed ($H(X) \approx 2.1\text{--}4.6$ bits/byte). Uniform and pseudorandom data ($H(X) \approx 8.0$ bits/byte) cannot be compressed below 8 bits/byte by any lossless symbol code and expand slightly due to the `.clab` header (up to 2,362 bytes when all 256 symbols appear).

## 10. Limitations & Future Scope
- **Limitations:** Static two-pass Huffman coding does not capture multi-byte string repetitions (unlike LZ77/DEFLATE), assigns at least 1 bit per symbol, and incurs header overhead on tiny or high-entropy files.
- **Future Scope:** Canonical Huffman headers (storing only code lengths instead of 64-bit frequencies to shrink header size), LZ77 + Huffman hybrid pipeline, and streaming chunked file processing for files larger than 10 MiB.

## 11. Technical References Consulted
1. D. A. Huffman, *"A Method for the Construction of Minimum-Redundancy Codes,"* Proceedings of the IRE, vol. 40, no. 9, pp. 1098–1101, 1952.
2. C. E. Shannon, *"A Mathematical Theory of Communication,"* Bell System Technical Journal, vol. 27, pp. 379–423, 1948.
3. Python 3 Standard Library Documentation (`heapq`, `struct`, `hashlib`, `http.server`, `unittest`).

## 12. Screenshot Index
See [SCREENSHOT_INDEX.md](SCREENSHOT_INDEX.md) for captions, dimensions, SHA-256 hashes, and chapter mappings of all 10 captured screenshots in `docs/screenshots/`:
- `01_overview_desktop.png` through `10_mobile_drawer.png`.
