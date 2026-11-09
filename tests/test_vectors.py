"""
tests/test_vectors
==================
The golden vectors from docs/EXAMPLES.md §10. Write these FIRST, before the
implementation, and never edit a vector to make a test pass - edit the code.

WHY
---
If canonicalization, domain separation, hashing or header layout drift, these
tests fail immediately, on your machine, instead of as a mysterious fork during
the demo.

VECTORS
-------
    canonical_bytes({"b": 1, "a": "café"}) == b'{"a":"caf\xc3\xa9","b":1}'

    TX_IDS:
      asset_create       sha256:414fe0698da85f26dc7dd15b13b4ce040b88a39dd05cdcb828a2e95f6046f89f
      custody_transfer   sha256:62447be8618dbe23ed0784871026d7c3adf4cfcdb3b04b6ce869d68323651a40
      temperature_report sha256:cc38c60fa38e91748b9d40e67b5ff132a5929e96754ecd110f07f951c71ee7c4
      delivery_confirm   sha256:fb201be1159d40953b410444d09203b226fdb0bb38abd542d11a6c4e6afc3a68

    MERKLE_ROOT sha256:d0048b7110991b2fec9f05c03d3865f42b873f8045e05f43df34181ce63249b6
    STATE_ROOT  sha256:ce4309b7bab900e70a7b7b3c79e05e923c21356ba651de62d1ec3b6bf2da334f
    BLOCK_HASH  sha256:8157b0448e1dcf19b972899a72db92b966a0c80b7f9123a50e6cc32e5a6ab0ba

    PROOF for index 2:
      right a4e53bb34d8a05425166dff71abab93b56c949d3f5fc0ebfe7cc631a75ed8741
      left  a3076a8d2aacda7eb4d6534301da6c42dde657b2e682e7842467d731c0b8ba22

TESTS
-----
- test_canonical_vector
- test_tx_ids
- test_merkle_root
- test_state_root
- test_block_hash
- test_proof_verifies
- test_vectors_reproduce_under_random_hash_seed (run pytest with PYTHONHASHSEED=random)

PITFALLS
--------
* The state root depends on the exact state fixture; if you change the fixture,
  regenerate all four values together and document it in docs/EXAMPLES.md.
* Copy values with the "sha256:" prefix stripped only where the function expects
  raw hex; mixing them is the most common test bug.
"""
