"""
traceledger.core.mempool
========================
Element: L2.5 - mempool, nonce queues, fee ordering, limits

WHY ORDERING IS CONSENSUS
-------------------------
Two nodes that order the same transactions differently will produce different
state roots from the same block contents. Hence the ordering key must be
completely determined by tx data, never by arrival time alone:

    sort key = (fee_cents DESC, timestamp_ms ASC, tx_id ASC)

Arrival time may be used for eviction policy, never for block ordering.

DATA CONTRACT
-------------
Mempool(cfg)
    add(tx) -> bool
    remove(tx_id)
    get(tx_id) -> Transaction | None
    select_for_block(max_txs, max_bytes) -> list[Transaction]
    prune_after_block(block)
    stats() -> {size, bytes, oldest_ms, by_sender}

Internal:
    _by_id: dict[tx_id, Transaction]
    _heap:  list[(-fee, ts, tx_id)]
    _by_sender: dict[did, dict[nonce, tx_id]]
    _bytes: int

IMPLEMENTATION STEPS
--------------------
1. add(): reject duplicates (DUP_TX), enforce capacity (5 000 txs / 20 MB);
   on overflow evict the lowest-fee tx (lazy deletion from the heap is fine).
2. Nonce gap handling: keep later nonces in _by_sender but mark them
   non-executable until the gap fills. select_for_block() walks each sender's
   queue from the expected nonce upward and stops at the first gap.
3. select_for_block(): sort candidates by the key above, then include only
   executable txs, respecting max_txs and max_bytes (use canonical_size).
4. prune_after_block(): drop included tx_ids, then drop any tx whose nonce is
   now below the sender's state nonce (stale), and any tx older than TTL (2 h).
5. Expiry: timestamp_ms + ttl_ms < now -> drop, count as rejected.
6. stats() feeds /metrics; keep it O(1) amortised, not a full scan per request.

EXAMPLE
-------
    mp.add(tx_a)   # nonce 41, 0 fee
    mp.add(tx_c)   # nonce 43, 0 fee  -> held, gap at 42
    mp.add(tx_b)   # nonce 42
    assert [t.nonce for t in mp.select_for_block(10, 1 << 20)] == [41, 42, 43]

PITFALLS
--------
* Do not use `time.monotonic()` in the sort key: nodes disagree.
* Do not reorder transactions of the same sender by fee; nonce order wins.
* Eviction must not remove a tx whose nonce is already expected by another
  sender's chain of dependent txs (or the gap handling above breaks).
* A tx rejected at block execution (e.g. ILLEGAL_TRANSITION) must not be
  re-added on the next block; mark it failed by tx_id.

ACCEPTANCE TESTS
----------------
- tests/test_mempool.py::test_nonce_gap_holds_later_txs
- tests/test_mempool.py::test_shuffled_input_identical_selection
- tests/test_mempool.py::test_capacity_eviction_lowest_fee
- tests/test_mempool.py::test_prune_after_block
- tests/test_mempool.py::test_ttl_expiry
"""
