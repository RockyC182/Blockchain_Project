"""
traceledger.identity.did
========================
Element: L0.2 - DID documents and key lifecycle

WHY NOT JUST A PUBLIC KEY
-------------------------
A public key is not an identity. A DID document gives you a stable name
("did:sc:coldmove.hk") that survives key rotation, plus the metadata a verifier
needs: which key was valid at which height, what the entity's role is, where its
API lives.

DATA CONTRACT
-------------
DID string:  did:sc:<org-slug>          e.g. did:sc:coldmove.hk
             did:sc:iot:<device-id>     e.g. did:sc:iot:container-42
Key id:      <did>#key-<n>

DidDocument (stored in genesis, updated by governance tx)
    {
      "did": "did:sc:coldmove.hk",
      "keys": [
        {"id": "did:sc:coldmove.hk#key-1", "pub": "base64url:...",
         "created_at": 1180, "revoked_at": 3400},
        {"id": "did:sc:coldmove.hk#key-2", "pub": "base64url:...",
         "created_at": 3400, "revoked_at": null}
      ],
      "roles": ["CARRIER"],
      "endpoints": {"api": "https://coldmove.example/api"},
      "updated_at": 3400
    }

IMPLEMENTATION STEPS
--------------------
1. parse(did) -> (method, slug); reject uppercase in the slug, spaces, and
   anything longer than 128 chars.
2. make_did(org_slug) -> did:sc:<slug>; make_device_did(device_id) ->
   did:sc:iot:<device_id>.
3. resolve(did, at_height) -> DidDocument | None; key_at(doc, height) returns
   the key valid at that height: created_at <= height < revoked_at. THIS is the
   function historical verification must use.
4. rotate(doc, new_pub, height): append #key-n+1, set revoked_at on the old key,
   bump updated_at. Never delete a key - old signatures must stay verifiable.
5. validate_document(doc): unique key ids, exactly one active key, roles known,
   pub keys 32 bytes.
6. DID registry persistence: store documents in state["actors"] (or a dedicated
   map) so resolution is deterministic and works offline.

EXAMPLE
-------
    doc = resolve("did:sc:coldmove.hk", at_height=1200)
    key = key_at(doc, 1200)               # key-1
    assert key.id == "did:sc:coldmove.hk#key-1"
    assert key_at(doc, 3500).id == "did:sc:coldmove.hk#key-2"

PITFALLS
--------
* Verifying with the CURRENT key instead of the key at the block height breaks
  every historical transaction after a rotation. This is the classic bug.
* A revoked key must still verify signatures made before revocation, otherwise
  the chain becomes unverifiable when someone rotates.
* Do not put email/phone in the DID document; that is PII. Hash it off-chain.

ACCEPTANCE TESTS
----------------
- tests/test_did.py::test_parse_and_make
- tests/test_did.py::test_key_at_height_across_rotation
- tests/test_did.py::test_revoked_key_still_verifies_old_signatures
- tests/test_did.py::test_rejects_malformed_did
"""
