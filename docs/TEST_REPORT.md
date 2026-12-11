# CompressLab Automated Test Report

- **Test Runner:** `python3 -m unittest discover -s tests -v`
- **Python Version:** 3.14.6
- **Total Automated Unit/Integration Tests:** 46
- **Result:** 46 passed, 0 failed, 0 skipped (elapsed: 3.852s)

## Unit & Integration Test Suite Breakdown (`unittest`)

| Test Module | Cases | Coverage |
|---|---:|---|
| `tests/test_huffman.py` | 6 | Empty table, single symbol `"0"`, equal-frequency prefix-free codes, deterministic tie-breaking, full 0–255 byte alphabet, arbitrary byte frequency counting. |
| `tests/test_bitstream.py` | 6 | Non-byte-aligned MSB-first `BitWriter`/`BitReader`, insufficient bytes error, non-byte-aligned Huffman round-trip, mid-codeword truncation rejection, corrupted single-symbol bit rejection, non-zero unused padding bit rejection. |
| `tests/test_roundtrip.py` | 13 | Empty file, 1-byte file, repeated single symbol, plain English, Hindi/emoji UTF-8, equal-frequency bytes, all 256 byte values, pseudorandom binary, repetitive data (>50% savings), CSV & JSON, BMP binary image, already-compressed zlib fixture, independent subprocess decompression. |
| `tests/test_container.py` | 12 | Small buffer rejection, invalid magic, unsupported version, unsupported flags, truncated payload, trailing garbage, SHA-256 mismatch, frequency sum mismatch, oversized declared output, malicious filename sanitization, non-zero padding bits in single- and multi-symbol containers. |
| `tests/test_api.py` | 8 | `GET /api/health`, `GET /api/datasets`, `POST /api/compress` + `POST /api/decompress` round-trip, `POST /api/playground`, `POST /api/analyze`, HTTP 413 oversized upload rejection, HTTP 400 corrupted `.clab` rejection, 4096-byte uniform container decompression (`CLAB-01`), default 10 MiB boundary round-trip. |
| `tests/test_benchmarks.py` | 1 | Syntactic validation of generated JSON (`json.loads`) and CSV (consistent 5-column rows) benchmark datasets (`CLAB-04`). |

## Additional Deterministic Algorithm Verification (Separate from `unittest`)
- **Cases Executed:** 288 (8 alphabet sizes `[1, 2, 3, 5, 16, 64, 128, 256]` × 9 input lengths `[1, 2, 7, 8, 9, 31, 256, 1000, 4096]` × 4 repetitions, fixed seed `20261211`).
- **Result:** 288 / 288 passed (verified byte-for-byte round-trip, prefix-free codes, deterministic `.clab` bytes, and `encoded_bit_length == sum(freq * len(code))`).
