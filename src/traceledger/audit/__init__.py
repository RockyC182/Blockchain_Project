"""
traceledger.audit
=================
Element: L6.3 - independent verification

    verifier.py     full-chain and per-asset verification (recompute everything)
    certificate.py  exportable, offline-verifiable provenance certificate

The audit package must depend only on core/ and the standard library, so that
scripts/verify_certificate.py can run with no node, no database and no network.
"""
