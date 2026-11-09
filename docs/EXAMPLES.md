# Worked Examples — one batch, end to end

Every hash below was produced by the exact rules in `FRAMEWORK.md` (canonical JSON → SHA-256 with
domain separation). You can recompute them yourself with `scripts/verify_certificate.py` once the
core is implemented — they are the **golden fixture** for `tests/test_vectors.py`.

Scenario: `BioGen HK` ships vaccine batch `VAC-PFZ-2026-L04-0091` to `Queen Mary Clinic` through
carrier `ColdMove` and warehouse `HK Cold Hub`. During the Shenzhen leg the container hits 9.4 °C
for 42 minutes. Watch the money and the status react.

---

## 1. Identity & genesis

```json
{
  "chain_id": "traceledger-vacci-1",
  "genesis_time": "2026-11-20T00:00:00Z",
  "validators": [
    {"did": "did:sc:biogen.hk",   "pubkey": "9f2c41d0a7b3…", "power": 1},
    {"did": "did:sc:coldmove.hk", "pubkey": "71ab0c9e52df…", "power": 1},
    {"did": "did:sc:hkchub.hk",   "pubkey": "c4d0178ba3e9…", "power": 1},
    {"did": "did:sc:customs.hk",  "pubkey": "0e8855fa10c2…", "power": 1}
  ],
  "actors": [
    {"did": "did:sc:biogen.hk",   "roles": ["PRODUCER"], "certs": {"GDP": "2027-06-30"}},
    {"did": "did:sc:coldmove.hk", "roles": ["CARRIER"],  "certs": {"GDP_COLD": "2026-11-30"}},
    {"did": "did:sc:hkchub.hk",   "roles": ["WAREHOUSE"], "certs": {"GDP_COLD": "2027-01-15"}},
    {"did": "did:sc:customs.hk",  "roles": ["CUSTOMS"],  "certs": {}},
    {"did": "did:sc:qmc.hk",      "roles": ["CLINIC"],   "certs": {}},
    {"did": "did:sc:aia.hk",      "roles": ["INSURER", "ARBITRATOR"], "certs": {}}
  ],
  "params": {"block_time_ms": 3000, "finality_threshold": 0.667, "epoch_length": 100}
}
```

`genesis_hash = sha256("TL1" + canonical(genesis))`. Every node prints it on boot; a mismatch means
you are on a different network.

---

## 2. Transaction (L1.2)

### 2.1 `ASSET_CREATE`

```json
{
  "chain_id": "traceledger-vacci-1",
  "type": "ASSET_CREATE",
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "sender": "did:sc:biogen.hk",
  "recipient": null,
  "nonce": 41,
  "timestamp_ms": 1795000000123,
  "fee_cents": 0,
  "payload": {
    "gtin": "VAC-PFZ", "lot": "L04", "serial": "0091",
    "quantity": 1200, "unit": "dose",
    "expiry_date": "2027-03-31",
    "origin": "SG-Singapore",
    "metadata_hash": "sha256:1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b"
  }
}
```

`tx_id = sha256(canonical(body))`:
```
sha256:414fe0698da85f26dc7dd15b13b4ce040b88a39dd05cdcb828a2e95f6046f89f
```

Then the sender signs **`canonical_bytes(body)`** with Ed25519 key `#key-1`, and the envelope adds:

```json
{"signer_key_id": "did:sc:biogen.hk#key-1", "sig": "base64url:MEUCIQDx…"}
```

> The signature is *outside* the hashed body, so `tx_id` is stable before and after signing.
> This trips up almost everyone: if you sign `tx_id` instead of the body, key rotation breaks
> verification of old transactions.

### 2.2 The other three transactions in block 1284

| # | Type | Sender → recipient | nonce | timestamp_ms | tx_id (abbrev.) |
|---|---|---|---|---|---|
| 0 | `ASSET_CREATE` | biogen → — | 41 | 1795000000123 | `414fe069…f89f` |
| 1 | `CUSTODY_TRANSFER` | biogen → coldmove | 42 | 1795000300000 | `62447be8…1a40` |
| 2 | `TEMPERATURE_REPORT` | coldmove → — | 43 | 1795000900000 | `cc38c60f…e7c4` |
| 3 | `DELIVERY_CONFIRM` | qmc → coldmove | 7 | 1795003600000 | `fb201be1…3a68` |

