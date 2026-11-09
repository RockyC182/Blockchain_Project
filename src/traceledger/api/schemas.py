"""
traceledger.api.schemas
=======================
Element: L6.1 - pydantic request/response models

WHY EXPLICIT SCHEMAS
--------------------
They are the API contract, they generate /docs (which markers open), and they
stop a typo in a JSON field from reaching consensus code.

KEY MODELS
----------
    TxSubmitRequest     envelope fields, no tx_id (server computes it)
    TxSubmitResponse    tx_id, status, mempool_position, estimated_block
    AssetResponse       passport: asset + quality + journey
    JourneyEventModel   seq, type, height, tx_id, actor, ts, location
    VerifyResponse      ok, confidence, checks[], first_failure
    BlockResponse       header, hash, txs (ids by default, full with ?full=1)
    ProofResponse       tx_id, block_height, index, siblings[]
    ActorResponse       public fields only (did, roles, certs expiry)
    ContractSimulate    tx_type, asset_id, payload -> matched_rules, effects
    ErrorEnvelope       {error: {code, message, details, trace_id}}
    MetricsResponse     tps, block_time_ms, mempool_size, finalized_height

IMPLEMENTATION STEPS
--------------------
1. Use pydantic v2: model_config = ConfigDict(extra="forbid") on every request
   model - this is how you get SCHEMA_INVALID for unknown fields.
2. Field constraints: nonce >= 0, fee_cents >= 0, asset_id pattern
   ^[A-Z0-9-]{6,40}$, payload max 8 KiB.
3. Money and measurements are ints; document the units in the field description
   (they show up in /docs).
4. Response models set from_attributes=True so dataclasses map directly.
5. One ErrorEnvelope used by every handler.
6. Provide .example() dicts so /docs shows a realistic request.

EXAMPLE
-------
    class TxSubmitRequest(BaseModel):
        model_config = ConfigDict(extra="forbid")
        chain_id: str
        type: Literal["ASSET_CREATE", "CUSTODY_TRANSFER", ...]
        asset_id: str | None = Field(None, pattern=r"^[A-Z0-9-]{6,40}$")
        sender: str
        recipient: str | None = None
        payload: dict = Field(default_factory=dict)
        nonce: int = Field(ge=0)
        timestamp_ms: int
        fee_cents: int = Field(0, ge=0)
        signer_key_id: str
        sig: str

PITFALLS
--------
* extra="forbid" on requests, but NOT on responses (forward compatibility).
* Datetime fields: use int millis in the API, format in the UI. Mixing ISO
  strings and millis is a classic source of off-by-timezone bugs.
* Do not expose internal fields (raw state, keys, peer URLs) in ActorResponse.
"""
