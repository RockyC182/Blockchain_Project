"""
tests/test_certificate
======================
Element: L6.3

CASES
-----
- test_build_contains_every_event
- test_offline_verify_with_node_stopped     run in a subprocess with no server
- test_tampered_event_fails                 first_failure == "merkle_proof"
- test_redaction_keeps_proofs_valid         commitments, not deletions
- test_missing_proof_fails
- test_wrong_issuer_signature_fails
- test_certificate_under_100kb_for_50_events
- test_verification_command_is_correct
- test_no_pii_in_certificate                scan for email/phone patterns

GOLDEN
------
Keep one committed certificate fixture (cert_golden.json) and verify it on
every run. If the format changes, the diff is visible in review.
"""
