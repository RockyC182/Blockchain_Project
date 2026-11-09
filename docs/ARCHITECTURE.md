# TraceLedger — Architecture

Companion to `FRAMEWORK.md`. This file is the engineering view: components, call sequences,
storage layout, error taxonomy and the rules that keep the modules from turning into spaghetti.

---

## 1. Component view

```mermaid
flowchart TB
    subgraph Client
        UI[Web dashboard<br/>vanilla JS]
        CLI[CLI]
        EXT[Auditor / customs<br/>offline verifier]
    end

    subgraph Node["TraceLedger node (one process)"]
        API[REST API<br/>FastAPI]
        WS[WebSocket feed]
        SVC[Services<br/>submit · query · verify]
        MEM[Mempool]
        CONS[Consensus engine<br/>PoA | PoW]
        CHAIN[Chain pipeline<br/>validate → execute → commit]
        EXEC[Rule engine<br/>+ policy DSL]
        STATE[World state<br/>assets · balances · nonces]
        STORE[(SQLite<br/>blocks · txs · events · state)]
        BUS[Event bus]
    end

    subgraph Peers[Peer nodes]
        P1[Node 2]
        P2[Node 3]
        P3[Node 4]
    end

    subgraph Integrations
        IOT[IoT simulator / gateway]
        ERP[ERP CSV import]
        DOCS[(Document store<br/>content-addressed)]
    end

    UI --> API
    CLI --> API
    API --> SVC
    SVC --> MEM
    SVC --> STATE
    SVC --> STORE
    MEM --> CONS
    CONS --> CHAIN
    CHAIN --> EXEC
    EXEC --> STATE
    CHAIN --> STORE
    CHAIN --> BUS
    BUS --> WS
    BUS --> API
    CHAIN <-->|blocks| P1
    CHAIN <-->|blocks| P2
    CHAIN <-->|blocks| P3
    IOT --> API
    ERP --> API
    SVC --> DOCS
    EXT -.->|certificate + Merkle proof| STORE
```

**Deployment reality for the demo:** four processes on one laptop (`--port 8001..8004`), one
SQLite file per node, an in-process HTTP "gossip" client. No libp2p, no Docker swarm. Say this in
the report — it is a scope decision, not an accident.

---

## 2. Layering rules (enforce with an import test)

```
api/  cli.py        ← orchestration only, no business rules
  ↓
services/ (node.py) ← use-cases: submit, produce, query, verify
  ↓
domain/  contracts/ ← supply-chain semantics and rules
  ↓
core/               ← ledger primitives, no knowledge of vaccines
```

Hard rules:

1. `core/` **must not** import `domain/`, `contracts/`, `api/`. It is generic ledger code; keep it
   reusable and testable.
2. `domain/` may import `core/` (types and hashing) but never `api/`.
3. `contracts/` receive a `StateView` interface, not the concrete `State` — that is what makes
   dry-run and replay cheap.
4. Only `services/node.py` may write to the database. Everything else reads through a repository.
5. No module-level mutable global state except the config singleton.

A single test (`tests/test_architecture.py`) can parse imports with `ast` and fail the build on a
violation. Cheap, and it looks professional.

---

## 3. Sequence diagrams

### 3.1 Submit a transaction

```mermaid
sequenceDiagram
    participant U as Client
    participant A as API
    participant N as Node service
    participant V as Validator (stateless)
    participant M as Mempool
    participant S as State view

    U->>A: POST /transactions {body, sig}
    A->>A: auth token → actor DID
    A->>N: submit(tx)
    N->>V: schema, size, chain_id, timestamp
    V-->>N: ok / typed error
    N->>S: nonce(sender)
    S-->>N: expected nonce
    N->>V: verify signature (DID doc at head)
    N->>M: add(tx)
    M-->>N: accepted
    N-->>A: tx_id + status=pending
    A-->>U: 202 {tx_id}
```

### 3.2 Produce, seal and commit a block

```mermaid
sequenceDiagram
    participant P as Proposer
    participant V1 as Validator 2
    participant V2 as Validator 3
    participant C as Chain

    P->>P: select txs (fee, ts, tx_id)
    P->>P: execute on scratch state
    P->>P: merkle_root, state_root, header hash
    P->>V1: PROPOSE {header, txs}
    P->>V2: PROPOSE {header, txs}
    V1->>V1: re-execute, compare roots
    V1-->>P: SEAL sig(hash)
    V2-->>P: SEAL sig(hash)
    P->>P: aggregate seals (quorum 3/4)
    P->>C: commit block
    C->>C: persist atomically, prune mempool, emit event
    P->>V1: SEALED block
    P->>V2: SEALED block
```

**Why re-execute instead of trusting the proposer:** the state root is the proof of correct
execution. A proposer that lies is caught by every other validator before sealing.

