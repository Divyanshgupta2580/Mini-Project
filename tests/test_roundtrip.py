"""End-to-end lossless round-trip tests across diverse file types and edge cases."""

import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import zlib

from core import compress_bytes, decompress_bytes

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestRoundTrip(unittest.TestCase):
    def _assert_roundtrip(self, data: bytes, filename: str = "sample.bin") -> None:
        comp = compress_bytes(data, filename=filename)
        decomp = decompress_bytes(comp.container_bytes)
        self.assertTrue(decomp.verified)
        self.assertEqual(decomp.restored_bytes, data)
        self.assertEqual(decomp.original_size, len(data))

    def test_empty_file(self) -> None:
        self._assert_roundtrip(b"", "empty.txt")

    def test_single_byte_file(self) -> None:
        self._assert_roundtrip(b"Z", "one.bin")

    def test_repeated_single_symbol_file(self) -> None:
        self._assert_roundtrip(b"\x7F" * 5000, "repeat.bin")

    def test_plain_english_text(self) -> None:
        text = (
            "CompressLab implements lossless Huffman coding with a binary min-heap "
            "and deterministic tie-breaking for exact restoration."
        ).encode("utf-8")
        self._assert_roundtrip(text, "english.txt")

    def test_hindi_and_unicode_utf8_text(self) -> None:
        text = "संपीड़न प्रयोगशाला — CompressLab हिंदी और यूनिकोड परीक्षण 🚀".encode("utf-8")
        self._assert_roundtrip(text, "hindi_utf8.txt")

    def test_equal_frequency_symbols(self) -> None:
        data = bytes(range(16)) * 50
        self._assert_roundtrip(data, "equal.bin")

    def test_all_256_byte_values(self) -> None:
        data = bytes(range(256)) * 10
        self._assert_roundtrip(data, "all_bytes.bin")

    def test_random_binary_data(self) -> None:
        rng = random.Random(12345)
        data = bytes(rng.randrange(256) for _ in range(4096))
        self._assert_roundtrip(data, "random.bin")

    def test_repetitive_data_achieves_positive_savings(self) -> None:
        data = b"AAAAABBBCCD" * 500
        comp = compress_bytes(data, "repetitive.txt")
        self.assertGreater(comp.space_saved_pct, 50.0)
        decomp = decompress_bytes(comp.container_bytes)
        self.assertEqual(decomp.restored_bytes, data)

    def test_csv_and_json_data(self) -> None:
        csv_data = b"id,name,score\n" + b"".join(
            f"{i},student_{i % 5},{80 + (i % 20)}\n".encode("utf-8") for i in range(100)
        )
        json_data = json.dumps(
            [{"id": i, "tag": "alpha" if i % 2 == 0 else "beta"} for i in range(100)]
        ).encode("utf-8")
        self._assert_roundtrip(csv_data, "data.csv")
        self._assert_roundtrip(json_data, "data.json")

    def test_already_compressed_binary_data(self) -> None:
        # Use zlib only to produce an already-compressed binary fixture
        fixture = zlib.compress(b"CompressLab test payload " * 200, level=9)
        self._assert_roundtrip(fixture, "fixture.zz")

    def test_bmp_image_binary_roundtrip(self) -> None:
        # Valid 16x16 24-bit uncompressed BMP image (54-byte header + 768-byte pixel array)
        width, height = 16, 16
        pixel_flat = b"".join(bytes([p, p ^ 0x55, 255 - p]) for p in range(256))
        file_size = 54 + len(pixel_flat)
        bmp_header = (
            b"BM"
            + file_size.to_bytes(4, "little")
            + (0).to_bytes(4, "little")
            + (54).to_bytes(4, "little")
            + (40).to_bytes(4, "little")
            + width.to_bytes(4, "little")
            + height.to_bytes(4, "little")
            + (1).to_bytes(2, "little")
            + (24).to_bytes(2, "little")
            + (0).to_bytes(4, "little")
            + len(pixel_flat).to_bytes(4, "little")
            + (2835).to_bytes(4, "little")
            + (2835).to_bytes(4, "little")
            + (0).to_bytes(4, "little")
            + (0).to_bytes(4, "little")
        )
        bmp_data = bmp_header + pixel_flat
        comp = compress_bytes(bmp_data, filename="gradient.bmp")
        decomp = decompress_bytes(comp.container_bytes)
        self.assertTrue(decomp.verified)
        self.assertEqual(decomp.restored_bytes, bmp_data)
        self.assertEqual(decomp.sha256_hex, comp.sha256_hex)

    def test_independent_decompression_across_process_restart(self) -> None:
        original = b"Independent process decompression test!\n" * 40
        comp = compress_bytes(original, filename="restart_test.txt")

        with tempfile.TemporaryDirectory() as tmpdir:
            clab_path = Path(tmpdir) / "test.clab"
            out_path = Path(tmpdir) / "restored.txt"
            clab_path.write_bytes(comp.container_bytes)

            script = (
                "from pathlib import Path; "
                "from core import decompress_bytes; "
                f"res = decompress_bytes(Path({str(clab_path)!r}).read_bytes()); "
                f"assert res.verified; Path({str(out_path)!r}).write_bytes(res.restored_bytes)"
            )
            proc = subprocess.run(
                [sys.executable, "-c", script],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(out_path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
