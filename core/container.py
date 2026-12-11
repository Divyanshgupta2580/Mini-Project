"""Binary .clab container serialization and validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath, PureWindowsPath
import struct

from core.errors import ContainerFormatError, SizeLimitError

MAGIC = b"CLAB"
FORMAT_VERSION = 1
DEFAULT_FLAGS = 0
MAX_FILENAME_BYTES = 255
DEFAULT_MAX_DECOMPRESSED_SIZE = 50 * 1024 * 1024  # 50 MiB safety cap

# Header fixed prefix: magic(4s) + version(B) + flags(B) + fn_len(H) = 8 bytes
_PREFIX_STRUCT = struct.Struct(">4sBBH")
# Metadata after filename: orig_size(Q) + distinct_count(H) = 10 bytes
_META_STRUCT = struct.Struct(">QH")
# Frequency entry: symbol(B) + frequency(Q) = 9 bytes
_FREQ_ENTRY_STRUCT = struct.Struct(">BQ")
# Footer of header before payload: bit_len(Q) + sha256(32s) = 40 bytes
_TRAILER_STRUCT = struct.Struct(">Q32s")

# Maximum possible .clab v1 header size: fixed 58 + 255 filename + 256 * 9 frequency table
MAX_HEADER_BYTES = (
    _PREFIX_STRUCT.size
    + MAX_FILENAME_BYTES
    + _META_STRUCT.size
    + (256 * _FREQ_ENTRY_STRUCT.size)
    + _TRAILER_STRUCT.size
)


@dataclass(frozen=True)
class ClabHeader:
    """Parsed and validated metadata from a .clab container."""

    version: int
    flags: int
    filename: str
    original_size: int
    distinct_count: int
    freq_table: dict[int, int]
    bit_length: int
    sha256: bytes
    header_size: int


def sanitize_filename(raw_name: str | None, fallback: str = "restored.bin") -> str:
    """Sanitize a filename so it is a safe, bounded basename without path traversal."""
    if not raw_name:
        return fallback

    # Strip any Windows or POSIX directory components
    name = raw_name.replace("\\", "/")
    name = PureWindowsPath(name).name
    name = PurePosixPath(name).name

    # Remove control characters and null bytes, and disallow traversal names
    cleaned_chars = [ch for ch in name if ord(ch) >= 32 and ch not in ('/', '\\', '\x7f')]
    cleaned = "".join(cleaned_chars).strip()

    if not cleaned or cleaned in {".", ".."}:
        return fallback

    # Bound to MAX_FILENAME_BYTES in UTF-8 without splitting multibyte chars
    encoded = cleaned.encode("utf-8")
    if len(encoded) > MAX_FILENAME_BYTES:
        encoded = encoded[:MAX_FILENAME_BYTES]
        while True:
            try:
                cleaned = encoded.decode("utf-8")
                break
            except UnicodeDecodeError:
                encoded = encoded[:-1]
        if not cleaned:
            return fallback

    return cleaned


def serialize_container(
    filename: str,
    original_size: int,
    freq_table: dict[int, int],
    bit_length: int,
    sha256_digest: bytes,
    payload: bytes,
) -> tuple[bytes, int]:
    """Serialize metadata and packed Huffman payload into a .clab binary container.

    Returns (container_bytes, header_size).
    """
    if len(sha256_digest) != 32:
        raise ValueError("SHA-256 digest must be exactly 32 bytes")

    safe_name = sanitize_filename(filename, fallback="input.bin")
    fn_bytes = safe_name.encode("utf-8")
    distinct_count = len(freq_table)

    sorted_freq = sorted(freq_table.items(), key=lambda x: x[0])

    parts = [
        _PREFIX_STRUCT.pack(MAGIC, FORMAT_VERSION, DEFAULT_FLAGS, len(fn_bytes)),
        fn_bytes,
        _META_STRUCT.pack(original_size, distinct_count),
    ]
    for sym, freq in sorted_freq:
        parts.append(_FREQ_ENTRY_STRUCT.pack(sym, freq))
    parts.append(_TRAILER_STRUCT.pack(bit_length, sha256_digest))

    header_bytes = b"".join(parts)
    return header_bytes + payload, len(header_bytes)


def parse_container(
    data: bytes,
    max_output_size: int = DEFAULT_MAX_DECOMPRESSED_SIZE,
) -> tuple[ClabHeader, bytes]:
    """Parse and strictly validate a .clab binary container.

    Returns (ClabHeader, payload_bytes).
    Raises ContainerFormatError or SizeLimitError on any invalid input.
    """
    min_size = _PREFIX_STRUCT.size + _META_STRUCT.size + _TRAILER_STRUCT.size
    if len(data) < min_size:
        raise ContainerFormatError(
            f"Container too small ({len(data)} bytes); minimum valid header is {min_size} bytes."
        )

    magic, version, flags, fn_len = _PREFIX_STRUCT.unpack_from(data, 0)
    if magic != MAGIC:
        raise ContainerFormatError(
            f"Invalid magic identifier: expected {MAGIC!r}, got {magic!r}."
        )
    if version != FORMAT_VERSION:
        raise ContainerFormatError(
            f"Unsupported .clab format version {version}; only version {FORMAT_VERSION} is supported."
        )
    if flags != DEFAULT_FLAGS:
        raise ContainerFormatError(f"Unsupported container flags: {flags}.")
    if fn_len > MAX_FILENAME_BYTES:
        raise ContainerFormatError(
            f"Filename length {fn_len} exceeds maximum allowed {MAX_FILENAME_BYTES} bytes."
        )

    offset = _PREFIX_STRUCT.size
    if len(data) < offset + fn_len + _META_STRUCT.size + _TRAILER_STRUCT.size:
        raise ContainerFormatError("Truncated .clab header before metadata fields.")

    raw_fn = data[offset : offset + fn_len]
    try:
        decoded_fn = raw_fn.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ContainerFormatError("Corrupted filename metadata (invalid UTF-8).") from exc
    safe_fn = sanitize_filename(decoded_fn, fallback="restored.bin")
    offset += fn_len

    original_size, distinct_count = _META_STRUCT.unpack_from(data, offset)
    offset += _META_STRUCT.size

    if original_size > max_output_size:
        raise SizeLimitError(
            f"Declared original size ({original_size} bytes) exceeds safety limit ({max_output_size} bytes)."
        )

    if distinct_count > 256:
        raise ContainerFormatError(
            f"Invalid distinct byte count {distinct_count}; must be between 0 and 256."
        )
    if original_size == 0 and distinct_count != 0:
        raise ContainerFormatError("Empty file container cannot have non-zero distinct symbol count.")
    if original_size > 0 and distinct_count == 0:
        raise ContainerFormatError("Non-empty file container must have at least 1 distinct symbol.")

    freq_bytes_needed = distinct_count * _FREQ_ENTRY_STRUCT.size
    if len(data) < offset + freq_bytes_needed + _TRAILER_STRUCT.size:
        raise ContainerFormatError("Truncated .clab header inside frequency table.")

    freq_table: dict[int, int] = {}
    freq_sum = 0
    for _ in range(distinct_count):
        sym, freq = _FREQ_ENTRY_STRUCT.unpack_from(data, offset)
        offset += _FREQ_ENTRY_STRUCT.size
        if sym in freq_table:
            raise ContainerFormatError(f"Duplicate symbol {sym} in frequency table.")
        if freq == 0:
            raise ContainerFormatError(f"Symbol {sym} has invalid zero frequency.")
        freq_table[sym] = freq
        freq_sum += freq

    if freq_sum != original_size:
        raise ContainerFormatError(
            f"Frequency table sum ({freq_sum}) does not match declared original size ({original_size})."
        )

    bit_length, sha256_digest = _TRAILER_STRUCT.unpack_from(data, offset)
    offset += _TRAILER_STRUCT.size

    if original_size == 0 and bit_length != 0:
        raise ContainerFormatError("Empty file container must have 0 encoded bits.")
    if original_size > 0 and bit_length < original_size:
        raise ContainerFormatError(
            f"Invalid bit length {bit_length} for {original_size}-byte file (minimum is 1 bit/byte)."
        )

    expected_payload_bytes = (bit_length + 7) // 8
    actual_payload = data[offset:]
    if len(actual_payload) < expected_payload_bytes:
        raise ContainerFormatError(
            f"Truncated payload: expected {expected_payload_bytes} bytes for {bit_length} bits, got {len(actual_payload)}."
        )
    if len(actual_payload) > expected_payload_bytes:
        raise ContainerFormatError(
            f"Unexpected trailing bytes in payload: expected {expected_payload_bytes} bytes, got {len(actual_payload)}."
        )

    rem_bits = bit_length % 8
    if rem_bits != 0 and expected_payload_bytes > 0:
        unused_mask = (1 << (8 - rem_bits)) - 1
        if (actual_payload[-1] & unused_mask) != 0:
            raise ContainerFormatError(
                "Invalid .clab payload: non-zero unused padding bits in final byte."
            )

    header = ClabHeader(
        version=version,
        flags=flags,
        filename=safe_fn,
        original_size=original_size,
        distinct_count=distinct_count,
        freq_table=freq_table,
        bit_length=bit_length,
        sha256=sha256_digest,
        header_size=offset,
    )
    return header, actual_payload
