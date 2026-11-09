"""
tests/test_canonical
====================
Element: L1.1

CASES
-----
- test_key_order_irrelevant          {"a":1,"b":2} == {"b":2,"a":1}
- test_float_rejected               {"temp": 4.2} -> NonDeterministicPayload
- test_bool_not_coerced_to_int      {"ok": True} stays true (not 1)
- test_nested_float_rejected        {"a":{"b":[1,2.0]}} -> raises, path reported
- test_nfc_normalization            "café" (NFD) == "café" (NFC)
- test_control_chars_rejected       "a\x00b" -> raises
- test_depth_limit                  40 nested dicts -> DepthExceeded
- test_bytes_and_set_rejected
- test_hash_object_is_stable        same input twice, different processes
- test_sha256_file_matches_hashlib  streaming vs one-shot
- test_assert_hash_format           rejects "sha256:XYZ", accepts lowercase hex

PROPERTY (optional, hypothesis)
-------------------------------
- any jsonable dict -> canonical_bytes -> json.loads -> same object
- reordering keys never changes the hash

RUN
---
    PYTHONHASHSEED=0 pytest tests/test_canonical.py
    PYTHONHASHSEED=random pytest tests/test_canonical.py
"""
