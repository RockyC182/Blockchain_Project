"""
tests/test_block
================
Element: L1.3

CASES
-----
- test_golden_block_hash              docs/EXAMPLES.md §3
- test_merkle_root_changes_when_body_changes
- test_seals_do_not_change_hash       adding a seal keeps block.hash stable
- test_tx_count_is_hashed             same txs, forged tx_count -> different hash
- test_empty_block_sentinel_root
- test_json_roundtrip_is_lossless     to_json -> from_json -> equal hash
- test_header_field_order_irrelevant  dict order cannot change the hash
- test_genesis_block_shape            height 0, prev "0"*64, proposer "genesis"
- test_rejects_tx_count_mismatch

NOTE
----
The golden block hash depends on prev_hash; use the placeholder
"sha256:" + "ab"*32 from the example, not a real block.
"""
