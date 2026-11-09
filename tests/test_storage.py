"""
tests/test_storage
==================
Element: L1.6

CASES
-----
- test_commit_block_is_atomic          inject a failure after tx insert -> rollback
- test_reopen_after_simulated_kill9    reopen file, chain valid, tip intact
- test_events_ordered_by_seq
- test_get_block_by_hash
- test_snapshot_roundtrip
- test_latest_snapshot_picks_highest
- test_integrity_check_ok
- test_integrity_check_detects_corruption   flip a byte in header_json
- test_commit_500_txs_under_150ms      performance guard
- test_wal_mode_enabled

CRASH TEST
----------
    subprocess: python -c "start node, commit 100 blocks, os._exit(1)"
    then reopen and assert validate_chain().ok
"""
