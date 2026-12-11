"""Unit tests for MSB-first bit-level packing and unpacking."""

import unittest

from core.bitstream import BitReader, BitWriter, decode_bytes, encode_bytes
from core.huffman import build_huffman_tree


class TestBitstream(unittest.TestCase):
    def test_bit_writer_and_reader_non_byte_aligned(self) -> None:
        writer = BitWriter()
        pattern = "10110110011"  # 11 bits -> 2 bytes with 5 zero-padding bits
        writer.write_bits(pattern)
        packed, bit_len = writer.to_bytes()
        self.assertEqual(bit_len, 11)
        self.assertEqual(len(packed), 2)
        self.assertEqual(packed, bytes([0b10110110, 0b01100000]))

        reader = BitReader(packed, bit_len)
        recovered = "".join(str(reader.read_bit()) for _ in range(bit_len))
        self.assertEqual(recovered, pattern)
        with self.assertRaises(EOFError):
            reader.read_bit()

    def test_bit_reader_rejects_insufficient_bytes(self) -> None:
        with self.assertRaises(ValueError):
            BitReader(b"\xFF", 9)

    def test_encode_decode_non_byte_aligned_payload(self) -> None:
        data = b"ABRACADABRA"
        freq = {b: data.count(b) for b in set(data)}
        root, codes, _ = build_huffman_tree(freq)
        payload, bit_len = encode_bytes(data, codes)
        self.assertNotEqual(bit_len % 8, 0)
        restored = decode_bytes(payload, bit_len, root, len(data))
        self.assertEqual(restored, data)

    def test_decode_rejects_corrupted_mid_codeword_truncation(self) -> None:
        data = b"AAABBC"
        freq = {b: data.count(b) for b in set(data)}
        root, codes, _ = build_huffman_tree(freq)
        payload, bit_len = encode_bytes(data, codes)
        with self.assertRaises(ValueError):
            decode_bytes(payload, bit_len - 1, root, len(data))

    def test_decode_single_symbol_rejects_nonzero_bit(self) -> None:
        root, _, _ = build_huffman_tree({65: 4})
        with self.assertRaises(ValueError):
            decode_bytes(bytes([0b01000000]), 4, root, 4)

    def test_decode_rejects_nonzero_unused_padding_bits(self) -> None:
        data = b"ABRACADABRA"
        freq = {b: data.count(b) for b in set(data)}
        root, codes, _ = build_huffman_tree(freq)
        payload, bit_len = encode_bytes(data, codes)
        self.assertNotEqual(bit_len % 8, 0)
        corrupted = bytearray(payload)
        corrupted[-1] |= 0x01  # Flip LSB unused padding bit
        with self.assertRaises(ValueError):
            decode_bytes(bytes(corrupted), bit_len, root, len(data))


if __name__ == "__main__":
    unittest.main()
