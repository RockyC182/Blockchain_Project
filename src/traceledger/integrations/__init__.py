"""
traceledger.integrations
========================
Element: L5 - the boundary between the chain and the physical world

    oracle.py        signed IoT readings, 2-of-3 quorum, replay + plausibility
    iot_simulator.py deterministic CSV trace replay for the demo
    erp_connector.py idempotent CSV import
    ipfs_stub.py     content-addressed document storage behind an IPFS-shaped API

Everything here is untrusted input. Treat it like a public API: validate, rate
limit, reject loudly, and never let it write state directly.
"""
