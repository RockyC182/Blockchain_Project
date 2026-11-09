"""
traceledger.audit.certificate
=============================
Element: L6.3 - provenance certificate with selective disclosure

WHY
---
The certificate is the artefact a customs officer, insurer or clinic actually
receives. It must be verifiable offline, in a few milliseconds, by code that
does not trust the issuer's server.

FORMAT (docs/EXAMPLES.md §9)
----------------------------
    {"version": "traceledger-cert/1", "issued_at": ..., "chain_id": ...,
     "asset": {...}, "verdict": {"authentic": bool, "quality": "..."},
     "events": [{seq, type, height, tx_id, block_hash, merkle_proof, payload}],
     "disclosed": [...], "redacted": [...],
     "verification": {"command": ..., "offline": true, "signature": ...}}

IMPLEMENTATION STEPS
--------------------
1. build(asset_id, disclose: set[str]) -> dict:
       - include only the requested field groups (custody, temperature,
         documents, pricing)
       - replace omitted fields with their hash commitment, not by deleting the
         key (deleting breaks the signature)
       - attach a Merkle proof per event
       - attach the block headers for the event range (so the verifier can
         check linkage without the chain)
2. sign(): issuer key signs canonical_bytes(cert without signature). The
   signature proves WHO ISSUED the certificate; the proofs prove the DATA.
3. verify_certificate(cert) -> Report: pure function, stdlib + core only.
       a. version + schema
       b. recompute each event's tx_id from its payload
       c. recompute each Merkle root from the proof + header
       d. check each header hash and the prev_hash chain
       e. check the issuer signature
       f. check redacted fields are commitments (sha256 matches) not deletions
4. Export as JSON always; a printable HTML/PDF view is a rendering concern and
   must not contain more data than the JSON.
5. Include a `verification.command` line so a third party knows what to run.
6. Never include PII (patient, driver); use received_by_hash.

EXAMPLE
-------
    cert = build("VAC-PFZ-2026-L04-0091", disclose={"custody","temperature"})
    assert verify_certificate(cert).ok
    tampered = cert | {"events": [{**cert["events"][0], "payload": {"temp_mc": 4200}}]}
    assert verify_certificate(tampered).first_failure == "merkle_proof"

PITFALLS
--------
* Redaction by deletion invalidates every downstream hash; use commitments.
* The certificate must not depend on the database or the network at verify time.
* Do not put the full block in each event; that defeats the point of the proof.
* Sign the certificate AFTER all fields, including disclosures, are final.

ACCEPTANCE TESTS
----------------
- tests/test_certificate.py::test_offline_verify_with_node_stopped
- tests/test_certificate.py::test_tampered_event_fails
- tests/test_certificate.py::test_redaction_keeps_proofs_valid
- tests/test_certificate.py::test_missing_proof_fails
- tests/test_certificate.py::test_certificate_size_is_reasonable (< 100 KB)
"""
