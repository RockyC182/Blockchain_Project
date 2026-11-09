"""
traceledger.api
===============
Element: L6.1 - REST API (FastAPI)

    app.py               app factory, middleware, error handlers, static mount
    schemas.py           pydantic request/response models
    routes_chain.py      blocks, chain validation, metrics, health
    routes_assets.py     assets, journey, passport
    routes_actors.py     registry, auth challenge
    routes_contracts.py  policy listing and dry-run simulation
    routes_verify.py     verification reports, certificates, proofs

Rules: handlers validate input, call core.node.Node, map errors to the envelope
in docs/ARCHITECTURE.md §6. No business logic in this package.
"""
