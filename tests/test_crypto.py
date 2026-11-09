"""
tests/test_crypto
=================
Element: L0.2

CASES
-----
- test_sign_verify_roundtrip
- test_tampered_message_fails          one flipped byte
- test_wrong_key_fails
- test_malformed_base64_returns_false  no exception leaks
- test_signature_is_deterministic      same key + message -> same sig (Ed25519)
- test_base64url_has_no_padding_or_plus_slash
- test_did_from_pubkey_is_stable
- test_keystore_written_with_0600
- test_keystore_refuses_to_overwrite
- test_key_rotation_keeps_old_signature_valid   (uses did.key_at(height))
- test_revoked_key_rejected_for_new_tx

FIXTURE
-------
    KEY = PrivateKey.from_seed(b"\x01" * 32)
    expected public key and did are constants in the test.

NOTES
-----
* Never assert on the seed or print it on failure.
* The rotation test belongs here only if did.py is importable without a DB;
  otherwise put it in tests/test_did.py.
"""
