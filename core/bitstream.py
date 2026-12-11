"""Bit-level packing and unpacking utilities (MSB-first byte packing)."""

from __future__ import annotations

from core.huffman import HuffmanNode


class BitWriter:
    """Packs individual bits (0/1) MSB-first into a byte buffer."""

    def __init__(self) -> None:
        self._buffer = bytearray()
        self._current_byte = 0
        self._bit_count = 0
        self._total_bits = 0

    def write_bit(self, bit: int) -> None:
        self._current_byte = (self._current_byte << 1) | (bit & 1)
        self._bit_count += 1
        self._total_bits += 1
        if self._bit_count == 8:
            self._buffer.append(self._current_byte)
            self._current_byte = 0
            self._bit_count = 0

    def write_bits(self, bitstring: str) -> None:
        for ch in bitstring:
            self.write_bit(1 if ch == "1" else 0)

    def to_bytes(self) -> tuple[bytes, int]:
        """Return (packed_bytes, exact_bit_length). Pads final byte with 0 bits."""
        out = bytearray(self._buffer)
        if self._bit_count > 0:
            out.append(self._current_byte << (8 - self._bit_count))
        return bytes(out), self._total_bits


class BitReader:
    """Reads an exact number of bits MSB-first from a packed byte buffer."""

    def __init__(self, data: bytes, total_bits: int) -> None:
        expected_bytes = (total_bits + 7) // 8
        if len(data) < expected_bytes:
            raise ValueError(
                f"Insufficient payload bytes: expected at least {expected_bytes}, got {len(data)}"
            )
        self._data = data
        self._total_bits = total_bits
        self._bit_pos = 0

    @property
    def total_bits(self) -> int:
        return self._total_bits

    @property
    def bits_remaining(self) -> int:
        return self._total_bits - self._bit_pos

    def read_bit(self) -> int:
        if self._bit_pos >= self._total_bits:
            raise EOFError("Attempted to read past total_bits")
        byte_idx = self._bit_pos >> 3
        bit_offset = 7 - (self._bit_pos & 7)
        self._bit_pos += 1
        return (self._data[byte_idx] >> bit_offset) & 1


def encode_bytes(data: bytes, codes: dict[int, str]) -> tuple[bytes, int]:
    """Encode raw bytes into packed Huffman payload bytes and exact bit length."""
    if not data:
        return b"", 0

    # Precompute integer bit patterns and lengths for fast inner-loop packing
    compiled: dict[int, tuple[int, int]] = {
        sym: (int(code, 2), len(code)) for sym, code in codes.items()
    }

    out = bytearray()
    acc = 0
    acc_bits = 0
    total_bits = 0

    for b in data:
        code_val, code_len = compiled[b]
        acc = (acc << code_len) | code_val
        acc_bits += code_len
        total_bits += code_len
        while acc_bits >= 8:
            shift = acc_bits - 8
            out.append((acc >> shift) & 0xFF)
            acc_bits = shift
            acc &= (1 << shift) - 1 if shift > 0 else 0

    if acc_bits > 0:
        out.append((acc << (8 - acc_bits)) & 0xFF)

    return bytes(out), total_bits


def decode_bytes(
    payload: bytes,
    total_bits: int,
    root: HuffmanNode | None,
    expected_size: int,
) -> bytes:
    """Decode exact `total_bits` from packed `payload` using Huffman tree `root`."""
    if expected_size == 0:
        if total_bits != 0:
            raise ValueError("Empty file must have 0 encoded bits")
        return b""

    if root is None:
        raise ValueError("Cannot decode non-empty data without a Huffman tree")

    expected_bytes = (total_bits + 7) // 8
    if len(payload) != expected_bytes:
        raise ValueError(
            f"Payload byte length mismatch: expected {expected_bytes}, got {len(payload)}"
        )

    rem_bits = total_bits % 8
    if rem_bits != 0 and expected_bytes > 0:
        unused_mask = (1 << (8 - rem_bits)) - 1
        if (payload[-1] & unused_mask) != 0:
            raise ValueError(
                "Corrupted payload: non-zero unused padding bits in final byte"
            )

    # Special case: single unique symbol in the file (code "0")
    if root.is_leaf:
        if total_bits != expected_size:
            raise ValueError(
                f"Single-symbol bit length mismatch: expected {expected_size}, got {total_bits}"
            )
        assert root.symbol is not None
        # Verify all payload bits up to total_bits are 0
        for bit_idx in range(total_bits):
            byte_val = payload[bit_idx >> 3]
            bit = (byte_val >> (7 - (bit_idx & 7))) & 1
            if bit != 0:
                raise ValueError("Corrupted single-symbol payload: unexpected 1-bit")
        return bytes([root.symbol]) * expected_size

    out = bytearray()
    node = root
    bits_processed = 0

    for byte_val in payload:
        for shift in (7, 6, 5, 4, 3, 2, 1, 0):
            if bits_processed >= total_bits:
                break
            bit = (byte_val >> shift) & 1
            bits_processed += 1
            node = node.right if bit else node.left  # type: ignore[assignment]
            if node is None:
                raise ValueError("Corrupted bitstream: traversed to null node")
            if node.is_leaf:
                assert node.symbol is not None
                out.append(node.symbol)
                node = root
                if len(out) > expected_size:
                    raise ValueError("Decoded output exceeds declared original size")

    if node is not root:
        raise ValueError("Corrupted bitstream: ended mid-codeword")

    if len(out) != expected_size:
        raise ValueError(
            f"Decoded byte count {len(out)} does not match expected {expected_size}"
        )

    return bytes(out)