### 3.3 Verify an asset (the demo path)

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant A as API
    participant P as Provenance service
    participant S as Store
    participant M as Merkle

    UI->>A: GET /assets/{id}/verify
    A->>P: verify_asset(id)
    P->>S: asset + events ordered by seq
    P->>P: check custody continuity
    P->>P: verify event signatures (DID at height)
    P->>S: document hashes
    P->>M: inclusion proof per event block
    P-->>A: VerificationReport{checks[]}
    A-->>UI: 200 (partial failures included)
```

### 3.4 Oracle ingestion

```mermaid
sequenceDiagram
    participant D1 as Sensor A
    participant D2 as Sensor B
    participant D3 as Sensor C
    participant G as Gateway
    participant N as Node

    D1->>G: reading(seq, temp_mc, sig)
    D2->>G: reading(seq, temp_mc, sig)
    D3->>G: reading(seq, temp_mc, sig)
    G->>G: 2-of-3 agree within 0.5 °C?
    alt agree
        G->>N: TEMPERATURE_REPORT (aggregate + 3 sigs)
        N->>N: replay check (seq > last_seq)
        N-->>G: accepted
    else disagree
        G-->>G: ORACLE_DISAGREEMENT, no tx, alert
    end
```

---

## 4. World state layout

```python
state = {
  "assets": {
    "VAC-PFZ-2026-L04-0091": {
      "gtin": "VAC-PFZ", "lot": "L04", "serial": "0091",
      "owner": "did:sc:coldmove.hk",
      "status": "IN_TRANSIT",
      "flags": ["EXCURSION"],
      "policy_id": "coldchain-pharma-v1",
      "metadata_hash": "sha256:…",
      "doc_hashes": ["sha256:…"],
      "created_height": 1180,
      "updated_height": 1240,
      "event_seq": 41
    }
  },
  "balances": {"did:sc:biogen.hk": 0, "escrow:coldchain-pharma-v1": 1250000},
  "nonces": {"did:sc:biogen.hk": 42},
  "actors": {"did:sc:coldmove.hk": {"roles": ["CARRIER"], "certs": {...}, "revoked_at": null}},
  "contracts": {"coldchain-pharma-v1": {"version": 3, "code_hash": "sha256:…"}},
  "oracle": {"iot:container-42": {"last_seq": 1043, "witnesses": [...]}}
}
```

**State root.** Sort `(path, value)` pairs by path, hash each value, build a Merkle tree, take the
root. Deterministic, simple, and good enough for 10⁵ keys. Document the Patricia-trie alternative
in the report.

**Snapshots.** Every 1 000 blocks, persist a full state snapshot; on boot load the newest snapshot
and replay the tail. Keeps startup under a second and gives you a clean answer to "what if the DB
is corrupted".

---

## 5. Storage schema (SQLite)

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous  = NORMAL;
PRAGMA foreign_keys = ON;

CREATE TABLE blocks (
  height        INTEGER PRIMARY KEY,
  hash          TEXT NOT NULL UNIQUE,
  prev_hash     TEXT NOT NULL,
  merkle_root   TEXT NOT NULL,
  state_root    TEXT NOT NULL,
  proposer      TEXT NOT NULL,
  timestamp_ms  INTEGER NOT NULL,
  header_json   TEXT NOT NULL,
  seals_json    TEXT NOT NULL,
  finalized     INTEGER NOT NULL DEFAULT 0,
  received_at   INTEGER NOT NULL
);

CREATE TABLE txs (
  tx_id         TEXT PRIMARY KEY,
  block_height  INTEGER REFERENCES blocks(height),
  idx           INTEGER NOT NULL,
  sender        TEXT NOT NULL,
  tx_type       TEXT NOT NULL,
  asset_id      TEXT,
  nonce         INTEGER NOT NULL,
  timestamp_ms  INTEGER NOT NULL,
  raw_json      TEXT NOT NULL
);
CREATE INDEX idx_txs_asset  ON txs(asset_id, block_height);
CREATE INDEX idx_txs_sender ON txs(sender, nonce);

CREATE TABLE events (
  seq          INTEGER PRIMARY KEY AUTOINCREMENT,
  asset_id     TEXT NOT NULL,
  tx_id        TEXT NOT NULL REFERENCES txs(tx_id),
  height       INTEGER NOT NULL,
  event_type   TEXT NOT NULL,
  actor        TEXT NOT NULL,
  event_seq    INTEGER NOT NULL,
  payload_json TEXT NOT NULL
);
CREATE INDEX idx_events_asset ON events(asset_id, event_seq);

CREATE TABLE assets (
  asset_id      TEXT PRIMARY KEY,
  owner         TEXT NOT NULL,
  status        TEXT NOT NULL,
  gtin          TEXT NOT NULL,
  lot           TEXT NOT NULL,
  updated_height INTEGER NOT NULL,
  snapshot_json TEXT NOT NULL
);

CREATE TABLE kv (key TEXT PRIMARY KEY, value BLOB NOT NULL);
-- keys: schema_version, genesis_hash, last_finalized_height, state_snapshot:<height>
```

