# CompressLab System Architecture

## 1. High-Level Architecture
CompressLab follows a clean, offline, three-layer architecture built exclusively with Python 3 standard library modules and Vanilla HTML5/CSS3/JavaScript:

```
+-------------------------------------------------------------------+
|                   Frontend (HTML5 / CSS3 / JS)                    |
|  Overview | Compress | Decompress | Visualizer | Playground | Lab |
+---------------------------------+---------------------------------+
                                  | HTTP (JSON + Base64) on 127.0.0.1
+---------------------------------v---------------------------------+
|                Local HTTP Server (server.py, run.py)              |
|  GET /api/health  GET /api/datasets  POST /api/compress           |
|  POST /api/decompress  POST /api/analyze  POST /api/playground      |
+---------------------------------+---------------------------------+
                                  | In-memory byte buffers
+---------------------------------v---------------------------------+
|                     Core Engine Package (core/)                   |
|  huffman.py | bitstream.py | container.py | analytics.py          |
|  compressor.py | decompressor.py | errors.py                      |
+-------------------------------------------------------------------+
```

## 2. Module Responsibilities
- `core/huffman.py`: Byte frequency histogram (`0..255`), deterministic `heapq` min-heap tree builder, prefix-free code assignment, and step-by-step trace capture.
- `core/bitstream.py`: MSB-first bit-level packing (`BitWriter`, `encode_bytes`) and exact-bit unpacking (`BitReader`, `decode_bytes`).
- `core/container.py`: Binary `.clab` header serialization, strict validation, and filename sanitization.
- `core/analytics.py`: Compression ratio, space saved (%), average code length, and Shannon entropy calculations.
- `core/compressor.py` & `core/decompressor.py`: End-to-end compression and SHA-256-verified decompression pipelines timed with `time.perf_counter()`.
- `server.py`: `ThreadingHTTPServer` serving `frontend/` static assets and JSON/Base64 APIs with a 10 MiB original-file upload limit (`max_upload_bytes`), a `10 MiB + 2,617 B` compressed-container upload limit (`max_container_bytes`), and a 50 MiB decompressed safety cap (`max_decompressed_bytes`).
- `frontend/`: Responsive light-mode laboratory UI with inline SVG tree rendering and charts.

## 3. API Contracts
- `GET /api/health`: Returns server status, `.clab` format version, `max_upload_bytes`, `max_container_bytes`, and `max_decompressed_bytes`.
- `GET /api/datasets`: Lists built-in synthetic benchmark datasets for Performance Lab.
- `POST /api/compress`: Accepts `{filename, data_base64, include_trace}`. Enforces `max_upload_bytes`. Returns `.clab` container (Base64), `compressed_size`, `header_size`, `payload_size`, `transport_base64_size`, metrics, SHA-256, and optional `trace` (note: optional visualization trace generation adds per-step heap snapshots beyond core $O(k \log k)$ compression).
- `POST /api/decompress`: Accepts `{filename, data_base64}`. Enforces `max_container_bytes` (so any valid container produced from an accepted original file can be decompressed), validates `.clab` structure and padding, verifies SHA-256, and returns restored file (Base64) and `restored_filename`.
- `POST /api/analyze`: Accepts `{dataset_id}` or `{filename, data_base64}`. Runs both compression and decompression, returning verified round-trip metrics.
- `POST /api/playground`: Accepts `{text}`. Encodes UTF-8 text, returns byte array, bitstring preview, fixed-length vs Huffman vs `.clab` comparison, decoded text, and tree trace.
