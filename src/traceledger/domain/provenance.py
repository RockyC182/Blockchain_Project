"""
traceledger.domain.provenance
=============================
Elements: L4.3 (verification) + L4.5 (recall traceability)

WHY
---
This module produces the two deliverables a user actually cares about:
"show me everything that happened to this batch, and prove it" and "which
clinics received it?". It exercises every lower layer, which makes it the best
end-to-end test in the project.

DATA CONTRACT
-------------
build_journey(asset_id) -> list[JourneyEvent]
    JourneyEvent(seq, type, height, tx_id, actor, timestamp_ms, location,
                 payload, proof_ref)

verify_asset(asset_id) -> VerificationReport
    VerificationReport(asset_id, ok, confidence, checks[], first_failure)
    Check(name, ok, detail, count?)
    confidence: "full" | "partial" | "failed"

trace_forward(asset_id) -> RecallImpact
    RecallImpact(asset_id, units, sites[], custody_chain[], deadline_ms)

trace_backward(unit_or_asset_id) -> list[JourneyEvent]

IMPLEMENTATION STEPS
--------------------
1. Load the asset and its events ordered by event_seq (never by timestamp: two
   events can share a millisecond).
2. build_journey: for each event, attach block height/hash and a Merkle proof
   reference (compute on demand, do not store proofs).
3. verify_asset - run checks in this order and STOP at the first failure to set
   first_failure, but continue running the rest so the UI can show all checks:
       a. asset exists, created at height >= genesis
       b. event_seq has no gaps and starts at 1
       c. custody continuity: each transfer's sender == previous owner
       d. signatures valid against the DID document AT THAT HEIGHT
       e. block linkage: every block in range links to its parent
       f. merkle inclusion for every event's tx
       g. document hashes still match the files
       h. quality summary recomputes to the stored verdict
4. Distinguish "authentic" (a-f) from "compliant" (g-h). The UI must not show
   a green "verified" badge for a quarantined batch - show "record authentic,
   batch quarantined".
5. trace_forward: BFS over CUSTODY_TRANSFER and SALE events; collect recipients
   with role CLINIC; include units and contact hashes, never PII.
6. trace_backward: walk the same events in reverse to list every handler.
7. Cache the journey per (asset_id, tip_hash) for 30 s; the dashboard polls.

EXAMPLE
-------
    r = verify_asset("VAC-PFZ-2026-L04-0091")
    assert r.ok is True
    assert r.checks["signatures"].count == 41

    r = verify_asset(tampered_id)
    assert r.first_failure.check == "merkle_inclusion"
    assert r.first_failure.height == 1284

PITFALLS
--------
* Ordering by timestamp_ms gives non-deterministic timelines when events share a
  millisecond. Use event_seq.
* Verifying with current keys instead of height-appropriate keys (see did.py).
* A recall scope may include downstream assets created by splitting a batch;
  follow the graph, do not stop at direct children.
* Return reasons, not booleans. "False" is useless in a demo; "merkle_inclusion
  failed at height 1284" is the demo.

ACCEPTANCE TESTS
----------------
- tests/test_provenance.py::test_journey_is_ordered_by_seq
- tests/test_provenance.py::test_verify_detects_deleted_event
- tests/test_provenance.py::test_verify_detects_document_change
- tests/test_provenance.py::test_forward_trace_matches_fixture
- tests/test_provenance.py::test_quarantined_asset_is_authentic_but_not_compliant
"""
