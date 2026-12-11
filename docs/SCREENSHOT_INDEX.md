# CompressLab Screenshot Index

All screenshots were captured directly from the live local CompressLab web application (`http://127.0.0.1:8765`) running in Chrome.

| # | Filename | Caption | Purpose in Academic Report |
|---|---|---|---|
| 1 | `01_overview_desktop.png` | Overview Dashboard (1280×800) | Demonstrates application entry point, session statistics, and lossless workflow summary (Chapter 3 / Chapter 4). |
| 2 | `02_file_compression.png` | File Compression Upload Interface | Shows drag-and-drop file upload, 10 MiB limit notice, and trace capture toggle before processing (Chapter 4). |
| 3 | `03_huffman_visualizer.png` | Huffman Visualizer & SVG Tree | Displays initial frequencies, prefix-free binary codes, and the full SVG binary tree with `0`/`1` edge labels (Chapter 4). |
| 4 | `04_text_playground.png` | Text Playground with Verified Results | Illustrates UTF-8 byte array, fixed-length vs Huffman vs `.clab` container size comparison, bitstring, and decoded match (Chapter 4 / Chapter 5). |
| 5 | `05_performance_lab.png` | Performance Lab with SVG Charts & Table | Presents measured compression/decompression experiments, entropy vs average code length chart, and `Verified` badges (Chapter 5). |
| 6 | `06_mobile_view.png` | Mobile Responsive Layout (375×812) | Demonstrates responsive CSS grid stacking and mobile navigation drawer without horizontal overflow (Chapter 4). |
| 7 | `07_documentation_page.png` | Project Documentation Page | Shows built-in educational reference covering Huffman coding, min-heaps, complexity, and `.clab` format (Chapter 3 / Chapter 4). |
| 8 | `08_file_decompression.png` | File Decompression Interface | Shows `.clab` container upload interface and SHA-256 verification readiness (Chapter 4). |
| 9 | `09_visualizer_merge_step.png` | Huffman Visualizer Min-Heap Merge Step (Step 2 / 7) | Demonstrates step-by-step greedy merging (`Merged 'M' (1) + 'V' (1) -> Node#9 (2)`) and highlighted min-heap state (Chapter 3 / Chapter 4). |

*Note:* Interactive browser file upload (`upload_file`) for live compression/decompression screenshots was blocked by the browser MCP workspace-root security policy; manual browser verification instructions are provided in `FINAL_AUDIT_REPORT.md`.
