"""Reproducible benchmark suite for CompressLab."""

from __future__ import annotations

import csv
from pathlib import Path
import platform
import random
import statistics
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core import compress_bytes, decompress_bytes

DATASETS_DIR = PROJECT_ROOT / "benchmarks" / "datasets"
RESULTS_CSV = PROJECT_ROOT / "docs" / "BENCHMARK_RESULTS.csv"


def _make_repetitive(size: int) -> bytes:
    pattern = b"AAAABBBBCCCDDE"
    return (pattern * ((size // len(pattern)) + 1))[:size]


def _make_english_prose(size: int) -> bytes:
    para = (
        b"Huffman coding is a greedy algorithm for lossless data compression that assigns "
        b"shorter prefix-free binary codewords to frequent symbols and longer codewords to "
        b"rare symbols. In CompressLab, raw bytes from 0 to 255 are counted, inserted into "
        b"a binary min-heap with deterministic tie-breaking, and merged into an optimal tree. "
    )
    return (para * ((size // len(para)) + 1))[:size]


def _make_csv(size: int) -> bytes:
    header = b"id,timestamp,sensor,temperature,status\n"
    rows = []
    total = len(header)
    i = 0
    while total < size:
        row = f"{i},2026-12-11T10:{i % 60:02d}:00Z,SENS_{i % 6},{21.0 + (i % 15) * 0.25:.2f},OK\n".encode(
            "utf-8"
        )
        rows.append(row)
        total += len(row)
        i += 1
    return (header + b"".join(rows))[:size]


def _make_json(size: int) -> bytes:
    rows = []
    i = 0
    while True:
        item = f'{{"id":{i},"role":"student","branch":"CSE-AIML","active":true}}'
        rows.append(item)
        joined = ("[" + ",".join(rows) + "]").encode("utf-8")
        if len(joined) >= size:
            return joined[:size]
        i += 1


def _make_uniform(size: int) -> bytes:
    block = bytes(range(256))
    return (block * ((size // 256) + 1))[:size]


def _make_pseudorandom(size: int, seed: int = 42) -> bytes:
    rng = random.Random(seed)
    return rng.randbytes(size)


def generate_datasets() -> list[tuple[str, str, Path]]:
    """Generate deterministic benchmark datasets across ~1 KB, 10 KB, 100 KB, and 1 MB."""
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("repetitive_text", "1KB", "repetitive_1kb.txt", _make_repetitive(1024)),
        ("repetitive_text", "10KB", "repetitive_10kb.txt", _make_repetitive(10240)),
        ("repetitive_text", "100KB", "repetitive_100kb.txt", _make_repetitive(102400)),
        ("repetitive_text", "1MB", "repetitive_1mb.txt", _make_repetitive(1048576)),
        ("natural_language", "1KB", "english_1kb.txt", _make_english_prose(1024)),
        ("natural_language", "10KB", "english_10kb.txt", _make_english_prose(10240)),
        ("natural_language", "100KB", "english_100kb.txt", _make_english_prose(102400)),
        ("natural_language", "1MB", "english_1mb.txt", _make_english_prose(1048576)),
        ("structured_csv", "10KB", "telemetry_10kb.csv", _make_csv(10240)),
        ("structured_csv", "100KB", "telemetry_100kb.csv", _make_csv(102400)),
        ("structured_json", "10KB", "records_10kb.json", _make_json(10240)),
        ("structured_json", "100KB", "records_100kb.json", _make_json(102400)),
        ("uniform_bytes", "10KB", "uniform_10kb.bin", _make_uniform(10240)),
        ("uniform_bytes", "100KB", "uniform_100kb.bin", _make_uniform(102400)),
        ("pseudorandom_seed42", "10KB", "random_10kb.bin", _make_pseudorandom(10240, seed=42)),
        ("pseudorandom_seed42", "100KB", "random_100kb.bin", _make_pseudorandom(102400, seed=42)),
        ("pseudorandom_seed42", "1MB", "random_1mb.bin", _make_pseudorandom(1048576, seed=42)),
    ]

    generated: list[tuple[str, str, Path]] = []
    for dtype, scale, fname, content in specs:
        path = DATASETS_DIR / fname
        path.write_bytes(content)
        generated.append((dtype, scale, path))
    return generated


def run_benchmarks(repetitions: int = 3) -> list[dict[str, object]]:
    datasets = generate_datasets()
    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    env_str = f"Python {platform.python_version()} on {platform.system()} {platform.machine()}"
    records: list[dict[str, object]] = []

    for dtype, scale, path in datasets:
        raw = path.read_bytes()
        comp_times: list[float] = []
        decomp_times: list[float] = []
        last_comp = None
        verified_all = True

        for _ in range(repetitions):
            comp = compress_bytes(raw, filename=path.name, include_trace=False)
            decomp = decompress_bytes(comp.container_bytes)
            comp_times.append(comp.elapsed_ms)
            decomp_times.append(decomp.elapsed_ms)
            last_comp = comp
            if not decomp.verified or decomp.restored_bytes != raw:
                verified_all = False

        assert last_comp is not None
        records.append(
            {
                "dataset_type": dtype,
                "size_label": scale,
                "filename": path.name,
                "original_bytes": last_comp.original_size,
                "compressed_bytes": last_comp.compressed_size,
                "header_bytes": last_comp.header_size,
                "payload_bytes": last_comp.payload_size,
                "compression_ratio": round(last_comp.compression_ratio, 4),
                "savings_pct": round(last_comp.space_saved_pct, 2),
                "avg_code_length": round(last_comp.average_code_length, 4),
                "shannon_entropy": round(last_comp.shannon_entropy, 4),
                "compress_time_ms": round(statistics.mean(comp_times), 3),
                "decompress_time_ms": round(statistics.mean(decomp_times), 3),
                "sha256_verified": verified_all,
                "repetitions": repetitions,
                "test_environment": env_str,
            }
        )

    fieldnames = list(records[0].keys())
    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return records


if __name__ == "__main__":
    rows = run_benchmarks(repetitions=3)
    print(f"Benchmarked {len(rows)} datasets -> {RESULTS_CSV}")
    for r in rows:
        print(
            f"  {r['filename']:22s} | {r['original_bytes']:7d} -> {r['compressed_bytes']:7d} B "
            f"| {r['savings_pct']:6.2f}% | comp {r['compress_time_ms']:7.2f} ms "
            f"| decomp {r['decompress_time_ms']:7.2f} ms | verified={r['sha256_verified']}"
        )
