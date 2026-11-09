"""
traceledger.core.merkle
=======================
Element: L1.4 - Merkle tree and inclusion proofs
This is the feature that makes selective verification possible. Budget a full
day and write the property test first.

WHY
---
An auditor must verify one temperature reading without downloading an entire
block or trusting a database. A Merkle proof is O(log n) hashes: 2 hashes for
4 transactions, 10 for 1 000, 20 for 1 000 000.

DATA CONTRACT
-------------
Leaf for tx i:      sha256(b"\x00" + tx_id_hex_bytes)
Internal node:      sha256(b"\x01" + left + right)
Empty tree root:    sha256(b"\x00")            <- sentinel, define it once
Single leaf root:   the leaf itself

MerkleTree(leaves: list[bytes])
    .root -> bytes[32]
    .levels -> list[list[bytes]]     levels[0] = leaves, levels[-1] = [root]
    .prove(i) -> list[ProofStep]
    .verify(leaf, i, proof) -> bool

ProofStep(hash: bytes[32], side: Literal["left","right"])

JSON proof for export:
    {"tx_id": "...", "block_height": 1284, "block_hash": "...",
     "index": 2,
     "siblings": [{"hash": "sha256:...", "side": "right"},
                  {"hash": "sha256:...", "side": "left"}]}

IMPLEMENTATION STEPS
--------------------
1. build(leaves): copy level 0; while len > 1: if odd, duplicate the last node;
   pair and hash. Record every level (needed for proofs and for the UI viewer).
2. prove(i): at each level, sibling index = i ^ 1; if the sibling does not exist
   (i was the duplicated last node) use the node itself; record
   side = "left" if sibling_index < i else "right"; then i //= 2.
3. verify(leaf, index, proof): fold left-to-right:
       h = leaf
       for step: h = H(step.hash || h) if step.side == "left" else H(h || step.hash)
   compare with hmac.compare_digest, not ==.
4. Provide root_from_proof(leaf, index, proof) so the offline verifier can
   recompute a root without building a tree.
5. Provide build_state_tree(items: dict[str, Any]) using the 0x02 state leaf and
   sorted paths, for state snapshots and state roots.

EXAMPLE
-------
    leaves = [hashlib.sha256(b"\x00" + bytes.fromhex(t[7:])).digest() for t in tx_ids]
    tree = MerkleTree(leaves)
    assert tree.root.hex() == "d0048b7110991b2f..."     # docs/EXAMPLES.md §3.1
    proof = tree.prove(2)
    assert tree.verify(leaves[2], 2, proof)

PITFALLS
--------
* Duplicate-the-last is the standard fix for odd counts, but it makes the tree
  malleable (two different leaf sets can share a root). Acceptable for
  inclusion proofs; document it. Do NOT rely on root uniqueness to prove the
  set of transactions - the block header hash covers tx_count as well.
* Forgetting domain separation lets a crafted internal node be presented as a
  leaf. Always use 0x00 / 0x01.
* `==` on hashes is a timing side channel; compare_digest costs nothing.
* Proof index is the ORIGINAL leaf index, not the level index. Keep them apart.
* 0 leaves must not crash: return the sentinel root and an empty proof.

ACCEPTANCE TESTS
----------------
- tests/test_merkle.py::test_sizes_1_to_257 (every index, verify true)
- tests/test_merkle.py::test_flipped_sibling_fails
- tests/test_merkle.py::test_empty_tree
- tests/test_merkle.py::test_duplicated_last_leaf
- tests/test_merkle.py::test_proof_size_is_log2
- tests/test_merkle.py::test_golden_root_matches_examples
"""
