"""
traceledger.api.routes_assets
=============================
Element: L6.1 / L6.2 - asset passport endpoints (the UI's main data source)

ENDPOINTS
---------
    GET /api/v1/assets?owner=&status=&gtin=&limit=&cursor=
    GET /api/v1/assets/{asset_id}
    GET /api/v1/assets/{asset_id}/journey
    GET /api/v1/assets/{asset_id}/quality
    GET /api/v1/assets/{asset_id}/documents
    GET /api/v1/assets/{asset_id}/trace/forward
    GET /api/v1/assets/{asset_id}/trace/backward

RESPONSE SHAPE (passport)
-------------------------
    {"asset_id": "...", "gtin": "...", "lot": "...", "serial": "...",
     "name": "...", "quantity": 1200, "unit": "dose",
     "expiry_date": "2027-03-31", "owner": "did:sc:hkchub.hk",
     "owner_label": "HK Cold Hub", "status": "QUARANTINED",
     "flags": ["EXCURSION"],
     "quality": {"temp_max_mc": 9400, "excursion_minutes": 42,
                 "verdict": "QUARANTINED"},
     "journey": [...],
     "documents": [{"name": "COA_L04.pdf", "sha256": "...", "verified": true}]}

IMPLEMENTATION STEPS
--------------------
1. Join the asset row with its events, ordered by event_seq; batch-fetch block
   metadata for the heights involved (one query, not N).
2. Resolve DID -> display label from the registry; never expose private fields.
3. Compute the quality summary on read if missing (lazy backfill), but always
   serve the stored one if present so the UI and verification agree.
4. `?include=journey,documents,quality` to keep the list endpoint cheap.
5. Cache the passport for 3 s keyed by (asset_id, tip_hash).

EXAMPLE
-------
    GET /api/v1/assets/VAC-PFZ-2026-L04-0091?include=journey,quality
    -> passport with 5 journey events, verdict QUARANTINED

PITFALLS
--------
* N+1 queries: 1 200 assets x 5 events will time out the dashboard.
* Do not hide quarantined assets from the list; the red row is the story.
* "owner_label" must come from the registry, not from the DID string split -
  otherwise the UI shows "coldmove.hk" for a revoked actor with no warning.
"""
