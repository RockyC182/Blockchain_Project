"""
tests/test_provenance
=====================
Elements: L4.3, L4.5

CASES
-----
- test_journey_is_ordered_by_seq
- test_journey_includes_block_and_proof_ref
- test_verify_ok_on_clean_asset
- test_verify_detects_deleted_event          custody_continuity
- test_verify_detects_document_change        documents
- test_verify_detects_signature_tamper
- test_verify_detects_event_seq_gap
- test_verify_reports_first_failure_height
- test_quarantined_asset_is_authentic_but_not_compliant
- test_forward_trace_matches_fixture         exactly 2 clinics, 1200 units
- test_backward_trace_lists_all_handlers
- test_recall_scope_excludes_unrelated_batches

FIXTURE
-------
The seeded demo scenario (seed 42) with a hand-computed expected impact set:
    sites: [did:sc:qmc.hk, did:sc:pwh.hk], units: 1200
"""
