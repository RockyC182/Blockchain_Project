"""
traceledger.api.routes_verify
=============================
Element: L6.1 / L6.3 - verification, proofs and certificates

ENDPOINTS
---------
    GET  /api/v1/assets/{asset_id}/verify
    GET  /api/v1/transactions/{tx_id}
    GET  /api/v1/transactions/{tx_id}/proof
    GET  /api/v1/blocks/{height}/proof/{tx_id}
    GET  /api/v1/assets/{asset_id}/certificate?disclose=custody,temperature
    POST /api/v1/verify/certificate          # verify an uploaded certificate
    POST /api/v1/verify/proof                # verify (root, leaf, proof)

IMPLEMENTATION STEPS
--------------------
1. /assets/{id}/verify -> domain.provenance.verify_asset; ALWAYS 200, with
   ok=false and first_failure inside (a failed verification is a valid answer,
   not an HTTP error). Only a missing asset is 404.
2. /transactions/{id}/proof -> load the block, build the tree, prove(index),
   return the canonical JSON proof from merkle.py.
3. /assets/{id}/certificate -> audit.certificate.build + sign; Content-Type
   application/json; Content-Disposition attachment with a stable filename.
4. /verify/certificate accepts a JSON body (not multipart) and runs the offline
   verifier; it must work even if the node has no peers.
5. Cache proofs per (block_hash, tx_id) - they are immutable.

EXAMPLE
-------
    GET /api/v1/transactions/sha256:cc38c60f.../proof
    {"tx_id": "...", "block_height": 1284,
     "block_hash": "sha256:8157b044...", "index": 2,
     "siblings": [{"hash": "sha256:a4e53bb3...", "side": "right"},
                  {"hash": "sha256:a3076a8d...", "side": "left"}]}

PITFALLS
--------
* Do not return 500 when verification finds tampering - that is a successful
  verification with a negative result.
* Proof index must be the position in the ORIGINAL block tx list.
* Certificates contain a signature; do not regenerate the `issued_at` on every
  request or the document becomes non-reproducible. Cache by (asset, disclose).
"""
