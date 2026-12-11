# CompressLab Benchmark Summary

- **Command Executed:** `python3 benchmarks/run_benchmarks.py`
- **Test Environment:** Python 3.14.6 on Darwin arm64
- **Repetitions per Dataset:** 3
- **Time Aggregation Method:** Arithmetic mean (`statistics.mean`) of `time.perf_counter()` elapsed milliseconds across 3 repetitions.
- **Integrity Verification:** 17 / 17 datasets verified (`sha256_verified = True`, byte-for-byte match).
- **CSV Source:** [BENCHMARK_RESULTS.csv](BENCHMARK_RESULTS.csv)

## Complete Measured Results (17 Datasets)

| Dataset | Type | Original (B) | Compressed (B) | Header (B) | Payload (B) | Ratio | Savings (%) | Avg Len (b/B) | Entropy (b/B) | Comp (ms) | Decomp (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `repetitive_1kb.txt` | repetitive_text | 1,024 | 405 | 121 | 284 | 2.5284x | 60.45% | 2.2139 | 2.1813 | 0.185 | 0.354 |
| `repetitive_10kb.txt` | repetitive_text | 10,240 | 2,957 | 122 | 2,835 | 3.4630x | 71.12% | 2.2142 | 2.1818 | 1.295 | 3.270 |
| `repetitive_100kb.txt` | repetitive_text | 102,400 | 28,466 | 123 | 28,343 | 3.5973x | 72.20% | 2.2143 | 2.1820 | 14.724 | 32.877 |
| `repetitive_1mb.txt` | repetitive_text | 1,048,576 | 290,352 | 121 | 290,231 | 3.6114x | 72.31% | 2.2143 | 2.1820 | 123.205 | 314.176 |
| `english_1kb.txt` | natural_language | 1,024 | 936 | 379 | 557 | 1.0940x | 8.59% | 4.3506 | 4.3215 | 0.263 | 0.607 |
| `english_10kb.txt` | natural_language | 10,240 | 5,947 | 380 | 5,567 | 1.7219x | 41.92% | 4.3492 | 4.3184 | 1.689 | 5.367 |
| `english_100kb.txt` | natural_language | 102,400 | 56,058 | 381 | 55,677 | 1.8267x | 45.26% | 4.3497 | 4.3187 | 16.475 | 53.364 |
| `english_1mb.txt` | natural_language | 1,048,576 | 570,501 | 379 | 570,122 | 1.8380x | 45.59% | 4.3497 | 4.3186 | 164.328 | 543.923 |
| `telemetry_10kb.csv` | structured_csv | 10,240 | 5,662 | 391 | 5,271 | 1.8085x | 44.71% | 4.1180 | 4.0787 | 1.855 | 5.301 |
| `telemetry_100kb.csv` | structured_csv | 102,400 | 53,197 | 392 | 52,805 | 1.9249x | 48.05% | 4.1254 | 4.0780 | 17.338 | 65.167 |
| `records_10kb.json` | structured_json | 10,240 | 6,235 | 426 | 5,809 | 1.6423x | 39.11% | 4.5376 | 4.5169 | 2.857 | 6.277 |
| `records_100kb.json` | structured_json | 102,400 | 59,310 | 436 | 58,874 | 1.7265x | 42.08% | 4.5995 | 4.5694 | 16.491 | 56.980 |
| `uniform_10kb.bin` | uniform_bytes | 10,240 | 12,618 | 2,378 | 10,240 | 0.8115x | -23.22% | 8.0000 | 8.0000 | 2.163 | 9.227 |
| `uniform_100kb.bin` | uniform_bytes | 102,400 | 104,779 | 2,379 | 102,400 | 0.9773x | -2.32% | 8.0000 | 8.0000 | 16.806 | 88.737 |
| `random_10kb.bin` | pseudorandom_seed42 | 10,240 | 12,616 | 2,377 | 10,239 | 0.8117x | -23.20% | 7.9987 | 7.9816 | 2.523 | 9.626 |
| `random_100kb.bin` | pseudorandom_seed42 | 102,400 | 104,778 | 2,378 | 102,400 | 0.9773x | -2.32% | 8.0000 | 7.9982 | 16.773 | 89.686 |
| `random_1mb.bin` | pseudorandom_seed42 | 1,048,576 | 1,050,952 | 2,376 | 1,048,576 | 0.9977x | -0.23% | 8.0000 | 7.9998 | 168.644 | 918.009 |

## Key Observations
1. **Shannon Bound Confirmed:** On every dataset, $H(X) \le L < H(X) + 1$ holds (for example, `english_1mb.txt` has $H = 4.3186$ bits/byte and $L = 4.3497$ bits/byte).
2. **Header Amortization:** At 1 KB (`english_1kb.txt`), the 379-byte `.clab` header limits savings to `8.59%`, whereas at 1 MB (`english_1mb.txt`), the same 379-byte header is negligible and savings reach `45.59%`.
3. **High-Entropy Behavior:** Uniform and pseudorandom streams ($H \approx 8.0$ bits/byte) produce 8-bit average codewords (`payload_bytes == original_bytes`) and expand solely by the 256-entry `.clab` header (~2,376–2,379 bytes).
4. **Throughput Scaling:** Both compression (~6.2–8.5 MB/s) and decompression (~1.1–3.3 MB/s) scale linearly with input size $n$.
