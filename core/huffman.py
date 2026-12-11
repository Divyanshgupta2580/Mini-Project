"""Huffman coding engine implemented from scratch using Python's heapq."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import heapq
from typing import Any


@dataclass(order=False)
class HuffmanNode:
    """Node in a Huffman binary tree."""

    freq: int
    order_id: int
    symbol: int | None = None
    left: HuffmanNode | None = None
    right: HuffmanNode | None = None
    code: str = ""

    @property
    def is_leaf(self) -> bool:
        return self.symbol is not None

    def label(self) -> str:
        if self.symbol is not None:
            return format_byte_label(self.symbol)
        return f"Node#{self.order_id}"


def format_byte_label(byte_val: int) -> str:
    """Return a readable ASCII/hex label for a byte value (0..255)."""
    if byte_val == 0x20:
        return "SPACE (0x20)"
    if byte_val == 0x0A:
        return "\\n (0x0A)"
    if byte_val == 0x0D:
        return "\\r (0x0D)"
    if byte_val == 0x09:
        return "\\t (0x09)"
    if 33 <= byte_val <= 126:
        return f"'{chr(byte_val)}' (0x{byte_val:02X})"
    return f"0x{byte_val:02X}"


def count_frequencies(data: bytes) -> dict[int, int]:
    """Count frequency of each distinct byte (0..255) in O(n) time."""
    if not data:
        return {}
    return dict(sorted(Counter(data).items()))


def _node_summary(node: HuffmanNode) -> dict[str, Any]:
    return {
        "id": node.order_id,
        "symbol": node.symbol,
        "label": node.label(),
        "freq": node.freq,
        "is_leaf": node.is_leaf,
    }


def _serialize_tree(node: HuffmanNode | None) -> dict[str, Any] | None:
    if node is None:
        return None
    return {
        "id": node.order_id,
        "symbol": node.symbol,
        "label": node.label(),
        "freq": node.freq,
        "is_leaf": node.is_leaf,
        "code": node.code,
        "left": _serialize_tree(node.left),
        "right": _serialize_tree(node.right),
    }


def build_huffman_tree(
    freq_table: dict[int, int],
    record_steps: bool = False,
) -> tuple[HuffmanNode | None, dict[int, str], dict[str, Any] | None]:
    """Build a deterministic Huffman tree and prefix-free codes from a frequency table.

    Tie-breaking:
      1. Nodes are ordered by (freq, order_id).
      2. Initial leaf nodes are inserted in ascending byte order (0..255) with
         sequential order_ids starting at 0.
      3. Each merged internal node receives the next sequential order_id.
      This guarantees identical trees on encoder and decoder for the same
      frequency table.
    """
    if not freq_table:
        trace = (
            {
                "initial_frequencies": [],
                "initial_heap": [],
                "steps": [],
                "tree": None,
                "codes": {},
            }
            if record_steps
            else None
        )
        return None, {}, trace

    total_bytes = sum(freq_table.values())
    sorted_items = sorted(freq_table.items(), key=lambda item: item[0])

    heap: list[tuple[int, int, HuffmanNode]] = []
    next_order_id = 0
    initial_frequencies: list[dict[str, Any]] = []

    for sym, freq in sorted_items:
        if not (0 <= sym <= 255):
            raise ValueError(f"Invalid byte symbol: {sym}")
        if freq <= 0:
            raise ValueError(f"Frequency must be positive for symbol {sym}, got {freq}")
        node = HuffmanNode(freq=freq, order_id=next_order_id, symbol=sym)
        heapq.heappush(heap, (node.freq, node.order_id, node))
        if record_steps:
            initial_frequencies.append(
                {
                    "symbol": sym,
                    "hex": f"0x{sym:02X}",
                    "label": format_byte_label(sym),
                    "freq": freq,
                    "probability": freq / total_bytes,
                }
            )
        next_order_id += 1

    initial_heap_snapshot = (
        [_node_summary(item[2]) for item in sorted(heap, key=lambda x: (x[0], x[1]))]
        if record_steps
        else []
    )
    steps: list[dict[str, Any]] = []

    if len(heap) == 1:
        _, _, only_node = heap[0]
        only_node.code = "0"
        codes = {only_node.symbol: "0"}
        trace = (
            {
                "initial_frequencies": initial_frequencies,
                "initial_heap": initial_heap_snapshot,
                "steps": [],
                "tree": _serialize_tree(only_node),
                "codes": {str(k): v for k, v in codes.items()},
            }
            if record_steps
            else None
        )
        return only_node, codes, trace

    step_idx = 0
    while len(heap) > 1:
        _, _, left = heapq.heappop(heap)
        _, _, right = heapq.heappop(heap)
        merged = HuffmanNode(
            freq=left.freq + right.freq,
            order_id=next_order_id,
            symbol=None,
            left=left,
            right=right,
        )
        next_order_id += 1
        heapq.heappush(heap, (merged.freq, merged.order_id, merged))
        step_idx += 1

        if record_steps:
            heap_snapshot = [
                _node_summary(item[2])
                for item in sorted(heap, key=lambda x: (x[0], x[1]))
            ]
            steps.append(
                {
                    "step_index": step_idx,
                    "left": _node_summary(left),
                    "right": _node_summary(right),
                    "merged": _node_summary(merged),
                    "heap_after": heap_snapshot,
                }
            )

    root = heap[0][2]
    codes: dict[int, str] = {}
    _assign_codes(root, "", codes)

    trace = (
        {
            "initial_frequencies": initial_frequencies,
            "initial_heap": initial_heap_snapshot,
            "steps": steps,
            "tree": _serialize_tree(root),
            "codes": {str(k): v for k, v in sorted(codes.items())},
        }
        if record_steps
        else None
    )
    return root, codes, trace


def _assign_codes(node: HuffmanNode, prefix: str, codes: dict[int, str]) -> None:
    if node.is_leaf:
        assigned = prefix if prefix else "0"
        node.code = assigned
        assert node.symbol is not None
        codes[node.symbol] = assigned
        return
    node.code = prefix
    if node.left is not None:
        _assign_codes(node.left, prefix + "0", codes)
    if node.right is not None:
        _assign_codes(node.right, prefix + "1", codes)
