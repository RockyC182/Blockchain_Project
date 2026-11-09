"""
traceledger.identity.registry
=============================
Element: L0.3 - actors, roles, certifications, permission matrix

WHAT THIS FILE OWNS
-------------------
Who may submit which transaction type, and which certifications they must hold.
This is the supply-chain analogue of an access-control list, and it is the
first thing a curious marker will try to break.

DATA CONTRACT
-------------
Actor
    {"did": "did:sc:coldmove.hk",
     "roles": ["CARRIER"],
     "certs": {"GDP_COLD": {"valid_until_ms": 1796000000000, "doc_hash": "sha256:..."}},
     "revoked_at": null,
     "reputation": 100}

Roles: PRODUCER, CARRIER, WAREHOUSE, CUSTOMS, CLINIC, AUDITOR, INSURER,
       ARBITRATOR, VALIDATOR.

PERMISSIONS: dict[role, set[tx_type]] - default deny.

IMPLEMENTATION STEPS
--------------------
1. Define the matrix (copy from docs/FRAMEWORK.md L0.3 and extend as needed).
2. authorize(actor, tx_type) -> None | AuthError: no role -> PERMISSION_DENIED;
   revoked -> KEY_REVOKED.
3. require_cert(actor, cert, at_ms) -> None | AuthError: missing ->
   CERT_MISSING; expired -> CERT_EXPIRED with the expiry in details.
4. Asset-class rules: a `VAC-` batch may only move between GDP_COLD-certified
   holders; a `LUX-` batch may require a provenance certificate. Keep this as a
   policy map, not an if-chain.
5. Admission: governance tx ADMIT_ACTOR {did, roles, certs, doc_hash};
   majority of validator power; effective next epoch.
6. Revocation: governance tx REVOKE_ACTOR; sets revoked_at; the actor can still
   be read but cannot submit.
7. Reputation (optional): start at 100, -20 per rejected oracle reading,
   -50 per equivocation; below 0 -> auto-suspend and flag for review.

EXAMPLE
-------
    authorize(actor, "ASSET_CREATE")        # carrier -> PERMISSION_DENIED
    require_cert(carrier, "GDP_COLD", at_ms=1795000000000)  # -> CERT_EXPIRED

PITFALLS
--------
* Time: always evaluate certificate expiry against BLOCK time, never
  time.time(), or two nodes evaluating the same tx disagree.
* Role checks must happen inside execution (deterministic), not only in the API.
  A malicious peer can submit a tx that never passed your API.
* An actor with role VALIDATOR is not automatically allowed to move assets.
* Do not hard-code DIDs in contracts; look them up in the registry.

ACCEPTANCE TESTS
----------------
- tests/test_registry.py::test_default_deny
- tests/test_registry.py::test_cert_expiry_uses_block_time
- tests/test_registry.py::test_revoked_actor_cannot_submit
- tests/test_registry.py::test_multi_role_actor
"""
