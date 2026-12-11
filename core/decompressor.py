"""High-level Huffman decompression and integrity verification pipeline."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import time

from core.bitstream import decode_bytes
from core.container import DEFAULT_MAX_DECOMPRESSED_SIZE, parse_container
from core.errors import ContainerFormatError, IntegrityError
from core.huffman import build_huffman_tree


@dataclass
class DecompressionResult:
    """Verified decompression output and metadata."""

    restored_filename: str
    original_size: int
    compressed_size: int
    header_size: int
    payload_size: int
    encoded_bit_length: int
    distinct_symbols: int
    sha256_hex: str
    verified: bool
    elapsed_ms: float
    restored_bytes: bytes


def decompress_bytes(
    container_bytes: bytes,
    max_output_size: int = DEFAULT_MAX_DECOMPRESSED_SIZE,
) -> DecompressionResult:
    """Validate a .clab container, reconstruct the Huffman tree, decode, and verify SHA-256."""
    start = time.perf_counter()

    header, payload = parse_container(container_bytes, max_output_size=max_output_size)
    root, _, _ = build_huffman_tree(header.freq_table, record_steps=False)

    try:
        restored = decode_bytes(
            payload=payload,
            total_bits=header.bit_length,
            root=root,
            expected_size=header.original_size,
        )
    except ValueError as exc:
        raise ContainerFormatError(f"Failed to decode Huffman payload: {exc}") from exc

    if len(restored) != header.original_size:
        raise IntegrityError(
            f"Size verification failed: expected {header.original_size} bytes, got {len(restored)}."
        )

    actual_freq = dict(Counter(restored))
    if actual_freq != header.freq_table:
        raise IntegrityError(
            "Frequency verification failed: reconstructed byte frequencies do not match header."
        )

    actual_sha256 = hashlib.sha256(restored).digest()
    if actual_sha256 != header.sha256:
        raise IntegrityError(
            "SHA-256 integrity verification failed: reconstructed data does not match stored digest."
        )

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return DecompressionResult(
        restored_filename=header.filename,
        original_size=header.original_size,
        compressed_size=len(container_bytes),
        header_size=header.header_size,
        payload_size=len(payload),
        encoded_bit_length=header.bit_length,
        distinct_symbols=header.distinct_count,
        sha256_hex=header.sha256.hex(),
        verified=True,
        elapsed_ms=elapsed_ms,
        restored_bytes=restored,
    )
