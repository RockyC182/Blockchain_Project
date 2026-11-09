"""
traceledger.domain.documents
============================
Element: L4.4 - off-chain document anchoring

WHY
---
A certificate of analysis is 1-10 MB. On-chain storage would grow the ledger
without adding trust. Anchor the SHA-256, keep the file content-addressed
off-chain, verify on demand.

DATA CONTRACT
-------------
DocRef
    {"name": "certificate_of_analysis.pdf",
     "mime": "application/pdf",
     "size": 482133,
     "sha256": "sha256:...",
     "cid": "bafy...",              # IPFS-shaped id, or "local:<sha256>"
     "uploaded_by": "did:sc:biogen.hk",
     "uploaded_at_ms": 1795000000000,
     "doc_type": "COA" | "GDP_CERT" | "CUSTOMS_DECL" | "INSPECTION"}

Store layout:  data/docs/<sha256-hex>          (content addressed, dedupes)
Index:         data/docs/index.json            (name -> sha256, for humans)

IMPLEMENTATION STEPS
--------------------
1. put(file_bytes, name, doc_type, actor) -> DocRef: stream-hash, write to the
   content-addressed path with O_EXCL (if it exists, reuse - identical bytes),
   cap size at 25 MB, reject executables and unknown MIME types.
2. get(sha256) -> bytes; 404 -> DOC_NOT_FOUND.
3. verify(ref) -> bool: recompute the hash of the stored bytes and compare with
   const-time equality.
4. Anchor: the DocRef (metadata + hash) goes into the event payload; the bytes
   never do. Enforce a 2 KB cap on the DocRef.
5. IpfsStub: a class with the same interface that would call an IPFS node; for
   the demo it delegates to the local store and sets cid="local:<sha256>".
   This is where you explain in the report that swapping in a real node is a
   one-class change.
6. Sanitise names (strip paths, limit 128 chars) - never trust a filename.

EXAMPLE
-------
    ref = put(open("coa.pdf","rb").read(), "COA_L04.pdf", "COA", actor)
    assert ref.sha256 == "sha256:..." and ref.cid == "local:..."
    assert verify(ref)

PITFALLS
--------
* Do not store base64 of the file in the tx payload "just for the demo" - it
  will be 1 MB and exceed max_tx_bytes.
* Never trust the client's claimed sha256; recompute server-side.
* Deleting the file makes verification fail forever; document the pinning /
  replication requirement.
* Path traversal via `name` is a real vulnerability; use only the hash as the
  filename.

ACCEPTANCE TESTS
----------------
- tests/test_documents.py::test_put_is_content_addressed
- tests/test_documents.py::test_same_bytes_dedupe
- tests/test_documents.py::test_tampered_file_fails_verify
- tests/test_documents.py::test_oversized_file_rejected
- tests/test_documents.py::test_filename_sanitised
"""
