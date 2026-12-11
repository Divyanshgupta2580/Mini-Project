# Huffman Coding Algorithms & Mathematical Foundations

## 1. Algorithm Pseudocode

### A. Deterministic Huffman Tree Construction
```text
FUNCTION BuildHuffmanTree(freq_table):
    IF freq_table is empty:
        RETURN (NULL, {})

    heap <- empty min-heap
    next_id <- 0
    FOR each (symbol, freq) in SORT_BY_KEY(freq_table):
        node <- HuffmanNode(freq=freq, order_id=next_id, symbol=symbol)
        PUSH(heap, (node.freq, node.order_id, node))
        next_id <- next_id + 1

    IF SIZE(heap) == 1:
        only_node <- POP(heap).node
        codes[only_node.symbol] <- "0"
        RETURN (only_node, codes)

    WHILE SIZE(heap) > 1:
        left  <- POP(heap).node
        right <- POP(heap).node
        merged <- HuffmanNode(freq=left.freq + right.freq, order_id=next_id, left=left, right=right)
        next_id <- next_id + 1
        PUSH(heap, (merged.freq, merged.order_id, merged))

    root <- POP(heap).node
    codes <- {}
    AssignCodes(root, "", codes)
    RETURN (root, codes)
```

### B. Prefix-Free Code Assignment
```text
FUNCTION AssignCodes(node, prefix, codes):
    IF node.is_leaf:
        codes[node.symbol] <- prefix (or "0" if prefix is empty)
        RETURN
    AssignCodes(node.left,  prefix + "0", codes)
    AssignCodes(node.right, prefix + "1", codes)
```

## 2. Mathematical Definitions
Let $n$ be the original file size in bytes, $C$ be the compressed `.clab` size in bytes, $k \le 256$ be the number of distinct byte symbols, and $p_i = f_i / n$ be the empirical probability of symbol $i$ with codeword length $L_i$:

- **Compression Ratio:** $\text{Ratio} = \frac{n}{C}$ (defined as `0.0` when $n = 0$ or $C = 0$)
- **Space Saved (%):** $\text{Savings} = \left(1 - \frac{C}{n}\right) \times 100$ (negative when $C > n$)
- **Average Code Length:** $L = \sum_{i=1}^{k} p_i L_i$ bits/byte
- **Shannon Entropy:** $H(X) = -\sum_{i=1}^{k} p_i \log_2(p_i)$ bits/byte

By Shannon's Source Coding Theorem, any prefix-free symbol code satisfies $H(X) \le L < H(X) + 1$.

## 3. Time & Space Complexity
Let $n$ be input length in bytes and $k \le 256$ be distinct byte symbols:
- **Frequency Calculation:** $O(n)$ single pass over input bytes.
- **Huffman Tree Construction:** $O(k \log k)$ using a binary min-heap (`heapq`) with at most $k - 1$ merges. Since $k \le 256$ for byte symbols, tree construction takes bounded constant-scale time even on multi-megabyte files.
- **Encoding & Decoding:** $O(n + B)$ where $B = \sum f_i L_i$ is the total number of encoded bits processed.
- **Space Complexity:** $O(k)$ for the tree ($2k - 1$ nodes) and code table, plus $O(n)$ for in-memory input/output buffers.
