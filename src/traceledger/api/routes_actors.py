"""
traceledger.api.routes_actors
=============================
Element: L6.1 + L0.3 - registry and authentication endpoints

ENDPOINTS
---------
    GET  /api/v1/actors
    GET  /api/v1/actors/{did}
    GET  /api/v1/auth/challenge?did=...
    POST /api/v1/auth/verify
    POST /api/v1/actors/{did}/certifications      (admin/governance only)

IMPLEMENTATION STEPS
--------------------
1. Public actor view: did, label, roles, certification names + expiry, active
   key id, reputation. NEVER: seed, private endpoints, contact details.
2. Challenge: 32 random bytes, 60 s TTL, single use (identity/auth.py).
3. Verify: signature over canonical_bytes({"did","nonce"}) -> bearer token.
4. Certification upload: requires the actor's own signature or a governance
   majority; anchors the cert document hash via domain/documents.py.
5. Directory listing powers the "who is who" panel in the UI.

EXAMPLE
-------
    GET /api/v1/actors
    [{"did": "did:sc:coldmove.hk", "label": "ColdMove Logistics",
      "roles": ["CARRIER"], "certs": {"GDP_COLD": "2026-11-30"},
      "reputation": 100}]

PITFALLS
--------
* A public actor list is fine; leaking who holds which key is not.
* Do not let an actor self-issue a certification - that defeats the trust model.
* Token expiry vs certification expiry are different clocks; do not conflate.
"""
