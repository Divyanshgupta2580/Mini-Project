"""Unit tests for core Huffman tree construction and prefix-free codes."""

import unittest

from core.huffman import build_huffman_tree, count_frequencies


class TestHuffmanEngine(unittest.TestCase):
    def test_empty_frequency_table(self) -> None:
        root, codes, trace = build_huffman_tree({}, record_steps=True)
        self.assertIsNone(root)
        self.assertEqual(codes, {})
        self.assertIsNotNone(trace)
        self.assertEqual(trace["steps"], [])

    def test_single_symbol_gets_single_bit_code(self) -> None:
        root, codes, _ = build_huffman_tree({65: 100})
        self.assertIsNotNone(root)
        self.assertEqual(codes, {65: "0"})

    def test_equal_frequency_symbols_prefix_free(self) -> None:
        freq = {sym: 10 for sym in range(65, 73)}  # 8 symbols, equal frequency
        _, codes, _ = build_huffman_tree(freq)
        self.assertEqual(len(codes), 8)
        for code in codes.values():
            self.assertEqual(len(code), 3)
        self._assert_prefix_free(codes)

    def test_deterministic_tree_construction(self) -> None:
        freq_a = {10: 5, 20: 5, 30: 5, 40: 5, 50: 2}
        freq_b = {50: 2, 40: 5, 30: 5, 20: 5, 10: 5}
        _, codes_a, trace_a = build_huffman_tree(freq_a, record_steps=True)
        _, codes_b, trace_b = build_huffman_tree(freq_b, record_steps=True)
        self.assertEqual(codes_a, codes_b)
        self.assertEqual(trace_a["steps"], trace_b["steps"])

    def test_all_256_byte_values_prefix_free(self) -> None:
        freq = {b: (b % 17) + 1 for b in range(256)}
        _, codes, trace = build_huffman_tree(freq, record_steps=True)
        self.assertEqual(len(codes), 256)
        self.assertEqual(len(trace["steps"]), 255)
        self._assert_prefix_free(codes)

    def test_count_frequencies_arbitrary_bytes(self) -> None:
        data = bytes([0, 255, 0, 128, 255, 255])
        self.assertEqual(count_frequencies(data), {0: 2, 128: 1, 255: 3})

    def _assert_prefix_free(self, codes: dict[int, str]) -> None:
        code_list = list(codes.values())
        for i, c1 in enumerate(code_list):
            for j, c2 in enumerate(code_list):
                if i != j:
                    self.assertFalse(
                        c2.startswith(c1),
                        f"Code {c1} is a prefix of {c2}",
                    )


if __name__ == "__main__":
    unittest.main()
