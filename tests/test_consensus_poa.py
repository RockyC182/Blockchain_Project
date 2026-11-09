"""
tests/test_consensus_poa
========================
Element: L2.1

CASES
-----
- test_expected_proposer_is_deterministic   all nodes agree
- test_proposer_rotates_by_height
- test_round_advances_on_silent_proposer
- test_quorum_by_power_not_count            powers 1,1,1,4 need 5/7, not 3/4
- test_seal_binds_height                    a seal from height N fails at N+1
- test_duplicate_seals_counted_once
- test_proposer_cannot_seal_own_block
- test_equivocation_evidence_emitted
- test_validator_removed_after_evidence
- test_finality_at_two_thirds
- test_no_quorum_when_two_of_four_offline  -> NO_QUORUM, chain does not advance

POW (tests/test_consensus_pow.py)
---------------------------------
- test_mined_hash_meets_target
- test_verification_is_single_hash
- test_difficulty_retarget_up_and_down
- test_benchmark_row_written

NOTE
----
PoA tests must not sleep; drive the round timeout with a fake clock.
"""
