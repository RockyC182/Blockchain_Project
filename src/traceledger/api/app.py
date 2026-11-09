"""
traceledger.api.app
===================
Element: L6.1 - application factory and cross-cutting middleware

WHAT THIS FILE OWNS
-------------------
create_app(cfg) -> FastAPI, middleware, exception handlers, router mounting,
static file serving for web/, lifespan startup/shutdown of the Node.

IMPLEMENTATION STEPS
--------------------
1. create_app(cfg): instantiate Node(cfg) in the lifespan context (NOT at import
   time - tests need to create several apps).
2. Middleware:
       * request id (ulid) -> response header X-Trace-Id, included in errors
       * timing (X-Response-Time-Ms) and a slow-request warning above 500 ms
       * CORS for the dashboard only (localhost) in dev
       * rate limit per DID, 600/min, in-memory sliding window
3. Exception handlers: TxError/AuthError/ValidationError -> the JSON envelope
   {"error": {"code", "message", "details", "trace_id"}} with the right status.
   A bare Exception -> 500 INTERNAL, log the traceback, never leak it to the
   client.
4. Mount: /api/v1 (routers), /docs (OpenAPI, enabled), / (web/index.html),
   /static (web/).
5. Lifespan shutdown: node.stop() flushes the snapshot and closes SQLite.
6. /health: {"status": "ok|degraded", "height": ..., "quorum": true,
   "db_integrity": true, "peers": n, "version": ...}. 503 when there is no
   quorum, so a load balancer (or the marker) can tell.
7. Caching: ETag on /assets and /blocks keyed by tip hash; the dashboard polls
   every 3 s and should not re-download unchanged lists.

EXAMPLE
-------
    app = create_app(load_node_config("config/node.toml"))
    # uvicorn traceledger.api.app:create_app --factory --port 8001

PITFALLS
--------
* Do not create the Node at module import: `uvicorn --reload` and pytest will
  open the database twice.
* Do not return dataclasses directly; pydantic models keep the API contract
  stable and generate /docs.
* A 500 in a read endpoint should never take the node down; wrap verification
  in a thread with a timeout.
"""
