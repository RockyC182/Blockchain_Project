"""
tests/test_contracts
====================
Elements: L3.3, L3.4, L3.5

ACCESS CONTROL
--------------
- test_transfer_to_uncertified_rejected
- test_transfer_of_quarantined_rejected
- test_transfer_of_recalled_rejected
- test_transfer_by_non_owner_rejected
- test_cert_expiry_uses_block_time
- test_self_transfer_rejected
- test_carrier_cannot_create_asset

QUALITY GATE
------------
- test_9min_excursion_no_quarantine
- test_42min_excursion_quarantine
- test_exactly_30min_boundary
- test_data_gap_blocks_release
- test_recompute_matches_stored_summary
- test_threshold_change_alters_verdict
- test_quarantine_is_idempotent

ESCROW
------
- test_release_once
- test_release_blocked_by_excursion
- test_refund_after_deadline_only
- test_split_sums_to_total             no lost cents
- test_dispute_freezes_release
- test_geofence_500m_tolerance

ENGINE / DSL (tests/test_policies.py, tests/test_engine.py)
-----------------------------------------------------------
- test_out_of_gas_aborts_tx
- test_unknown_action_rejected_at_load
- test_depth_limit
- test_empty_all_and_any_semantics
- test_explain_matches_evaluation
- test_dry_run_does_not_mutate
- test_trace_contains_every_rule
"""
