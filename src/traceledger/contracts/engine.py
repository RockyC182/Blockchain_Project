"""
traceledger.contracts.engine
============================
Element: L3.1 - deterministic rule engine with gas metering

WHAT THIS FILE OWNS
-------------------
Loading policy packs, dispatching a transaction to the right rules, metering
execution, and applying declarative Effects to a StateView.

DETERMINISM CONTRACT (the four prohibitions)
--------------------------------------------
    1. no I/O            (file, network, env)
    2. no clock          (only ctx.block_time_ms / ctx.block_height)
    3. no randomness
    4. no unbounded work (gas budget, recursion depth)

DATA CONTRACT
-------------
Contract
    id: str, version: int, code_hash: str
    on_tx(ctx, view) -> list[Effect]
    on_block_end(ctx, view) -> list[Effect]

TxContext(block_height, block_time_ms, tx_id, sender, recipient, asset_id, type,
          payload)

Effect
    {"action": "SET_ASSET_FLAG", "flag": "EXCURSION"}
    {"action": "SET_STATUS", "status": "QUARANTINED"}
    {"action": "MOVE_CUSTODY", "to": "did:sc:hkchub.hk"}
    {"action": "RELEASE_ESCROW", "to": "did:sc:biogen.hk"}
    {"action": "REFUND_ESCROW", "to": "did:sc:qmc.hk"}
    {"action": "SPLIT_ESCROW", "carrier_bps": 4000, "producer_bps": 6000}
    {"action": "EMIT", "event": "QUARANTINE_ORDER", "payload": {...}}
    {"action": "CLEAR_FLAG", "flag": "DISPUTED"}

Engine(policies, state)
    execute(tx, ctx) -> ExecutionResult(effects, gas_used, trace[])
    dry_run(tx, ctx) -> ExecutionResult      # no state change

IMPLEMENTATION STEPS
--------------------
1. Load policy packs at startup; validate schema; compute code_hash =
   hash_object(policy) and refuse to run if it differs from state.contracts
   (that would mean the chain expects a different rule set).
2. gas: start at 10 000; every condition 1, every effect 5, every list walk 3;
   raise OUT_OF_GAS when exhausted. The tx still pays its fee.
3. Execute in a fixed order: access_control -> asset transition -> quality_gate
   -> escrow -> user policies, sorted by policy id. Fixed order = determinism.
4. Apply effects through StateView (a narrow interface: get_asset, set_asset,
   get_balance, move_balance, emit). Contracts never touch State directly.
5. Record a trace entry per rule: (policy_id, rule_id, matched, gas). Return it
   with the result - the UI shows it and the report cites it.
6. Reject an effect that targets an unknown asset or a negative balance rather
   than silently ignoring it.
7. dry_run: copy state, execute, discard; used by /contracts/{id}/simulate.

EXAMPLE
-------
    res = engine.execute(tx, ctx)
    # res.trace == [("coldchain-pharma-v1","excursion-flag",True,41), ...]
    assert res.effects[0]["action"] == "SET_ASSET_FLAG"

PITFALLS
--------
* Iterating a dict of policies without sorting gives different gas and possibly
  different effect order across nodes.
* Effects must be idempotent where possible (SET_FLAG twice is fine; debiting
  twice is not).
* Do not let a contract raise and be caught silently - abort the tx, keep the
  fee debit.
* Gas must be charged for work done before the failure, or a malicious policy
  can DoS the block for free.

ACCEPTANCE TESTS
----------------
- tests/test_engine.py::test_out_of_gas_aborts_tx
- tests/test_engine.py::test_effect_order_is_deterministic
- tests/test_engine.py::test_dry_run_does_not_mutate
- tests/test_engine.py::test_code_hash_mismatch_refuses_to_start
- tests/test_engine.py::test_trace_contains_every_rule
"""
