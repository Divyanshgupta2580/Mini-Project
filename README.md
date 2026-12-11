# CompressLab

**Compress smarter. Understand every bit.**

*Design and Implementation of a File Compression and Decompression System Using Huffman Coding* — an offline B.Tech CSE (AI/ML) mini project built purely with Python 3 standard library, HTML5, CSS3, and Vanilla JavaScript.

## Features
- **From-Scratch Huffman Engine:** Byte-level (0–255) frequency analysis, deterministic `heapq` min-heap construction, prefix-free code generation, and MSB-first bit packing.
- **Custom `.clab` Binary Container:** Versioned binary format storing magic bytes, sanitized filename, original size, symbol frequency table, exact bit length, SHA-256 digest, and packed payload.
- **Independent Decompression & Verification:** Rebuilds the Huffman tree solely from `.clab` metadata, enforces size/format bounds, and verifies byte-for-byte SHA-256 integrity.
- **Interactive Algorithm Laboratory (7 Pages):** Overview, File Compression, File Decompression, Step-by-Step Huffman Visualizer (SVG), Text Playground, Performance Lab (SVG charts + CSV export), and Project Documentation.

## Technology Stack
- **Backend:** Python 3 (`heapq`, `collections`, `struct`, `hashlib`, `json`, `base64`, `http.server`, `unittest`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Inline SVG (zero external dependencies or CDNs)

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

### 4. Run Benchmarks
```bash
python3 benchmarks/run_benchmarks.py
```

## Architecture & Algorithm
- **Frequency Counting:** $O(n)$ single pass over $n$ input bytes.
- **Tree Construction:** $O(k \log k)$ using a binary min-heap over $k \le 256$ distinct byte symbols with deterministic `(freq, order_id)` tie-breaking.
- **Bitwise Encoding/Decoding:** Proportional to total encoded bits $B = \sum f_i L_i$.
- See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/ALGORITHMS.md](docs/ALGORITHMS.md), and [docs/FILE_FORMAT.md](docs/FILE_FORMAT.md).

## Measured Performance (Selected Benchmarks)

| Dataset | Original | `.clab` Size | Savings | Compress (ms) | Decompress (ms) | Verified |
|---|---:|---:|---:|---:|---:|---|
| `repetitive_1mb.txt` | 1,048,576 B | 290,352 B | 72.31% | 124.41 | 342.10 | Yes |
| `english_1mb.txt` | 1,048,576 B | 570,501 B | 45.59% | 225.27 | 573.57 | Yes |
| `telemetry_100kb.csv` | 102,417 B | 53,207 B | 48.05% | 17.78 | 52.73 | Yes |
| `random_1mb.bin` | 1,048,576 B | 1,050,952 B | -0.23% | 168.66 | 1013.67 | Yes |

## Screenshots
- [Overview](docs/screenshots/01_overview_desktop.png)
- [Huffman Visualizer](docs/screenshots/03_huffman_visualizer.png)
- [Text Playground](docs/screenshots/04_text_playground.png)
- [Performance Lab](docs/screenshots/05_performance_lab.png)
- [Mobile View](docs/screenshots/06_mobile_view.png)

## Limitations
- Static two-pass Huffman coding does not exploit multi-byte dictionary patterns (unlike LZ77/DEFLATE).
- Very small or high-entropy files (near 8 bits/byte) expand slightly due to `.clab` container metadata overhead.
- Default upload limit is 10 MiB for responsive in-memory browser processing.
