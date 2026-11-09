"""
traceledger.core.chain
======================
Element: L2.2 - block pipeline (validate -> execute -> commit) + L2.3 fork choice

THIS IS THE HEART OF THE SYSTEM
-------------------------------
Every ordering bug, every half-applied state, every ghost event shows up here.
Write it once, with a clear pipeline, and never let any other module append a
block or write state.

PIPELINE: process_block(block, from_peer=False)
-----------------------------------------------
1. structural    height == tip+1 (or a known fork point), prev_hash == tip.hash,
                 tx_count == len(txs), size limits, hash recomputes.
2. proposer      block.header.proposer == consensus.expected_proposer(height, round)
3. seals         >= quorum distinct validators signed block.hash; none revoked
                 at this height; proposer did not seal its own block.
4. stateless     validate every tx (transaction.validate_stateless)
5. execute       on a COPY of state, in tx order; collect effects and gas
6. roots         recompute merkle_root and state_root; compare with header
7. persist       storage.commit_block() in ONE transaction
8. finalize      if seals >= quorum: mark finalized, advance finalized_height
9. housekeeping  mempool.prune_after_block(); emit NewBlock on the bus
10. reject path  any failure -> no state change, record peer reputation,
                 raise typed ChainError with the failing stage

FORK CHOICE
-----------
* Highest finalized height wins; never reorg below it.
* Among unfinalized branches: highest height, then lexicographically smallest
  hash (deterministic tie-break, documented).
* On reorg: restore the state snapshot at the fork point, replay the winning
  branch, DELETE and re-INSERT events rows for the orphaned range, emit Reorg.

DATA CONTRACT
-------------
Chain(cfg, state, repo, consensus, mempool)
    tip -> Block
    process_block(block) -> None | ChainError
    add_block_from_peer(block) -> bool
    validate_chain(from_height=0) -> ChainReport
    snapshot_at(height) -> State

EXAMPLE
-------
    chain.process_block(blk)
    assert chain.tip.height == 1284
    assert chain.finalized_height == 1284

    report = chain.validate_chain()
    assert report.ok and report.first_invalid is None

PITFALLS
--------
* Applying transactions to the live state before the state_root check passes.
* Forgetting to prune the mempool -> the same tx appears in the next block and
  fails with NONCE_TOO_LOW, which looks like a consensus bug.
* Reorg without deleting orphan events -> duplicated timeline in the UI.
* Re-executing blocks on every read: cache the tip state and snapshot every
  1 000 blocks.
* Comparing state roots as bytes vs hex strings; normalise the representation.

ACCEPTANCE TESTS
----------------
- tests/test_chain.py::test_rejects_tampered_state_root
- tests/test_chain.py::test_rejects_bad_seal_quorum
- tests/test_chain.py::test_accepts_valid_block_and_prunes_mempool
- tests/test_chain.py::test_reorg_regenerates_events
- tests/test_chain.py::test_validate_chain_finds_first_bad_height
- scripts/partition_demo.py converges after reconnect
"""
