"""
traceledger.core.block
======================
Element: L1.3 - block header, body, hashing

WHY THE SPLIT
-------------
Header = the commitment (small, fixed size, hashed). Body = the transactions.
Seals live outside the header so that adding a signature does not change the
block's identity (otherwise every extra seal would invalidate the others).

DATA CONTRACT
-------------
BlockHeader (frozen dataclass)
    version: int = 1
    chain_id: str
    height: int
    prev_hash: str
    merkle_root: str
    state_root: str
    timestamp_ms: int
    proposer: str
    round: int
    tx_count: int
    consensus: dict          {"type": "poa", "epoch": 12} or {"type":"pow","nonce":...}

Block
    header: BlockHeader
    txs: list[Transaction]
    seals: list[Seal]        Seal(validator_did, sig)
    hash: str                = hash_object(header)

IMPLEMENTATION STEPS
--------------------
1. BlockHeader.to_dict() with the exact key order irrelevant (canonical sorts).
2. Block.compute_hash() -> hash_object(header_dict); ensure `hash` is never part
   of the header dict it hashes.
3. Block.build(prev, txs, state_root, proposer, ts, cfg, round=0): compute
   merkle_root from tx ids via merkle.MerkleTree, tx_count = len(txs).
4. verify_structure(cfg): height == prev.height + 1 handled by chain.py;
   here check tx_count == len(txs), merkle_root recomputes, hash recomputes,
   size limits.
5. Empty block: merkle_root = "sha256:" + sha256(b"\x00").hexdigest().
6. to_json()/from_json() for storage and the /blocks API. Preserve field
   spelling exactly; the UI and the offline verifier depend on it.
7. Genesis block: height 0, prev_hash = "sha256:" + "0"*64, proposer = "genesis",
   txs = genesis allocations. Its hash is the network identity.

EXAMPLE
-------
    blk = Block.build(prev_tip, txs, state_root, proposer="did:sc:coldmove.hk",
                      ts_ms=1795003603123, cfg=cfg)
    assert blk.header.merkle_root == "sha256:d0048b7110991b2f..."  # EXAMPLES §3
    assert blk.hash == "sha256:8157b0448e1dcf19..."

PITFALLS
--------
* Do not include `seals` or `hash` in the hashed header dict.
* tx_count must be hashed: it binds the number of leaves, which the Merkle root
  alone does not (see the duplicate-last malleability note in merkle.py).
* Timestamps are milliseconds, UTC. Never local time, never seconds.
* Do not mutate a block after sealing; build a new one instead.

ACCEPTANCE TESTS
----------------
- tests/test_block.py::test_golden_block_hash
- tests/test_block.py::test_merkle_root_changes_when_body_changes
- tests/test_block.py::test_seals_do_not_change_hash
- tests/test_block.py::test_empty_block_sentinel_root
- tests/test_block.py::test_json_roundtrip_is_lossless
"""
