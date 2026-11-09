"""
traceledger.api.routes_contracts
================================
Element: L6.1 - policy inspection and dry-run

ENDPOINTS
---------
    GET  /api/v1/contracts
    GET  /api/v1/contracts/{policy_id}
    POST /api/v1/contracts/{policy_id}/simulate
    POST /api/v1/contracts/validate          # author-time DSL validation

REQUEST (simulate)
------------------
    {"tx_type": "DELIVERY_CONFIRM", "asset_id": "...", "payload": {...}}

RESPONSE
--------
    {"matched_rules": [{"id": "excursion-flag", "gas": 41}],
     "effects": [{"action": "SET_ASSET_FLAG", "flag": "EXCURSION"}],
     "would_succeed": true, "gas_used": 140, "trace": [...]}

IMPLEMENTATION STEPS
--------------------
1. Simulate against a COPY of state at the current tip; never commit.
2. Return the full trace so the UI can show "why" - this is the panel that makes
   the DSL understandable in the video.
3. /contracts/validate is for authors: parse + compile the posted policy and
   return field-level errors without touching state.
4. Gate simulation behind auth (it can be expensive) but allow read-only
   listings without.

EXAMPLE
-------
    POST /api/v1/contracts/coldchain-pharma-v1/simulate
    {"tx_type":"DELIVERY_CONFIRM","asset_id":"VAC-PFZ-2026-L04-0091",
     "payload":{"temp_max_mc":9400,"excursion_minutes":42}}
    -> {"matched_rules": [], "would_succeed": true, "reason": "EXCURSION"}

PITFALLS
--------
* Dry-run must not emit events or touch nonces; copy the state, discard.
* A simulation that times out should return 503, not hang the worker.
* Do not allow arbitrary Python expressions in the simulate payload.
"""
