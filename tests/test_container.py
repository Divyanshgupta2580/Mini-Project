"""Validation and security tests for the .clab binary container."""

import struct
import unittest

from core import (
    ContainerFormatError,
    IntegrityError,
    SizeLimitError,
    compress_bytes,
    decompress_bytes,
    sanitize_filename,
)


class TestClabContainer(unittest.TestCase):
    def setUp(self) -> None:
        self.sample = b"Container validation test payload " * 10
        self.valid_clab = compress_bytes(self.sample, filename="valid.txt").container_bytes

    def test_rejects_too_small_buffer(self) -> None:
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(b"CLAB123")

    def test_rejects_invalid_magic_identifier(self) -> None:
        bad = b"NOPE" + self.valid_clab[4:]
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bad)

    def test_rejects_unsupported_format_version(self) -> None:
        bad = self.valid_clab[:4] + b"\x02" + self.valid_clab[5:]
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bad)

    def test_rejects_unsupported_flags(self) -> None:
        bad = self.valid_clab[:5] + b"\x01" + self.valid_clab[6:]
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bad)

    def test_rejects_truncated_payload(self) -> None:
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(self.valid_clab[:-1])

    def test_rejects_trailing_garbage_bytes(self) -> None:
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(self.valid_clab + b"\x00")

    def test_rejects_sha256_mismatch(self) -> None:
        # SHA-256 sits immediately before the payload bytes
        comp = compress_bytes(self.sample, filename="valid.txt")
        header_end = comp.header_size
        corrupted = bytearray(comp.container_bytes)
        corrupted[header_end - 1] ^= 0xFF  # Flip last byte of SHA-256
        with self.assertRaises(IntegrityError):
            decompress_bytes(bytes(corrupted))

    def test_rejects_invalid_frequency_sum(self) -> None:
        # Corrupt the first frequency entry (located after 8 + fn_len + 10 bytes)
        fn_len = struct.unpack_from(">H", self.valid_clab, 6)[0]
        first_freq_offset = 8 + fn_len + 10 + 1
        corrupted = bytearray(self.valid_clab)
        corrupted[first_freq_offset + 7] ^= 0x01
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bytes(corrupted))

    def test_rejects_oversized_declared_output(self) -> None:
        with self.assertRaises(SizeLimitError):
            decompress_bytes(self.valid_clab, max_output_size=10)

    def test_sanitizes_malicious_filename_metadata(self) -> None:
        self.assertEqual(sanitize_filename("../../etc/passwd"), "passwd")
        self.assertEqual(sanitize_filename("C:\\Windows\\System32\\cmd.exe"), "cmd.exe")
        self.assertEqual(sanitize_filename(".."), "restored.bin")
        self.assertEqual(sanitize_filename("bad\x00name\n.txt"), "badname.txt")
        long_name = "अ" * 150 + ".txt"
        sanitized = sanitize_filename(long_name)
        self.assertLessEqual(len(sanitized.encode("utf-8")), 255)

        comp = compress_bytes(b"hello", filename="../../secret/evil.txt")
        decomp = decompress_bytes(comp.container_bytes)
        self.assertEqual(decomp.restored_filename, "evil.txt")

    def test_rejects_nonzero_padding_bits_in_single_symbol_container(self) -> None:
        # Reproduce CLAB-02: b"AAA" has 3 encoded bits and 5 unused LSB padding bits
        comp = compress_bytes(b"AAA", filename="aaa.txt")
        corrupted = bytearray(comp.container_bytes)
        corrupted[-1] |= 0x01
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bytes(corrupted))

    def test_rejects_nonzero_padding_bits_in_multi_symbol_container(self) -> None:
        comp = compress_bytes(b"ABRACADABRA", filename="abra.txt")
        self.assertNotEqual(comp.encoded_bit_length % 8, 0)
        corrupted = bytearray(comp.container_bytes)
        corrupted[-1] ^= 0x01
        with self.assertRaises(ContainerFormatError):
            decompress_bytes(bytes(corrupted))


if __name__ == "__main__":
    unittest.main()
