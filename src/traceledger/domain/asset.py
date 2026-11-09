"""
traceledger.domain.asset
========================
Element: L4.1 - asset/batch model and lifecycle state machine

WHY A STATE MACHINE
-------------------
"Status" as a free-text field becomes "in_transit", "In Transit", "shipped" and
then nobody can query it. An explicit transition table is testable, printable
in the report, and catches illegal moves such as transferring a recalled batch.

DATA CONTRACT
-------------
Asset
    asset_id: str        "VAC-PFZ-2026-L04-0091"  (GTIN-LOT-SERIAL)
    gtin, lot, serial: str
    name: str
    quantity: int, unit: str          ("dose")
    expiry_date: str                  ISO date, no time
    origin: str
    owner: str                        did
    status: AssetStatus
    flags: set[str]                   {"EXCURSION","DATA_GAP","DISPUTED"}
    policy_id: str
    metadata_hash: str
    doc_hashes: list[str]
    created_height: int
    updated_height: int
    event_seq: int

AssetStatus: CREATED, IN_TRANSIT, AT_WAREHOUSE, CUSTOMS_HOLD, DELIVERED,
             SOLD, QUARANTINED, REJECTED, RECALLED

TRANSITIONS (event -> new status), from docs/FRAMEWORK.md L4.1
    CREATED      + SHIPMENT_DEPART   -> IN_TRANSIT
    IN_TRANSIT   + SHIPMENT_ARRIVE   -> AT_WAREHOUSE
    AT_WAREHOUSE + SHIPMENT_DEPART   -> IN_TRANSIT
    IN_TRANSIT   + CUSTOMS_HOLD      -> CUSTOMS_HOLD
    CUSTOMS_HOLD + CUSTOMS_CLEAR     -> IN_TRANSIT
    IN_TRANSIT   + DELIVERY_CONFIRM  -> DELIVERED
    DELIVERED    + SALE              -> SOLD
    any          + QUARANTINE_ORDER  -> QUARANTINED
    any          + REJECT            -> REJECTED
    any          + RECALL_ORDER      -> RECALLED   (terminal)
    CREATED|IN_TRANSIT|AT_WAREHOUSE|CUSTOMS_HOLD|DELIVERED + CUSTODY_TRANSFER
                                     -> same status, owner changes

IMPLEMENTATION STEPS
--------------------
1. Enum AssetStatus with a terminal set {RECALLED} and a frozen set
   {REJECTED, QUARANTINED, RECALLED} that blocks transfers.
2. TRANSITIONS: dict[(status, event_type)] -> status.
3. transition(asset, event_type, actor, payload) -> new asset or raise
   ILLEGAL_TRANSITION with {state, event, asset_id}.
4. validate_create(payload): gtin/lot/serial regex, quantity > 0, expiry in the
   future relative to block time, unique asset_id in state.
5. Ownership: custody_transfer sets owner = tx.recipient; ensure the sender is
   the current owner and the recipient is a registered actor.
6. Flags are additive; clearing a flag requires an explicit CLEAR_FLAG effect
   from a contract with the right role (e.g. auditor after review).
7. Serialise with dataclasses.asdict; keys must match the state layout in
   docs/ARCHITECTURE.md §4 exactly.

EXAMPLE
-------
    a = Asset.create(payload, owner="did:sc:biogen.hk", height=1180)
    a2 = transition(a, "SHIPMENT_DEPART", actor=a.owner, payload={...})
    assert a2.status is AssetStatus.IN_TRANSIT
    transition(a2, "SALE", actor=...)   # -> ILLEGAL_TRANSITION

PITFALLS
--------
* Do not allow CUSTODY_TRANSFER from QUARANTINED/RECALLED; that is the whole
  point of the freeze.
* Expiry comparison uses the block date (UTC), not local time.
* Keep `status` and `flags` separate: QUARANTINED is a status, EXCURSION is a
  fact about the temperature history.
* Do not let the same event advance two transitions (idempotency by event_seq).

ACCEPTANCE TESTS
----------------
- tests/test_asset.py::test_every_edge_in_diagram
- tests/test_asset.py::test_every_non_edge_rejected
- tests/test_asset.py::test_transfer_blocked_when_recalled
- tests/test_asset.py::test_duplicate_asset_id_rejected
"""
