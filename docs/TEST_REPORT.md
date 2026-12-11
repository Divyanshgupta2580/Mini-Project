# CompressLab Automated Test Report

- **Test Runner:** `python3 -m unittest discover -s tests -v`
- **Python Version:** 3.14.6
- **Total Test Cases:** 40
- **Result:** 40 passed, 0 failed, 0 skipped (elapsed: 0.642s)

## Test Suite Breakdown

| Test Module | Cases | Coverage |
|---|---:|---|
| `tests/test_huffman.py` | 6 | Empty table, single symbol `"0"`, equal-frequency prefix-free codes, deterministic tie-breaking, full 0–255 byte alphabet, arbitrary byte frequency counting. |
| `tests/test_bitstream.py` | 5 | Non-byte-aligned MSB-first `BitWriter`/`BitReader`, insufficient bytes error, non-byte-aligned Huffman round-trip, mid-codeword truncation rejection, corrupted single-symbol bit rejection. |
| `tests/test_roundtrip.py` | 13 | Empty file, 1-byte file, repeated single symbol, plain English, Hindi/emoji UTF-8, equal-frequency bytes, all 256 byte values, pseudorandom binary, repetitive data (>50% savings), CSV & JSON, BMP binary image, already-compressed zlib fixture, independent subprocess decompression. |
| `tests/test_container.py` | 10 | Small buffer rejection, invalid magic, unsupported version, unsupported flags, truncated payload, trailing garbage, SHA-256 mismatch, frequency sum mismatch, oversized declared output, malicious filename sanitization (`../`, `C:\...`, null bytes, >255 UTF-8 bytes). |
| `tests/test_api.py` | 6 | `GET /api/health`, `GET /api/datasets`, `POST /api/compress` + `POST /api/decompress` round-trip, `POST /api/playground`, `POST /api/analyze`, HTTP 413 oversized upload rejection, HTTP 400 corrupted `.clab` rejection. |