**Atomic commit.** `BEGIN IMMEDIATE` → insert block → insert txs → insert events → upsert assets →
update `kv.last_finalized_height` → `COMMIT`. One transaction, one fsync. If any step raises, the
whole block is rolled back and the node keeps its previous tip.

---

## 6. Error taxonomy

Every error is a code + message + details. The UI maps codes to human sentences; the tests assert
codes, never message strings.

| Code | HTTP | When |
|---|---|---|
| `SCHEMA_INVALID` | 400 | missing/extra field, wrong type |
| `PAYLOAD_TOO_LARGE` | 413 | tx > 8 KiB or block > 2 MB |
| `CHAIN_ID_MISMATCH` | 400 | tx from another network |
| `TIMESTAMP_SKEW` | 400 | outside ±5 min |
| `SIGNATURE_INVALID` | 401 | bad Ed25519 signature |
| `KEY_REVOKED` | 403 | sender key rotated out |
| `PERMISSION_DENIED` | 403 | role/type not allowed |
| `NONCE_TOO_LOW` / `NONCE_GAP` | 409 | ordering violation |
| `UNKNOWN_TX_TYPE` | 400 | not in the catalog |
| `ASSET_NOT_FOUND` | 404 | unknown asset |
| `ILLEGAL_TRANSITION` | 409 | state machine violation |
| `CERT_EXPIRED` / `CERT_MISSING` | 403 | certification gate |
| `ESCROW_ALREADY_RELEASED` | 409 | replay of release |
| `ORACLE_REPLAY` / `ORACLE_DISAGREEMENT` | 409 | bad sensor input |
| `OUT_OF_GAS` | 400 | rule budget exceeded |
| `MERKLE_ROOT_MISMATCH` | 422 | block body altered |
| `STATE_ROOT_MISMATCH` | 422 | execution diverged |
| `NO_QUORUM` | 503 | not enough validators online |
| `INTERNAL` | 500 | bug — always logged with `trace_id` |

Response envelope:

```json
{"error": {"code": "CERT_EXPIRED", "message": "Carrier certification GDP_COLD expired on 2026-10-31",
           "details": {"actor": "did:sc:coldmove.hk", "cert": "GDP_COLD"},
           "trace_id": "01J9Z8…"}}
```

---

## 7. Concurrency model

- **One writer.** Uvicorn with a single worker; a `threading.Lock` (or an `asyncio` queue) serialises
  block commits. Multiple writers to SQLite plus consensus is how you get corrupted state roots.
- **Reads are concurrent** thanks to WAL.
- **Block timer** runs in a background task; API requests never block on consensus.
- **Long verification** runs in a thread pool with a timeout (`asyncio.to_thread`), so the API stays
  responsive during a full-chain check.
- Backpressure: when the mempool is full, return `503` with `Retry-After` rather than growing memory.

---

## 8. Network layer (kept deliberately simple)

- Peer list in config; HTTP POST `/internal/blocks` and `/internal/seals` between nodes.
- A block is broadcast optimistically and validated on receipt; invalid blocks increment a peer
  reputation counter and are dropped.
- Sync on startup: ask each peer for its tip, fetch missing blocks in batches of 100, validate,
  commit.
- No encryption between nodes in the demo (localhost). State clearly in the report that production
  would use mTLS and that this is a known limitation.

---

## 9. Configuration

```toml
# config/node.toml
[node]
did = "did:sc:biogen.hk"
port = 8001
data_dir = "data/node1"
peers = ["http://127.0.0.1:8002", "http://127.0.0.1:8003", "http://127.0.0.1:8004"]

[chain]
chain_id = "traceledger-vacci-1"
genesis = "config/genesis.json"
block_time_ms = 3000
max_block_txs = 500
max_tx_bytes = 8192

[consensus]
engine = "poa"          # poa | pow
finality_threshold = 0.667
round_timeout_ms = 6000

[api]
host = "127.0.0.1"
rate_limit_per_min = 600

[logging]
level = "INFO"
json = false
```

---

## 10. What "production" would add (report material)

mTLS between nodes · libp2p gossip · BFT consensus with view changes (Tendermint-style) ·
Patricia-trie state · real IPFS · hardware security modules for validator keys · Kubernetes
deployment · observability (OpenTelemetry) · fuzzing of the tx parser · formal verification of the
state machine. Listing these shows you know where the prototype stops — and why stopping there was
the right call for a 4-week project.
