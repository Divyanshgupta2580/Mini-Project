# CompressLab Screenshot Index

All screenshots were captured directly from the live local CompressLab web application (`http://127.0.0.1:8765`) running in Chrome.

| # | Filename | Dimensions | SHA-256 (12-char) | Viewport / Context | Caption & Purpose |
|---|---|---|---|---|---|
| 1 | `01_overview_desktop.png` | 2352 × 1956 | `0709033b1f52` | Desktop (`1280×800`, full-page) | Overview dashboard showing entry points, session stats, and lossless workflow. |
| 2 | `02_file_compression.png` | 2352 × 1186 | `4bf674ff903c` | Desktop (`1280×800`) | File Compression upload dropzone before processing. |
| 3 | `03_huffman_visualizer.png` | 2352 × 2998 | `3b32304b5b1d` | Desktop (`1280×800`, full-page) | Huffman Visualizer with frequency table, prefix-free codes, and SVG tree. |
| 4 | `04_text_playground.png` | 2352 × 4508 | `39967180eb3d` | Desktop (`1280×800`, full-page) | Text Playground showing UTF-8 bytes, bitstring, and container vs payload comparison. |
| 5 | `05_performance_lab.png` | 2352 × 1736 | `16e8c0f798b3` | Desktop (`1280×800`) | Performance Lab with SVG charts and verified bundled dataset results. |
| 6 | `06_mobile_view.png` | 375 × 812 | `a95eda5706fa` | Mobile (`375×812`, DPR 1.0) | Genuine mobile responsive layout showing single-column cards and hamburger menu. |
| 7 | `07_documentation_page.png` | 2352 × 2236 | `83ba2ca98cc6` | Desktop (`1280×800`, full-page) | Built-in Project Documentation page. |
| 8 | `08_file_decompression.png` | 2940 × 1484 | `d29921df783e` | Desktop (`1280×800`) | File Decompression `.clab` upload interface. |
| 9 | `09_visualizer_merge_step.png` | 2352 × 2916 | `f8a06d4437e6` | Desktop (`1280×800`, full-page) | Huffman Visualizer Step 2 / 7 showing `Merged 'M' (1) + 'V' (1) -> Node#9 (2)` and min-heap state. |
| 10 | `10_mobile_drawer.png` | 375 × 812 | `7c0dda848ebe` | Mobile (`375×812`, DPR 1.0) | Mobile navigation drawer opened via the top-left menu button. |

*Note:* Interactive browser screenshots of live file-upload compression results, verified decompression results, and corrupted-container upload rejection could not be captured via browser MCP because `upload_file` is blocked by the MCP workspace-root security policy; manual verification steps are documented in `AUDIT_02_REPORT.md` and `FINAL_AUDIT_REPORT.md`.
