"""
traceledger.core.crypto
=======================
Element: L0.2 - Ed25519 keys, signatures, DID derivation

WHAT THIS FILE OWNS
-------------------
Key generation, signing, verification, key serialization, and the local keystore.
No networking, no permissions (that is identity/registry.py).

WHY ED25519
-----------
* deterministic signatures: no nonce reuse catastrophe, reproducible tests
* fast: ~50 us verify, ~15 000 sig/s on one core
* compact: 32-byte keys, 64-byte signatures

DEPENDENCY
----------
    cryptography>=42   (pip install cryptography)
This is the only native dependency in the project. If it fails to install on
the marker's machine, the whole demo fails - so pin the version in
requirements.txt and test on a clean venv.

DATA CONTRACT
-------------
PrivateKey
    .seed: bytes[32]                 (never leaves the process)
    .public_key() -> PublicKey
    .sign(msg: bytes) -> str         "base64url:<sig>"
    .to_keystore_json()

PublicKey
    .raw: bytes[32]
    .verify(msg: bytes, sig_b64: str) -> bool

Keystore file  data/keys/<did>.json   (chmod 0600, gitignored)
    {"did": "...", "key_id": "did:sc:x#key-1",
     "alg": "ed25519", "seed_b64": "...", "created_at_ms": 0}

IMPLEMENTATION STEPS
--------------------
1. generate() -> PrivateKey using Ed25519PrivateKey.generate(); derive public.
2. sign(): base64.urlsafe_b64encode(sig).rstrip(b"=") with the "base64url:"
   prefix. Decoding must re-pad and accept both padded and unpadded input.
3. verify(): return False (never raise) on bad encoding, but log at DEBUG.
   The caller decides the error code (SIGNATURE_INVALID).
4. did_from_pubkey(pk) -> "did:sc:" + base32(sha256(b"did:" + pk.raw))[:20]
   lowercased, no padding. Used only when an organisation DID is not registered.
5. load_or_create_keystore(did, path): refuse to overwrite an existing file;
   set mode 0o600 via os.chmod after creation (umask is not enough).
6. rotate_key(did): create #key-2, keep #key-1 in the DID document with
   revoked_at = block height. Old signatures stay valid because verification
   uses the key document AT THE BLOCK HEIGHT of the transaction.

EXAMPLE
-------
    sk = PrivateKey.generate()
    msg = canonical_bytes(tx_body)
    sig = sk.sign(msg)
    assert sk.public_key().verify(msg, sig)
    assert not sk.public_key().verify(msg + b" ", sig)

PITFALLS
--------
* Do not sign tx_id - sign the canonical body. Otherwise rotation and
  re-serialization break verification.
* Do not compare signatures with ==; use the library's verify.
* Never log the seed, not even truncated. Never include keys in the zip.
* base64url is not base64: '+' and '/' must not appear in output.

ACCEPTANCE TESTS
----------------
- tests/test_crypto.py::test_sign_verify_roundtrip
- tests/test_crypto.py::test_tampered_message_fails
- tests/test_crypto.py::test_wrong_key_fails
- tests/test_crypto.py::test_malformed_base64_returns_false
- tests/test_crypto.py::test_keystore_permissions_0600
"""