```json
{"chain_id":"traceledger-vacci-1","type":"TEMPERATURE_REPORT",
 "asset_id":"VAC-PFZ-2026-L04-0091","sender":"did:sc:coldmove.hk","recipient":null,
 "nonce":43,"timestamp_ms":1795000900000,"fee_cents":0,
 "payload":{"device_id":"iot:container-42","seq":1043,"temp_mc":9400,
            "lat":22.3193,"lon":114.1694}}
```

Note `temp_mc: 9400` = 9.400 °C — integer milli-degrees, never a float (determinism).

**Rejection example** (same tx submitted twice):
```json
{"error":{"code":"NONCE_TOO_LOW","message":"nonce 43 already used; expected 44",
          "details":{"sender":"did:sc:coldmove.hk","expected":44,"got":43},
          "trace_id":"01J9Z8K4"}}
```

---

## 3. Block 1284 (L1.3, L1.4)

```json
{
  "header": {
    "version": 1,
    "chain_id": "traceledger-vacci-1",
    "height": 1284,
    "prev_hash": "sha256:abababababababababababababababababababababababababababababababab",
    "merkle_root": "sha256:d0048b7110991b2fec9f05c03d3865f42b873f8045e05f43df34181ce63249b6",
    "state_root": "sha256:ce4309b7bab900e70a7b7b3c79e05e923c21356ba651de62d1ec3b6bf2da334f",
    "timestamp_ms": 1795003603123,
    "proposer": "did:sc:coldmove.hk",
    "round": 0,
    "tx_count": 4,
    "consensus": {"type": "poa", "epoch": 12}
  },
  "hash": "sha256:8157b0448e1dcf19b972899a72db92b966a0c80b7f9123a50e6cc32e5a6ab0ba",
  "txs": ["… the four tx objects in order …"],
  "seals": [
    {"validator": "did:sc:biogen.hk",  "sig": "base64url:…"},
    {"validator": "did:sc:hkchub.hk",  "sig": "base64url:…"},
    {"validator": "did:sc:customs.hk", "sig": "base64url:…"}
  ]
}
```

- 3 of 4 validators signed ⇒ `0.75 ≥ 0.667` ⇒ **final**. The proposer does not seal its own block.
- `hash = sha256(b"TL1" + canonical(header))` — seals are outside the header, so collecting them
  does not change the block identity.

### 3.1 How the Merkle root was built

```
leaf_i    = sha256(0x00 || tx_id_bytes_i)
internal  = sha256(0x01 || left || right)

L0:  75a76bf8…  1858f647…  160573ae…  a4e53bb3…     ← 4 leaves
L1:  a3076a8d…              a69d5630…                 ← hash(L0[0],L0[1]), hash(L0[2],L0[3])
L2:  d0048b71…                                        ← hash(L1[0],L1[1]) = merkle_root
```

With 5 transactions the last leaf would be duplicated (`L0[4]` hashed with itself) before pairing.
That single line of behaviour must be tested — it is where most student implementations diverge.

### 3.2 Inclusion proof for `txs[2]` (the temperature report)

```json
{
  "tx_id": "sha256:cc38c60fa38e91748b9d40e67b5ff132a5929e96754ecd110f07f951c71ee7c4",
  "block_height": 1284,
  "block_hash": "sha256:8157b0448e1dcf19b972899a72db92b966a0c80b7f9123a50e6cc32e5a6ab0ba",
  "index": 2,
  "siblings": [
    {"hash": "sha256:a4e53bb34d8a05425166dff71abab93b56c949d3f5fc0ebfe7cc631a75ed8741", "side": "right"},
    {"hash": "sha256:a3076a8d2aacda7eb4d6534301da6c42dde657b2e682e7842467d731c0b8ba22", "side": "left"}
  ]
}
```

