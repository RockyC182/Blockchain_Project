"""
traceledger.core.storage
========================
Element: L1.6 - persistence and indexing (SQLite, WAL)

WHY SQLITE
----------
Zero install, transactional, crash-safe, inspectable with any GUI. The marker
will run this on a laptop with nothing installed; a Postgres dependency is a
25 % usability mark thrown away.

DATA CONTRACT - see docs/ARCHITECTURE.md §5 for the full DDL
-------------------------------------------------------------
Tables: blocks, txs, events, assets, kv.
PRAGMAs: journal_mode=WAL, synchronous=NORMAL, foreign_keys=ON.

Repository(path)
    open() / close()
    commit_block(block, state, effects) -> None   # ONE transaction
    get_block(height) -> Block | None
    get_block_by_hash(h) -> Block | None
    iter_blocks(start, end) -> Iterator[Block]
    get_tx(tx_id) -> Transaction | None
    events_for_asset(asset_id) -> list[Event]
    asset(asset_id) -> dict | None
    upsert_asset(record, height)
    snapshot(height, state_bytes) / latest_snapshot() -> (height, bytes)
    set_finalized(height)
    integrity_check() -> bool

IMPLEMENTATION STEPS
--------------------
1. connect(): sqlite3.connect(path, isolation_level=None, check_same_thread=False);
   execute the PRAGMAs; create schema with IF NOT EXISTS; set schema_version in kv.
2. commit_block(): BEGIN IMMEDIATE; insert block; insert txs with idx; insert
   events with the per-asset seq; upsert asset rows; update kv; COMMIT.
   On any exception: ROLLBACK and re-raise. Never leave a half block.
3. Use executemany for txs and events. 500 tx/block * 3 s must not take 400 ms.
4. iter_blocks(): yield lazily for validation; do not load 1 300 blocks at once.
5. latest_snapshot(): SELECT key FROM kv WHERE key LIKE 'state_snapshot:%'
   ORDER BY CAST(substr(key,16) AS INTEGER) DESC LIMIT 1.
6. integrity_check(): PRAGMA integrity_check plus a check that the newest
   block's hash equals the stored tip hash.
7. Read-only connections for the API: file:...?mode=ro URI, so a bug in a
   handler cannot corrupt the ledger.
8. Backup (for the Tamper Lab): copy the DB file with the WAL checkpointed, or
   use sqlite3 backup API. Scripts restore from that copy.

EXAMPLE
-------
    repo.commit_block(blk, state, events)
    assert repo.get_block(1234).hash == blk.hash
    assert repo.integrity_check() is True

PITFALLS
--------
* WAL leaves -wal and -shm files; deleting only the .db loses recent commits.
* One writer only. Guard with a threading.Lock in the Repository.
* Storing JSON with sort_keys=False makes diffs in SQLite viewers unreadable;
  store canonical JSON.
* Do not store the state on every block (size explosion). Every 1 000 blocks,
  plus on graceful shutdown.
* SQLite has no native bool; store 0/1 and convert at the boundary.

ACCEPTANCE TESTS
----------------
- tests/test_storage.py::test_commit_is_atomic_on_failure
- tests/test_storage.py::test_reopen_after_kill9
- tests/test_storage.py::test_events_ordered_by_seq
- tests/test_storage.py::test_snapshot_roundtrip
- tests/test_storage.py::test_integrity_check_detects_corruption
"""
