"""
tests/test_did
==============
Element: L0.2

CASES
-----
- test_parse_and_make
- test_rejects_malformed_did           uppercase, spaces, > 128 chars
- test_key_at_height_across_rotation
- test_revoked_key_still_verifies_old_signatures
- test_rotate_appends_new_key
- test_exactly_one_active_key
- test_duplicate_key_ids_rejected
- test_did_document_has_no_pii         no email/phone keys allowed
- test_resolve_unknown_returns_none
"""
