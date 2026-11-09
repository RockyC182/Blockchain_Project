"""
scripts/verify_certificate
==========================
Element: L6.3 - offline verifier (the strongest 40 seconds of the demo)

CONSTRAINTS
-----------
Must run with: no node, no database, no network. Only the certificate JSON, the
standard library, and core/canonical.py + core/merkle.py (+ Ed25519 verify).

USAGE
-----
    python scripts/verify_certificate.py cert.json
    python scripts/verify_certificate.py cert.json --json

OUTPUT
------
    VALID — 41 events, 41 proofs, 3 seals at height 1284
    or
    INVALID — event seq 3: merkle proof does not reconstruct block 1284

IMPLEMENTATION STEPS
--------------------
1. Load JSON; check version == "traceledger-cert/1".
2. For each event: recompute tx_id from the payload; fold the Merkle proof;
   compare with the header merkle_root; check the header hash; check prev_hash
   linkage across the included headers.
3. Verify the issuer signature over canonical_bytes(cert without signature).
4. Verify redacted fields are commitments: sha256(committed value) matches.
5. Print one line per failure (all of them), then the summary; exit 3 on
   invalid, 0 on valid, 2 on malformed input.
6. --json emits a machine-readable report for CI.

PITFALLS
--------
* Do not import anything from api/ or core.node - that would pull in SQLite and
  defeat the point of an offline verifier.
* Do not trust the certificate's claimed merkle_root; recompute it.
* Exit codes matter: CI and the demo script depend on them.
"""
