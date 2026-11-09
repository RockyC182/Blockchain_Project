"""
traceledger.core.consensus
==========================
Elements: L2.1 (PoA) + L2.4 (PoW baseline)

TWO ENGINES, ONE INTERFACE
--------------------------
PoAEngine  - the system that runs. Known validators, round-robin proposer,
             >= 2/3 seals to finalise, equivocation slashing.
PoWEngine  - the baseline you benchmark. Same Block type, extra nonce in the
             header, difficulty target. Implementing it proves you understand
             why the permissioned design exists.

INTERFACE
---------
    expected_proposer(height, round) -> did
    propose(txs, state, prev, ts) -> Block
    validate_seal(block, seals) -> bool
    is_final(block) -> bool
    on_block(block) -> None        # track round, epoch, reputation

PoA DATA CONTRACT
-----------------
ValidatorSet
    validators: list[Validator(did, pubkey, power)]
    total_power: int
    quorum: int = floor(2 * total_power / 3) + 1
    expected_proposer(height, round): cumulative-power bucket over
        deterministic_order(height) - see step 2.

Seal(validator_did, sig, height, block_hash)
    sign the ASCII string "<height>:<block_hash>" (not the raw hash) so a
    signature cannot be replayed at another height.

PoW DATA CONTRACT
-----------------
Header gains {"nonce": int, "difficulty": int}; block hash = hash_object(header)
including the nonce; valid if int(hash_hex, 16) <= 2**(256 - difficulty).

IMPLEMENTATION STEPS
--------------------
1. Load validators from genesis; verify each pubkey is 32 bytes; reject
   duplicate DIDs; store an ordered list (order matters for rotation).
2. Proposer selection - deterministic, no randomness:
       seed = sha256(prev_hash_bytes)              # public, already fixed
       offset = int.from_bytes(seed[:8]) % total_power
       walk cumulative power to find the bucket -> proposer
   Then rotate by `round` so a silent proposer cannot stall the chain.
3. propose(): build the block (see block.py), sign the header hash, broadcast.
4. validate_seals(): distinct validators, each signature verifies against the
   DID document at that height, total power >= quorum, proposer absent.
5. Finality: a block with quorum seals is irreversible. Track
   finalized_height = max(height whose seals reached quorum).
6. Equivocation: keep (height, proposer) -> block_hash in a small map; if a
   second, different hash arrives, emit an EvidenceTx and remove the validator
   at the next epoch. Log loudly: this is a demo highlight.
7. Round timeout: if no block within round_timeout_ms, round += 1 and the next
   proposer starts. Reset round on a successful block.
8. PoW: mine(header) loops nonce, reports hashes tried (energy proxy), and
   returns the nonce; verify with a single hash. Retarget every 10 blocks
   toward a 5 s block time: difficulty += 1 if fast, -= 1 if slow (clamp 1..6).

EXAMPLE
-------
    eng = PoAEngine(validator_set, tally=0.667)
    blk = eng.propose(mempool.select_for_block(500, 2 << 20), state, prev, ts)
    seals = [v.sign(f"{blk.header.height}:{blk.hash}") for v in others[:3]]
    assert eng.validate_seals(blk, seals)
    assert eng.is_final(blk)

PITFALLS
--------
* Signing the bare hash lets a seal from height N be replayed at height M
  against an identical block. Always bind height.
* Quorum is over POWER, not over validator count. With equal power they
  coincide; with weights they do not - test with weights 1,1,1,4.
* Do not use `random` for proposer selection; every node must agree.
* A validator that is offline must not block liveness forever - hence rounds.
* PoW nonce must be inside the hashed header, otherwise mining does nothing.

ACCEPTANCE TESTS
----------------
- tests/test_consensus_poa.py::test_expected_proposer_is_deterministic
- tests/test_consensus_poa.py::test_quorum_by_power_not_count
- tests/test_consensus_poa.py::test_silent_proposer_advances_round
- tests/test_consensus_poa.py::test_equivocation_evidence
- tests/test_consensus_pow.py::test_mined_hash_meets_target
- tests/test_consensus_pow.py::test_difficulty_retarget
"""
