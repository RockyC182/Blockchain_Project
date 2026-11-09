"""
traceledger.api.routes_chain
============================
Element: L6.1 - chain, block explorer, health and metrics endpoints

ENDPOINTS
---------
    GET /api/v1/blocks?limit=20&cursor=1284
    GET /api/v1/blocks/{height}?full=0|1
    GET /api/v1/blocks/{height}/txs
    GET /api/v1/chain/validate?deep=0
    GET /api/v1/chain/info
    GET /api/v1/metrics
    GET /health
    WS  /ws

BEHAVIOUR
---------
1. /blocks is cursor-paginated descending by height; cursor = last height seen.
2. /blocks/{h}: 404 BLOCK_NOT_FOUND; ?full=1 returns tx bodies (the UI needs it
   for the Merkle viewer), default returns tx ids only to keep payloads small.
3. /chain/validate: runs audit.verifier.verify_chain in a thread; cached for
   5 s; returns first_invalid with expected/got.
4. /metrics: tps over the last 60 s, block time p50/p95, mempool size,
   rejection counts by code, finalized height, peer count, proof verify time.
5. /ws: push {type: "new_block"|"new_tx"|"reorg", payload}. Send a heartbeat
   every 15 s; drop slow clients rather than buffering without bound.
6. /health returns 200 ok, 503 degraded (no quorum / db integrity false).

EXAMPLE
-------
    GET /api/v1/blocks?limit=2
    {"items": [{"height": 1284, "hash": "sha256:8157...", "tx_count": 4,
                "proposer": "did:sc:coldmove.hk", "finalized": true,
                "timestamp_ms": 1795003603123}], "next_cursor": 1284}

PITFALLS
--------
* Unbounded limit: clamp to 100, or one request can pull the whole chain.
* Do not JSON-encode the entire state for /chain/info; return heights, roots,
  counts and the genesis hash.
* WebSocket reconnects: the client must resync from the last height it saw;
  send a `since` query parameter.
"""
