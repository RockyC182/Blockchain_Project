"""
traceledger.audit.verifier
==========================
Element: L6.3 / L4.3 - independent verification

WHY
---
"Trust me, the dashboard says verified" is worth nothing. This module recomputes
every hash, signature and proof from the raw stored bytes and reports the FIRST
failure with its height. It is also the function the Tamper Lab calls.

FUNCTIONS
---------
    verify_chain(repo, from_height=0) -> ChainReport
        ChainReport(ok, height, tx_count, checks[], first_invalid)

    verify_block(block, prev_block, state_before) -> BlockReport
    verify_tx_inclusion(tx_id, block) -> bool
    verify_asset(repo, asset_id) -> VerificationReport   # delegates to domain

CHECKS (run all, report all, but stop the chain scan at the first bad block)
---------------------------------------------------------------------------
    1. header hash recomputes
    2. prev_hash links to height-1
    3. merkle_root recomputes from tx ids
    4. every tx_id recomputes from its body
    5. every signature verifies with the key valid AT THAT HEIGHT
    6. state_root recomputes after executing the block (expensive; optional flag)
    7. seals: quorum, distinct, valid, proposer absent
    8. timestamps monotonic (allow equal, reject decreasing)
    9. tx_count matches

IMPLEMENTATION STEPS
--------------------
1. Stream blocks in batches of 100; never load the whole chain.
2. Recompute state_roots only with --deep (default: sample every 100th block) so
   /chain/validate stays under a second for the demo.
3. Return structured failures: {check, height, tx_id, expected, got}.
4. Use compare_digest for hash comparisons.
5. `verify_chain` must be side-effect free: open the repository read-only.
6. Timing: record elapsed per check; the report's evaluation table uses it.

EXAMPLE
-------
    r = verify_chain(repo)
    # ChainReport(ok=False, height=1284,
    #   first_invalid={"check":"merkle_root","height":1284,
    #                  "expected":"sha256:d0048b71...","got":"sha256:9b31d0e2..."})

PITFALLS
--------
* Verify signatures with the DID document at the block height, not the current
  one (key rotation).
* Do not catch exceptions and return ok=True; a crash during verification is a
  failure, not a pass.
* Recomputing state roots from the current state instead of replaying from the
  snapshot gives false positives after a reorg.

ACCEPTANCE TESTS
----------------
- tests/test_verifier.py::test_valid_chain
- tests/test_verifier.py::test_detects_tampered_tx
- tests/test_verifier.py::test_detects_broken_link
- tests/test_verifier.py::test_reports_first_bad_height
- tests/test_verifier.py::test_deep_mode_matches_state_root
"""
