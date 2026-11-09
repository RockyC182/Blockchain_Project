"""
tests/test_state
================
Element: L1.5

CASES
-----
- test_apply_moves_owner
- test_failed_tx_leaves_no_trace        snapshot root before/after; only fee differs
- test_nonce_increments_once
- test_nonce_too_low                    NONCE_TOO_LOW
- test_nonce_gap                        NONCE_GAP
- test_state_root_matches_golden
- test_state_root_ignores_insertion_order
- test_snapshot_restore_roundtrip
- test_balance_invariant               sum(balances)+escrow constant
- test_dry_run_does_not_commit
- test_unknown_asset                    ASSET_NOT_FOUND

DEEP TEST
---------
    s1 = apply(state, block.txs[0], ctx)
    s2 = restore(snapshot(state)) then apply the whole block
    assert state_root(s1_block) == state_root(s2)

This is the determinism guarantee in one assertion.
"""
