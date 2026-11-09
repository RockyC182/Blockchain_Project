"""
traceledger.domain.events
=========================
Element: L4.2 - event catalog and payload schemas

WHY
---
The ledger is an event log. If every developer invents payload keys, provenance
queries become archaeology. Declare each event once: who may send it, which
fields are required, which status transition it may cause.

SCHEMA FORMAT
-------------
    SCHEMAS[event_type] = {
      "roles": {"PRODUCER"},                 # default deny
      "required": ["gtin", "lot", "quantity"],
      "optional": ["note"],
      "types": {"quantity": int, "expiry_date": str},
      "transition": ("CREATED", "SHIPMENT_DEPART") or None,
      "doc_required": False,
    }

EVENT LIST (see docs/FRAMEWORK.md L4.2)
----------------------------------------
    ASSET_CREATE        PRODUCER            gtin, lot, quantity, expiry
    CUSTODY_TRANSFER    owner               from_location, to_location
    SHIPMENT_DEPART     CARRIER             location, vehicle_id
    SHIPMENT_ARRIVE     CARRIER             location
    TEMPERATURE_REPORT  CARRIER / oracle    device_id, seq, temp_mc
    QUALITY_ATTEST      WAREHOUSE           inspector_did, result, doc_hash
    CUSTOMS_HOLD        CUSTOMS             declaration_id
    CUSTOMS_CLEAR       CUSTOMS             declaration_id, doc_hash
    DELIVERY_CONFIRM    CLINIC              received_by_hash, condition
    SALE                CLINIC              buyer
    QUARANTINE_ORDER    contract            rule_id, reason
    RECALL_ORDER        PRODUCER / CUSTOMS  reason_code, scope
    ESCROW_LOCK         CLINIC              amount_cents
    ESCROW_RELEASE      contract            amount_cents, to
    ESCROW_REFUND       contract            amount_cents
    ESCROW_SPLIT        ARBITRATOR          carrier_bps, producer_bps
    DISPUTE_OPEN        any party           reason, evidence_hashes

IMPLEMENTATION STEPS
--------------------
1. Define SCHEMAS as a module-level constant; add a schema_version per event.
2. validate_payload(event_type, payload) -> None | SchemaError: unknown type,
   missing required, extra keys, wrong python type, string length limits,
   numeric ranges (temp_mc in -80_000..60_000).
3. Role check delegates to identity/registry.authorize.
4. Every event also carries, added by the state layer:
       event_seq (per asset, monotonic), tx_id, height, actor, block_time_ms
   Reject if event_seq != asset.event_seq + 1 -> EVENT_SEQ_GAP.
5. Provide EVENT_TYPES = frozenset(SCHEMAS) for the API and the UI.
6. Provide human labels + icons + colours in one place so the UI stays
   consistent: {"TEMPERATURE_REPORT": {"label": "Temperature reading",
   "tone": "neutral"}}.

EXAMPLE
-------
    validate_payload("TEMPERATURE_REPORT",
                     {"device_id": "iot:container-42", "seq": 1043, "temp_mc": 9400})
    validate_payload("ASSET_CREATE", {"gtin": "VAC-PFZ"})   # -> SchemaError: lot

PITFALLS
--------
* Do not accept arbitrary extra keys: they bloat the chain and hide typos.
* Keep schema validation pure (no state access); stateful checks belong to
  contracts and asset.transition.
* Enum values in payloads must be lowercase-stable strings, not Python enums,
  or JSON round-trips differ.
* Adding a field later: make it optional and bump the schema version; never
  rewrite old events.

ACCEPTANCE TESTS
----------------
- tests/test_events.py::test_every_schema_has_roles_and_types
- tests/test_events.py::test_missing_field_reports_field_name
- tests/test_events.py::test_unknown_type_rejected
- tests/test_events.py::test_numeric_ranges
"""
