"""
traceledger.core.state
======================
Element: L1.5 - world state, deterministic execution, state root

WHAT THIS FILE OWNS
-------------------
The in-memory state model, the pure apply() function, snapshots, and the state
root. It knows about assets/balances/nonces as generic records; the meaning of
an asset belongs to domain/asset.py (registered as handlers).

DATA CONTRACT
-------------
State
    assets:    dict[str, dict]      asset_id -> record
    balances:  dict[str, int]       did -> cents (escrow uses "escrow:<policy>")
    nonces:    dict[str, int]       did -> next nonce
    actors:    dict[str, dict]      did -> {roles, certs, revoked_at}
    contracts: dict[str, dict]      policy_id -> {version, code_hash, params}
    oracle:    dict[str, dict]      device_id -> {last_seq}
    height:    int

apply(state, tx, ctx) -> (new_state, effects, gas_used)
    ctx: TxContext(block_height, block_time_ms, proposer, chain_id)

IMPLEMENTATION STEPS
--------------------
1. Implement copy-on-write: `s2 = state.copy()` (shallow copy of dicts is not
   enough if nested dicts are mutated - deep-copy the touched asset only, or use
   an immutable record type; document which).
2. apply() steps:
       a. nonce check: tx.nonce == state.nonces.get(sender, 0) else NONCE_*
       b. fee debit: balances[sender] -= fee (before execution, never rolled back)
       c. dispatch by tx.type to the registered handler (domain or contract)
       d. nonce increment, updated_height, event append
       e. on exception: discard s2 entirely, keep fee debit, re-raise
3. state_root(state) -> "sha256:" + merkle root over sorted (path, hash_object(value)).
   Use merkle.build_state_tree with the 0x02 leaf prefix.
4. snapshot()/restore() -> bytes for storage.kv (msgpack or zlib+json).
5. dry_run(state, tx, ctx) -> same as apply() but on a throwaway copy, returning
   the effects without committing - used by /contracts/{id}/simulate.
6. Invariant checker (run in tests, and optionally every 1 000 blocks):
       sum(balances) + escrow == total_supply
       every asset.owner is a known actor
       nonces are monotonically increasing per sender

EXAMPLE
-------
    s2, eff, gas = apply(state, tx, ctx)
    assert s2.assets["VAC-PFZ-2026-L04-0091"]["owner"] == "did:sc:coldmove.hk"
    assert state_root(s2).startswith("sha256:")
    assert state.assets["VAC-PFZ-2026-L04-0091"]["owner"] == "did:sc:biogen.hk"

PITFALLS
--------
* The single most common bug: mutating the input state before validation
  completes. Always execute on a copy, then swap.
* Never iterate a dict to compute a root without sorting.
* Never call time.time() inside apply(); use ctx.block_time_ms.
* Failed transactions must leave no trace except the fee. Test this explicitly.

ACCEPTANCE TESTS
----------------
- tests/test_state.py::test_failed_tx_leaves_no_trace
- tests/test_state.py::test_state_root_matches_golden
- tests/test_state.py::test_apply_is_idempotent_on_copy
- tests/test_state.py::test_snapshot_restore_roundtrip
- tests/test_state.py::test_nonce_increments_once
"""
