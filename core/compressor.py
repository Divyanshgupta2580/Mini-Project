"""High-level Huffman compression pipeline."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import time
from typing import Any

from core.analytics import (
    compute_average_code_length,
    compute_compression_ratio,
    compute_entropy,
    compute_space_saved_pct,
)
from core.bitstream import encode_bytes
from core.container import sanitize_filename, serialize_container
from core.huffman import build_huffman_tree, count_frequencies


@dataclass
class CompressionResult:
    """Complete result and metrics from compressing raw bytes into .clab format."""

    original_filename: str
    output_filename: str
    original_size: int
    compressed_size: int
    header_size: int
    payload_size: int
    encoded_bit_length: int
    distinct_symbols: int
    compression_ratio: float
    space_saved_pct: float
    payload_only_ratio: float
    payload_only_saved_pct: float
    average_code_length: float
    shannon_entropy: float
    sha256_hex: str
    elapsed_ms: float
    freq_table: dict[int, int]
    codes: dict[int, str]
    container_bytes: bytes
    trace: dict[str, Any] | None = None


def compress_bytes(
    data: bytes,
    filename: str = "input.bin",
    include_trace: bool = False,
) -> CompressionResult:
    """Compress arbitrary bytes into a self-contained .clab container."""
    start = time.perf_counter()

    safe_name = sanitize_filename(filename, fallback="input.bin")
    sha256_digest = hashlib.sha256(data).digest()
    sha256_hex = sha256_digest.hex()
    original_size = len(data)

    freq_table = count_frequencies(data)
    _, codes, trace = build_huffman_tree(freq_table, record_steps=include_trace)
    payload_bytes, bit_length = encode_bytes(data, codes)

    container_bytes, header_size = serialize_container(
        filename=safe_name,
        original_size=original_size,
        freq_table=freq_table,
        bit_length=bit_length,
        sha256_digest=sha256_digest,
        payload=payload_bytes,
    )

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    compressed_size = len(container_bytes)
    payload_size = len(payload_bytes)

    return CompressionResult(
        original_filename=safe_name,
        output_filename=f"{safe_name}.clab",
        original_size=original_size,
        compressed_size=compressed_size,
        header_size=header_size,
        payload_size=payload_size,
        encoded_bit_length=bit_length,
        distinct_symbols=len(freq_table),
        compression_ratio=compute_compression_ratio(original_size, compressed_size),
        space_saved_pct=compute_space_saved_pct(original_size, compressed_size),
        payload_only_ratio=compute_compression_ratio(original_size, payload_size),
        payload_only_saved_pct=compute_space_saved_pct(original_size, payload_size),
        average_code_length=compute_average_code_length(freq_table, codes, original_size),
        shannon_entropy=compute_entropy(freq_table, original_size),
        sha256_hex=sha256_hex,
        elapsed_ms=elapsed_ms,
        freq_table=freq_table,
        codes=codes,
        container_bytes=container_bytes,
        trace=trace,
    )
