"""
tests/test_transaction
======================
Element: L1.2

CASES (happy path)
------------------
- test_golden_tx_ids                 matches docs/EXAMPLES.md
- test_sign_and_verify
- test_json_roundtrip

CASES (rejections - one per error code)
---------------------------------------
- test_bad_signature                 SIGNATURE_INVALID
- test_stale_timestamp               TIMESTAMP_SKEW (> 5 min)
- test_future_timestamp              TIMESTAMP_SKEW
- test_wrong_chain_id                CHAIN_ID_MISMATCH
- test_oversized_payload             PAYLOAD_TOO_LARGE (> 8 KiB)
- test_unknown_field                 SCHEMA_INVALID ("recipiant")
- test_unknown_type                  UNKNOWN_TX_TYPE
- test_negative_nonce                SCHEMA_INVALID
- test_tx_id_mismatch                MISMATCHED_TX_ID (wire id != recomputed)

ORDER
-----
- test_cheap_checks_run_before_signature: a tx with both a bad chain_id and a
  bad signature must report CHAIN_ID_MISMATCH (assert via monkeypatched verify
  call count, or by timing).

FIXTURES
--------
fixtures/*.json, signed by the deterministic test key. Generate them with
scripts/make_fixtures.py and commit them so the golden ids never drift.
"""