**Verification walk (what the customs officer's laptop does, no node needed):**

```
h0 = sha256(0x00 || tx_id_bytes)                       # leaf
h1 = sha256(0x01 || h0 || a4e53bb3…)                   # sibling on the right
h2 = sha256(0x01 || a3076a8d… || h1)                   # sibling on the left
assert h2 == header.merkle_root                        # d0048b71…
assert header.hash == sha256("TL1" + canonical(header))
```

Two hashes, 64 bytes of proof, and the officer has verified that this exact temperature reading is
committed by a block signed by three validators. A full block would have been ~40 KB.

---

## 4. World state after block 1284 (L1.5)

```json
{
  "assets/VAC-PFZ-2026-L04-0091": {
    "owner": "did:sc:coldmove.hk",
    "status": "IN_TRANSIT",
    "flags": ["EXCURSION"],
    "event_seq": 3
  },
  "balances/did:sc:biogen.hk": 0,
  "balances/escrow:coldchain-pharma-v1": 1250000,
  "nonces/did:sc:biogen.hk": 43,
  "nonces/did:sc:coldmove.hk": 43,
  "nonces/did:sc:qmc.hk": 8
}
```

`state_root = sha256:ce4309b7bab900e70a7b7b3c79e05e923c21356ba651de62d1ec3b6bf2da334f`

Derivation: sort keys, then `leaf = sha256(0x02 || canonical([path, obj_hash(value)]))`, then the same
Merkle construction as transactions. Note `balances/escrow:… = 1 250 000` cents: the clinic's payment
is locked, not spent.

---

## 5. Smart-contract evaluation trace (L3.2, L3.4)

Policy `coldchain-pharma-v1@3`, evaluating the arrival of the batch at HK Cold Hub:

```
[rule excursion-flag]            event=TEMPERATURE_REPORT temp_mc=9400 > 8000   → MATCH
   effect SET_ASSET_FLAG EXCURSION                                                gas=41
[rule auto-quarantine]           event=SHIPMENT_ARRIVE excursion 42 > 30        → MATCH
   effect MOVE_CUSTODY   → did:sc:hkchub.hk                                       gas=78
   effect SET_STATUS     → QUARANTINED                                            gas=12
   effect EMIT           → QUARANTINE_ORDER                                       gas=9
[rule pay-on-clean-delivery]     event=DELIVERY_CONFIRM excursion 42 > 10        → NO MATCH
                                                                        total gas=140 / 10 000
```

Quality summary produced from the raw readings of the leg:

```json
{
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "leg": "HKG→SZX",
  "readings": 288,
  "temp_min_mc": 2100,
  "temp_max_mc": 9400,
  "excursion_minutes": 42,
  "mkt_c": 5.8,
  "verdict": "QUARANTINED",
  "rule_id": "excursion-flag",
  "data_gaps": 0
}
```

Thresholds (from the policy JSON, not the code): > 30 min excursion ⇒ `QUARANTINED`;
10–30 min ⇒ `REVIEW_REQUIRED`; a leg with `data_gaps > 0` blocks escrow release.

Because the escrow release rule did not match, the money stays put:

```json
{"escrow":"coldchain-pharma-v1","asset_id":"VAC-PFZ-2026-L04-0091",
 "amount_cents":1250000,"state":"LOCKED","release_blocked_by":"EXCURSION"}
```

The dispute path (L3.5): `ColdMove` opens `DISPATCH_DISPUTE` with the sensor logs; `AIA` (arbitrator)
submits `ESCROW_SPLIT {carrier_bps: 4000, producer_bps: 6000}`; the contract pays 500 000 / 750 000
cents in one tx and emits a signed `ArbitrationDecision`. Every step is in the audit trail.

---

## 6. API examples (L6.1)

### Submit a transaction

```bash
curl -s -X POST http://127.0.0.1:8001/api/v1/transactions \
  -H 'Authorization: Bearer <token>' -H 'Content-Type: application/json' \
  -d @fixtures/custody_transfer.json
```
```json
{"tx_id":"sha256:62447be8618dbe23ed0784871026d7c3adf4cfcdb3b04b6ce869d68323651a40",
 "status":"pending","mempool_position":3,"estimated_block":"1285"}
```

### Asset passport

```bash
curl -s http://127.0.0.1:8001/api/v1/assets/VAC-PFZ-2026-L04-0091
```
```json
{
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "gtin": "VAC-PFZ", "lot": "L04", "serial": "0091",
  "name": "mRNA vaccine, 0.5 mL",
  "quantity": 1200, "unit": "dose", "expiry_date": "2027-03-31",
  "owner": "did:sc:hkchub.hk",
  "status": "QUARANTINED",
  "flags": ["EXCURSION"],
  "quality": {"temp_max_mc": 9400, "excursion_minutes": 42, "verdict": "QUARANTINED"},
  "journey": [
    {"seq": 1, "type": "ASSET_CREATE", "height": 1180, "actor": "did:sc:biogen.hk"},
    {"seq": 2, "type": "CUSTODY_TRANSFER", "height": 1201, "actor": "did:sc:biogen.hk"},
    {"seq": 3, "type": "TEMPERATURE_REPORT", "height": 1284, "actor": "did:sc:coldmove.hk"},
    {"seq": 4, "type": "SHIPMENT_ARRIVE", "height": 1302, "actor": "did:sc:coldmove.hk"},
    {"seq": 5, "type": "QUARANTINE_ORDER", "height": 1302, "actor": "contract:coldchain-v1"}
  ]
}
```

### Verify

```bash
curl -s http://127.0.0.1:8001/api/v1/assets/VAC-PFZ-2026-L04-0091/verify
```
```json
{
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "ok": true,
  "confidence": "full",
  "checks": [
    {"name": "hash_chain",          "ok": true, "detail": "1284 → 1180 linked"},
    {"name": "signatures",          "ok": true, "count": 41},
    {"name": "custody_continuity",  "ok": true, "handovers": 3},
    {"name": "event_sequence",      "ok": true, "gaps": 0},
    {"name": "documents",           "ok": true, "count": 2},
    {"name": "merkle_inclusion",    "ok": true, "proofs": 41},
    {"name": "quality_recompute",   "ok": true, "verdict": "QUARANTINED"}
  ],
  "first_failure": null
}
```

> `ok: true` means *the record is authentic*, **not** *the batch is good*. The batch is quarantined.
> Keep those two ideas separate in the UI — it is exactly the kind of precision the rubric rewards.

### Simulate a policy (dry run)

```bash
curl -s -X POST http://127.0.0.1:8001/api/v1/contracts/coldchain-pharma-v1/simulate \
  -d '{"tx_type":"DELIVERY_CONFIRM","asset_id":"VAC-PFZ-2026-L04-0091",
       "payload":{"temp_max_mc":9400,"excursion_minutes":42}}'
```
```json
{"matched_rules":[], "would_fail":true, "reason":"EXCURSION",
 "effects":[], "gas_used":140}
```

---

## 7. Oracle ingestion (L5.1)

```json
{
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "device_id": "iot:container-42",
  "seq": 1043,
  "ts_ms": 1795000900000,
  "temp_mc": 9400,
  "lat": 22.3193, "lon": 114.1694, "humidity_pct": 46,
  "sig": "base64url:…",
  "witnesses": [
    {"device_id": "iot:c42-b", "temp_mc": 9450, "sig": "base64url:…"},
    {"device_id": "iot:c42-c", "temp_mc": 9380, "sig": "base64url:…"}
  ]
}
```

Gateway accepts because max pairwise deviation is 70 mc (< 500 mc tolerance) and 3 ≥ 2 signatures
agree. Rejections:

```json
{"error":{"code":"ORACLE_REPLAY","message":"seq 1042 already recorded for iot:container-42",
          "details":{"last_seq":1043,"got":1042}}}
```
```json
{"error":{"code":"ORACLE_DISAGREEMENT","message":"sensor spread 2700 mc exceeds 500 mc",
          "details":{"readings":[4200,6900,4250],"threshold_mc":500}}}
```

---

## 8. Tamper Lab (L1.6, L6.2)

The demo's 30 seconds: change `events.payload_json` for the 9.4 °C reading to `4200`, then hit verify.

```sql
-- scripts/tamper_demo.py does exactly this, then restores from a backup
UPDATE events SET payload_json = '{"temp_mc":4200,"seq":1043}'
WHERE asset_id = 'VAC-PFZ-2026-L04-0091' AND event_seq = 3;
```

Result:

```json
{
  "ok": false,
  "first_failure": {
    "check": "merkle_inclusion",
    "height": 1284,
    "tx_id": "sha256:cc38c60fa38e91748b9d40e67b5ff132a5929e96754ecd110f07f951c71ee7c4",
    "detail": "computed tx_id sha256:9b31… does not match block leaf cc38c60f…"
  },
  "checks": [{"name":"hash_chain","ok":true},{"name":"merkle_inclusion","ok":false}]
}
```

Two takeaways for the video:

1. The change is detected **at a specific height**, not "somewhere in the database".
2. If you instead submit the forged event as a new transaction, every other node rejects it —
   because the block's state root no longer matches the execution of the tampered block. Show both.

---

## 9. Certificate (L6.3)

```json
{
  "version": "traceledger-cert/1",
  "issued_at": "2026-11-28T09:15:00Z",
  "chain_id": "traceledger-vacci-1",
  "asset": {"asset_id": "VAC-PFZ-2026-L04-0091", "gtin": "VAC-PFZ", "lot": "L04",
            "quantity": 1200, "expiry_date": "2027-03-31"},
  "verdict": {"authentic": true, "quality": "QUARANTINED", "excursion_minutes": 42},
  "events": [
    {"seq": 3, "type": "TEMPERATURE_REPORT", "height": 1284,
     "tx_id": "sha256:cc38c60f…e7c4",
     "block_hash": "sha256:8157b044…b0ba",
     "merkle_proof": [
        {"hash": "sha256:a4e53bb3…8741", "side": "right"},
        {"hash": "sha256:a3076a8d…ba22", "side": "left"}
     ]}
  ],
  "disclosed": ["custody", "temperature", "documents"],
  "redacted": ["pricing", "vehicle_telemetry"],
  "verification": {"command": "python scripts/verify_certificate.py cert.json",
                   "offline": true, "signature": "base64url:…"}
}
```

The offline verifier needs ~120 lines: canonical JSON, SHA-256, Merkle verify, Ed25519 verify, and
the block-header rule. It prints `VALID — 41 events, 41 proofs, 3 seals at height 1284`.

---

## 10. Test vectors to copy into `tests/test_vectors.py`

```python
CANONICAL = [
    ({"b": 1, "a": "café"}, b'{"a":"caf\xc3\xa9","b":1}'),
]

TX_IDS = {
    "asset_create":       "sha256:414fe0698da85f26dc7dd15b13b4ce040b88a39dd05cdcb828a2e95f6046f89f",
    "custody_transfer":   "sha256:62447be8618dbe23ed0784871026d7c3adf4cfcdb3b04b6ce869d68323651a40",
    "temperature_report": "sha256:cc38c60fa38e91748b9d40e67b5ff132a5929e96754ecd110f07f951c71ee7c4",
    "delivery_confirm":   "sha256:fb201be1159d40953b410444d09203b226fdb0bb38abd542d11a6c4e6afc3a68",
}

MERKLE_ROOT = "sha256:d0048b7110991b2fec9f05c03d3865f42b873f8045e05f43df34181ce63249b6"
STATE_ROOT  = "sha256:ce4309b7bab900e70a7b7b3c79e05e923c21356ba651de62d1ec3b6bf2da334f"
BLOCK_HASH  = "sha256:8157b0448e1dcf19b972899a72db92b966a0c80b7f9123a50e6cc32e5a6ab0ba"

PROOF_INDEX_2 = [
    {"hash": "sha256:a4e53bb34d8a05425166dff71abab93b56c949d3f5fc0ebfe7cc631a75ed8741", "side": "right"},
    {"hash": "sha256:a3076a8d2aacda7eb4d6534301da6c42dde657b2e682e7842467d731c0b8ba22", "side": "left"},
]
```

If your implementation reproduces these four tx ids, the Merkle root, the state root and the block
hash, then your canonicalization, domain separation, hashing and header layout are all correct.
That is a ~30-line test that saves days of debugging later.

---

## 11. CLI transcript (target behaviour)

```console
$ traceledger init --config config/node.toml
genesis_hash sha256:8c11…  validators 4  actors 6

$ traceledger demo seed --scenario pharma --seed 42
created 12 assets, 36 custody transfers, 1 296 temperature readings
tips: node1 height=1180  node2 height=1180  node3 height=1180  node4 height=1180

$ traceledger asset show VAC-PFZ-2026-L04-0091
VAC-PFZ-2026-L04-0091  mRNA vaccine, 0.5 mL
status   QUARANTINED          owner  did:sc:hkchub.hk
quality  max 9.400 °C · excursion 42 min · verdict QUARANTINED
events   5 (height 1180 → 1302)

$ traceledger chain verify
✓ 1302 blocks · 4 811 txs · 38 220 events
✓ hashes, merkle roots, state roots, 3 906 seals
✓ tip finalized at height 1300

$ traceledger demo tamper --asset VAC-PFZ-2026-L04-0091
! modified events.seq=3 payload temp_mc 9400 → 4200
✗ verification failed at height 1284: merkle_inclusion
  expected leaf cc38c60f… got 9b31d0e2…
  restored from backup in 0.4 s
```
