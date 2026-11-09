"""
traceledger.core.transaction
============================
Element: L1.2 - transaction model and stateless validation

WHAT THIS FILE OWNS
-------------------
The Transaction dataclass, tx_id derivation, signing payload, and the
*stateless* validation pipeline (everything checkable without world state).

Stateful checks (nonce vs state, balance vs fee, asset ownership, role
permissions) belong to state.py and contracts/. Keep this boundary: a stateless
validator can run on a mempool entry, a peer's gossip, or a dry-run.

DATA CONTRACT
-------------
Envelope (wire format, see docs/EXAMPLES.md §2):
    tx_id          "sha256:<64 hex>"   derived, never trusted from the wire
    chain_id       str
    type           str                 see domain/events.py catalog
    asset_id       str | None
    sender         str                 did:sc:...
    recipient      str | None
    payload        dict                type-specific
    nonce          int                 per-sender, starts at 0
    timestamp_ms   int                 epoch millis, UTC
    fee_cents      int
    signer_key_id  str                 did:...#key-1
    sig            "base64url:..."     over canonical_bytes(body)

body = every field except tx_id and sig.
tx_id = sha256(canonical_bytes(body)).

IMPLEMENTATION STEPS
--------------------
1. Transaction as a frozen dataclass; from_json() must reject unknown fields
   (typos like "recipiant" would otherwise be silently ignored).
2. compute_id(body) -> tx_id; recompute on receipt and reject if the wire
   tx_id differs (MISMATCHED_TX_ID) - never trust the sender's id.
3. sign(sk): sig over canonical_bytes(body); attach.
4. validate_stateless(tx, cfg, now_ms) -> None | raises TxError, in this order:
       schema and known type        -> SCHEMA_INVALID / UNKNOWN_TX_TYPE
       size <= max_tx_bytes         -> PAYLOAD_TOO_LARGE
       chain_id == cfg.chain_id     -> CHAIN_ID_MISMATCH
       abs(now_ms - tx.timestamp_ms) <= max_clock_skew_ms -> TIMESTAMP_SKEW
       nonce >= 0, fee_cents >= 0   -> SCHEMA_INVALID
       signature verifies           -> SIGNATURE_INVALID
   Order matters: cheap checks first, signature last (it is the most expensive).
5. Domain payload schema: delegate to domain/events.py SCHEMAS[type] so this
   module stays generic.
6. canonical_size(tx) helper for mempool byte budgeting.

EXAMPLE
-------
    tx = Transaction.from_json(fixture)
    assert tx.tx_id == "sha256:414fe0698da85f26..."   # EXAMPLES.md §2.1
    tx.validate_stateless(cfg, now_ms=1795000001000)

    # duplicate submission
    TxError("NONCE_TOO_LOW", details={"expected": 44, "got": 43})

PITFALLS
--------
* The signature covers the body, NOT tx_id. If you sign the id, any future
  canonicalization change invalidates every historical signature.
* `timestamp_ms` from the sender is untrusted; use it only for skew and
  display. Ordering comes from the block, deadlines from block time.
* Do not allow extra fields into a signed body - canonical_bytes validates
  types, not semantics.
* A tx that fails execution must still be able to pay its fee; keep fee
  deduction outside the failing contract call.

ACCEPTANCE TESTS
----------------
- tests/test_transaction.py::test_golden_tx_ids
- tests/test_transaction.py::test_bad_signature
- tests/test_transaction.py::test_stale_timestamp
- tests/test_transaction.py::test_wrong_chain_id
- tests/test_transaction.py::test_oversized_payload
- tests/test_transaction.py::test_unknown_field_rejected
- tests/test_transaction.py::test_validate_order_is_cheapest_first
"""
