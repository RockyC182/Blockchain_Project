"""
traceledger.identity.auth
=========================
Element: L0.2 / L6.1 - API authentication (signature challenge)

WHY NOT PASSWORDS
-----------------
The API has no password database. An actor proves control of a key by signing a
server-issued nonce; the server returns a short-lived bearer token. This keeps
the demo honest: authentication is the same primitive as transaction signing.

FLOW
----
    GET  /api/v1/auth/challenge?did=did:sc:biogen.hk
         -> {"nonce": "b64...", "expires_ms": 1795000060000}
    POST /api/v1/auth/verify {"did", "nonce", "sig"}
         -> {"token": "...", "expires_ms": ..., "roles": [...]}
    Authorization: Bearer <token>   on every write endpoint

IMPLEMENTATION STEPS
--------------------
1. Issue a 32-byte random nonce, store (did -> nonce, expires) with a 60 s TTL,
   single use. Delete on use, even on failure, to stop replay.
2. Verify the signature over canonical_bytes({"did","nonce"}) using the active
   key at the current height.
3. Token: HMAC-SHA256 over {did, roles, exp} with a per-process secret, or a
   short JWT. Keep it under 1 KB; 30-minute expiry; no refresh token.
4. Middleware: parse the token, attach request.state.actor; write endpoints
   require it; read endpoints are public (the chain is public within the
   consortium).
5. Server-side re-check: the handler must still verify that tx.sender ==
   actor.did. A valid token for A must never authorise a tx from B.
6. Rate limit: 600 requests/minute per DID, 10 auth attempts/minute.

EXAMPLE
-------
    curl -s "localhost:8001/api/v1/auth/challenge?did=did:sc:biogen.hk"
    # {"nonce":"...","expires_ms":...}
    # sign canonical_bytes({"did":"did:sc:biogen.hk","nonce":"..."})
    curl -s -X POST localhost:8001/api/v1/auth/verify -d '{"did":"...","nonce":"...","sig":"..."}'

PITFALLS
--------
* Reusing a nonce is a replay vulnerability; delete it on first use.
* Do not trust the roles stored in the token forever - re-read the registry on
  sensitive operations (revocation must take effect).
* Tokens in query strings end up in logs; use the Authorization header only.
* For the demo, provide `--dev-token` that mints a token for a seeded actor so
  the marker can click around; gate it behind an explicit flag and log a warning.

ACCEPTANCE TESTS
----------------
- tests/test_auth.py::test_nonce_single_use
- tests/test_auth.py::test_expired_nonce_rejected
- tests/test_auth.py::test_token_for_other_did_rejected
- tests/test_auth.py::test_revoked_actor_token_stops_working
"""
