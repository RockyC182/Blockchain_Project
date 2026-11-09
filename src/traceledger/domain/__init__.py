"""
traceledger.domain
==================
Element: L4 - supply-chain semantics

    asset.py       batch/asset model + lifecycle state machine
    events.py      typed event catalog and payload schemas
    provenance.py  journey reconstruction, verification, recall trace
    documents.py   off-chain document anchoring (sha256 + CID)
    metrics.py     cold-chain statistics (min/max/excursion/MKT)

This package knows what a vaccine batch is. core/ must not.
"""
