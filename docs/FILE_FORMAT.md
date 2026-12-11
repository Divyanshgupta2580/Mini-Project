# `.clab` Binary Container Format Specification (Version 1)

## 1. Overview
The `.clab` format is a self-contained, versioned binary container designed for lossless Huffman-compressed files. It stores all metadata required for independent decompression without relying on external files, in-memory state, or unsafe serialization formats (such as `pickle`).

- **File Extension:** `.clab`
- **Byte Ordering:** Big-Endian (`>` in Python `struct`) for all multi-byte integers.
- **Minimum Valid Size:** 58 bytes (for a 0-byte empty file with an empty filename).

## 2. Binary Layout

| Offset | Field | Type / Size | Description |
|---|---|---|---|
| `0` | `magic` | `4s` (4 bytes) | Fixed ASCII magic identifier: `b"CLAB"` (`0x43 0x4C 0x41 0x42`). |
| `4` | `version` | `uint8` (1 byte) | Format version. Must be `1`. |
| `5` | `flags` | `uint8` (1 byte) | Reserved flags. Must be `0` in version 1. |
| `6` | `fn_len` | `uint16` (2 bytes) | Byte length `L` of the UTF-8 filename (`0 <= L <= 255`). |
| `8` | `filename` | `L` bytes | Sanitized UTF-8 original basename (no directory paths or control chars). |
| `8 + L` | `orig_size` | `uint64` (8 bytes) | Original uncompressed file size in bytes (`N`). |
| `16 + L` | `distinct_count` | `uint16` (2 bytes) | Number of distinct byte symbols `k` (`0 <= k <= 256`). |
| `18 + L` | `freq_table` | `k * 9` bytes | `k` entries, each `(symbol: uint8, frequency: uint64)`. |
| `18 + L + 9k` | `bit_length` | `uint64` (8 bytes) | Exact number of valid Huffman-encoded bits `B` in the payload. |
| `26 + L + 9k` | `sha256` | `32s` (32 bytes) | Raw SHA-256 digest of the original uncompressed bytes. |
| `58 + L + 9k` | `payload` | `ceil(B / 8)` bytes | MSB-first packed Huffman bitstream, padded with `0` bits in the final byte. |

## 3. Validation Rules
`core/container.py` enforces the following rules before allocating output buffers or decoding:
1. Total buffer length must be at least 58 bytes.
2. `magic == b"CLAB"`, `version == 1`, and `flags == 0`.
3. `fn_len <= 255` and `filename` must decode as valid UTF-8, sanitized to a safe basename.
4. `orig_size <= max_output_size` (default 50 MiB safety limit).
5. `distinct_count <= 256`; if `orig_size == 0`, `distinct_count` must be `0`; if `orig_size > 0`, `distinct_count >= 1`.
6. No duplicate symbols in `freq_table`; every symbol frequency must be `>= 1`; `sum(frequencies) == orig_size`.
7. If `orig_size == 0`, `bit_length` must be `0`. If `orig_size > 0`, `bit_length >= orig_size`.
8. Remaining payload bytes must equal `ceil(bit_length / 8)` exactly (rejects both truncated payloads and trailing garbage).
9. If `bit_length % 8 != 0`, all unused least-significant padding bits in the final payload byte (`payload[-1] & ((1 << (8 - (bit_length % 8))) - 1)`) MUST be `0`; non-zero padding bits are rejected.
10. Post-decoding, reconstructed byte length, byte frequency table, and SHA-256 digest must match the header.

> **Security & Integrity Scope:** Container structure, length bounds, and padding bits are independently validated by `core/container.py` and `core/bitstream.py`. The stored SHA-256 digest verifies the integrity of the reconstructed file's contents against accidental corruption; it does not provide cryptographic authentication (HMAC) or encryption.
