"""Information-theoretic and compression performance metrics."""

from __future__ import annotations

import math


def compute_entropy(freq_table: dict[int, int], total_bytes: int) -> float:
    """Compute Shannon entropy H(X) in bits per byte: -sum(p_i * log2(p_i))."""
    if total_bytes <= 0 or not freq_table:
        return 0.0
    entropy = 0.0
    for count in freq_table.values():
        if count > 0:
            p = count / total_bytes
            entropy -= p * math.log2(p)
    return entropy


def compute_average_code_length(
    freq_table: dict[int, int],
    codes: dict[int, str],
    total_bytes: int,
) -> float:
    """Compute average Huffman code length L = sum(p_i * len(code_i)) in bits/byte."""
    if total_bytes <= 0 or not freq_table:
        return 0.0
    avg_len = 0.0
    for sym, count in freq_table.items():
        p = count / total_bytes
        avg_len += p * len(codes[sym])
    return avg_len


def compute_compression_ratio(original_size: int, compressed_size: int) -> float:
    """Compression ratio = Original file size / Compressed file size."""
    if original_size <= 0 or compressed_size <= 0:
        return 0.0
    return original_size / compressed_size


def compute_space_saved_pct(original_size: int, compressed_size: int) -> float:
    """Space saved (%) = (1 - Compressed file size / Original file size) * 100."""
    if original_size <= 0:
        return 0.0
    return (1.0 - (compressed_size / original_size)) * 100.0
