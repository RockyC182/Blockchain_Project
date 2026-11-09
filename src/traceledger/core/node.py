"""
traceledger.core.node
=====================
Element: L2.2 orchestration - the only writer

WHAT THIS FILE OWNS
-------------------
The Node object that the API and CLI talk to. It wires mempool, consensus,
chain, storage and the event bus together, and it is the ONLY place allowed to
mutate the tip.

PUBLIC SURFACE (used by api/ and cli.py)
----------------------------------------
    Node.start() / Node.stop()
    submit_tx(tx) -> tx_id
    produce_block() -> Block            # proposer only
    receive_block(block) -> bool        # peer path
    receive_seal(seal) -> bool
    query_asset(id) -> dict
    verify_asset(id) -> VerificationReport
    health() -> dict
    metrics() -> dict

BACKGROUND TASKS
----------------
1. block_timer: every cfg.block_time_ms, if this node is the expected proposer
   and the mempool is non-empty, build + sign + broadcast a block.
2. seal_collector: gather seals for the pending block; at quorum, commit it.
3. peer_sync: on start, ask peers for their tip; fetch missing blocks in batches
   of 100; validate each before committing.
4. snapshotter: every 1 000 blocks, persist a state snapshot.

IMPLEMENTATION STEPS
--------------------
1. __init__: build config -> repo -> load or init genesis -> restore latest
   snapshot -> replay tail -> construct mempool, consensus, chain.
2. submit_tx: stateless validation -> dedupe -> mempool.add -> publish
   TxAccepted; return tx_id immediately (do not block on inclusion).
3. produce_block: take mempool selection, execute on a copy, build header,
   sign, store as `pending_block`, broadcast, start seal collection.
4. receive_block: if height <= finalized_height: ignore. If it extends the tip:
   process and commit. If it forks: run fork choice (chain.py), possibly reorg.
5. Consensus safety: verify seals before committing. A node must never commit
   an unsealed block, even if it proposed it itself.
6. Shutdown: stop timers, flush mempool to disk (optional), snapshot state,
   close the DB. Make Ctrl-C clean - the demo will involve Ctrl-C.

EXAMPLE
-------
    node = Node(cfg)
    node.start()
    tx_id = node.submit_tx(tx)
    node.produce_block()
    assert node.chain.tip.height == 1

PITFALLS
--------
* Two threads producing a block at the same height -> use one lock around
  "am I the proposer and is there a pending block".
* Broadcasting before committing means peers may see a block this node later
  rejects; acceptable, but log it.
* Do not hold the DB lock while signing or doing network I/O.
* The API must never call chain.process_block directly; go through Node so the
  lock and the event bus stay consistent.
"""
