# CompressLab

**Compress smarter. Understand every bit.**

*Design and Implementation of a File Compression and Decompression System Using Huffman Coding* — a 100% offline, lossless file compression laboratory built exclusively with Python 3 standard library, HTML5, CSS3, and Vanilla JavaScript.

## Problem Statement
Uncompressed files frequently exhibit statistical redundancy across byte values (`0–255`). Fixed-length 8-bit encoding assigns the same bit width to frequent and rare bytes alike. **CompressLab** implements Huffman coding from scratch to assign shorter prefix-free bit sequences to frequent bytes, pack encoded bits into actual binary bytes inside a self-contained `.clab` container, and verify exact lossless restoration with SHA-256 digests.

## Features (7 Interactive Pages)
1. **Overview:** Project summary, quick entry points, session statistics, and local operation history.
2. **File Compression:** Drag-and-drop upload for arbitrary binary/text files, real `.clab` compression, header vs payload breakdown, SHA-256 digest, and `.clab` download.
3. **File Decompression:** Strict `.clab` container validation, independent Huffman tree reconstruction, SHA-256 verification, and original filename restoration.
4. **Huffman Visualizer:** Interactive step-by-step min-heap merge trace (`Previous`, `Next`, `Play`, `Pause`, `Reset`), SVG binary tree with `0`/`1` edge labels, and subtree inspection for large alphabets.
5. **Text Playground:** UTF-8 byte inspection, bitstring preview, decoded text verification, and fixed-length vs Huffman payload vs complete `.clab` container comparison.
6. **Performance Lab:** Controlled experiments on bundled synthetic datasets or custom files, SVG comparison charts, and CSV export.
7. **Project Documentation:** Built-in reference on Huffman coding, min-heaps, prefix-free codes, complexity, and `.clab` format design.

## Technology Stack
- **Backend & Core Engine:** Python 3 standard library (`heapq`, `collections`, `struct`, `hashlib`, `json`, `base64`, `pathlib`, `time`, `http.server`, `unittest`, `csv`, `math`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Inline SVG (zero external frameworks, npm packages, CDNs, or databases)

## Architecture & Algorithm
- **Frequency Counting:** $O(n)$ single pass over $n$ input bytes (`0–255`).
- **Tree Construction:** $O(k \log k)$ using a binary min-heap (`heapq`) over $k \le 256$ distinct byte symbols with deterministic `(freq, order_id)` tie-breaking.
- **Bitwise Encoding & Decoding:** Proportional to total encoded bits $B = \sum f_i L_i$, packed MSB-first into bytes.
- **Diagrams & Specs:** [System Architecture](docs/architecture_diagram.svg) | [Compression Flowchart](docs/huffman_flowchart.svg) | [Architecture Docs](docs/ARCHITECTURE.md) | [Algorithms & Math](docs/ALGORITHMS.md) | [.clab File Format](docs/FILE_FORMAT.md)

## Quick Start

### 1. Clone & Enter the Project Directory
```bash
git clone https://github.com/Divyanshgupta2580/Mini-Project.git
cd Mini-Project
```

### 2. Start the Local Application
```bash
python3 run.py
```
Open `http://127.0.0.1:8000` in your browser. If port `8000` is already in use, specify a custom port:
```bash
python3 run.py --port 8765
```

### 3. Run Automated Tests
```bash
python3 -m unittest discover -s tests -v
```

### 4. Reproduce Benchmarks
```bash
python3 benchmarks/run_benchmarks.py
```

## Supported File Types & Size Limits
- **Supported Files:** Any arbitrary binary or UTF-8 text file (byte values `0–255`), including empty (`0 B`) and single-unique-byte files.
- **Original File Upload Limit (`/api/compress`):** `10 MiB` (`10,485,760` bytes).
- **Container Upload Limit (`/api/decompress`):** `10 MiB + 2,617 bytes` (`10,488,377` bytes) to accommodate maximum `.clab` v1 header overhead.
- **Decompressed Output Safety Cap:** `50 MiB` (`52,428,800` bytes).

## Verified Benchmark Results
Measured across 17 deterministic datasets (3 repetitions each, arithmetic mean timings; full table in [docs/BENCHMARK_RESULTS.csv](docs/BENCHMARK_RESULTS.csv) and [docs/BENCHMARK_SUMMARY.md](docs/BENCHMARK_SUMMARY.md)):

| Dataset | Original | `.clab` Size | Savings | Compress (ms) | Decompress (ms) | Verified |
|---|---:|---:|---:|---:|---:|---|
| `repetitive_1mb.txt` | 1,048,576 B | 290,352 B | 72.31% | 124.41 | 342.10 | Yes |
| `english_1mb.txt` | 1,048,576 B | 570,501 B | 45.59% | 225.27 | 573.57 | Yes |
| `telemetry_100kb.csv` | 102,417 B | 53,207 B | 48.05% | 17.78 | 52.73 | Yes |
| `records_100kb.json` | 102,400 B | 59,310 B | 42.08% | 16.72 | 59.12 | Yes |
| `random_1mb.bin` | 1,048,576 B | 1,050,952 B | -0.23% | 168.66 | 1013.67 | Yes |

## Screenshots
- [Overview Dashboard](docs/screenshots/01_overview_desktop.png)
- [File Compression Results (UTF-8)](docs/screenshots/e2e_01_utf8_compression_success.png)
- [File Decompression (SHA-256 Verified)](docs/screenshots/e2e_02_utf8_decompression_verified.png)
- [Huffman Visualizer](docs/screenshots/03_huffman_visualizer.png)
- [Text Playground](docs/screenshots/04_text_playground.png)
- [Performance Lab](docs/screenshots/05_performance_lab.png)
- [Mobile Responsive View (375×812)](docs/screenshots/06_mobile_view.png)

## Limitations
- Static two-pass Huffman coding does not exploit multi-byte dictionary patterns (unlike LZ77/DEFLATE).
- Very small or high-entropy files (near 8 bits/byte) expand slightly due to `.clab` container metadata overhead.
- SHA-256 verifies data integrity against corruption; it does not provide cryptographic authentication or encryption.
