# TraceLedger — A 7-Layer Framework for Blockchain Supply Chain

> CSCI2730 Blockchain Project · Development-coding stream · Due 5 Dec 2026
> Scenario: **VacciTrace** — a permissioned consortium chain for cold-chain vaccine distribution
> (manufacturer → carrier → warehouse → customs → clinic), with payments, recalls and audit.

This document is the **specification**. Every element below has an ID, a purpose, the exact
thing to build, the file that owns it, a worked example, and a "done when" test. The code files
in `src/` are currently **comments-only scaffolds** — each one repeats its element ID so you can
work layer by layer without losing the thread.

---

## 1. What you are building (and what you are not)

**One sentence.** A runnable, multi-node blockchain prototype in which pharmaceutical custody
events are signed by the parties that cause them, ordered by a Proof-of-Authority consensus,
checked by deterministic on-chain business rules, and auditable by any third party through
Merkle inclusion proofs — with a web dashboard that makes the whole thing visible.

**In scope**

| Area | Decision |
|---|---|
| Network | Permissioned consortium, 4–7 validator nodes, known identities |
| Consensus | Proof of Authority (primary) + Proof of Work (baseline for a measured comparison) |
| Execution | Deterministic rule engine + JSON policy DSL (not a full EVM) |
| Data | Append-only block log + account-style world state, SQLite persistence |
| Domain | Cold-chain pharma: batch, custody, temperature, customs, escrow, recall |
| Interface | REST API, live dashboard, CLI, exported proof certificates |

**Out of scope (say so explicitly in the report — it shows judgement)**
Full EVM/Solidity compatibility, real token economics, production-grade P2P gossip,
zero-knowledge proofs, mobile apps, real IPFS nodes.

---

## 2. Why a blockchain here — the honest argument

A supply chain already has databases. The reason to add a chain is **not** "immutability" as a
slogan; it is that **no single party should be able to rewrite the shared record unilaterally,
and every claim should be attributable to a signer.**

| Problem | Central database | This design |
|---|---|---|
| Carrier disputes that a temperature excursion happened | Carrier owns/edits the record | Sensor readings signed by device keys, 2-of-3 oracle quorum, Merkle-anchored |
| Manufacturer claims batch was never recalled | Admin can delete the row | Append-only log; recall event is itself a signed transaction |
| Clinic cannot verify provenance before accepting | Must trust a PDF | Recomputes custody chain and signatures independently |
| Auditor needs evidence for one shipment only | Gets a full DB dump | Gets a Merkle inclusion proof + signed event subset |
| Insurer and regulator need the same truth | Reconciliation meetings | Shared ledger, deterministic replay |

**Where a blockchain is genuinely weak — discuss these in the report:**

1. **Garbage-in.** A signature proves *who* said it, not that it is *true*. The oracle problem is
   the real bottleneck; a corrupted sensor with a valid key still lies. Hence 2-of-3 quorum,
   device attestation, and off-chain audits.
2. **Privacy.** Personal data (patient, driver) must never touch the chain. Only hashes and DIDs.
3. **Throughput/latency.** PoA gets you ~10²–10³ tx/s, not Visa scale. Fine for a consortium of
   20 partners; say why.
4. **Governance is human.** Who admits a validator, who revokes a key, who arbitrates a dispute?
   The chain only makes those decisions *visible and costly to reverse*.

> **Report tip:** one paragraph of honest limitations scores better than ten paragraphs of hype.
> The rubric explicitly rewards "critical evaluation" and "insightful integration".

---

## 3. The framework at a glance

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  L6  APPLICATION & UX        dashboard · REST API · proof certificates · CLI │
├──────────────────────────────────────────────────────────────────────────────┤
│  L5  INTEGRATION             IoT oracle (2-of-3) · ERP/CSV · document store  │
├──────────────────────────────────────────────────────────────────────────────┤
│  L4  DOMAIN & PROVENANCE     asset lifecycle · event catalog · recall · docs │
├──────────────────────────────────────────────────────────────────────────────┤
│  L3  CONTRACTS & RULES       rule engine · policy DSL · escrow · quality gate│
├──────────────────────────────────────────────────────────────────────────────┤
│  L2  CONSENSUS & NETWORK     mempool · PoA · finality · PoW baseline         │
├──────────────────────────────────────────────────────────────────────────────┤
│  L1  LEDGER & DATA           tx · block · Merkle · state · storage           │
├──────────────────────────────────────────────────────────────────────────────┤
│  L0  TRUST & IDENTITY        consortium · DID/keys · roles & certifications  │
└──────────────────────────────────────────────────────────────────────────────┘
   Cross-cutting: security · privacy · performance · testing & docs
```

**Build order is bottom-up, but demo order is top-down.** You implement L0→L1→L2→L3→L4→L5→L6;
the marker sees L6 first, so the last week must be spent on the dashboard and the demo, not on
refactoring the Merkle tree.

### Element index

| ID | Element | File | Weight in the demo |
|---|---|---|---|
| L0.1 | Consortium, genesis & governance | `identity/registry.py`, `core/config.py` | medium |
| L0.2 | DID + Ed25519 key management | `identity/did.py`, `core/crypto.py` | high |
| L0.3 | Roles, permissions, certifications | `identity/registry.py` | high |
| L1.1 | Canonical serialization & hashing | `core/canonical.py` | critical |
| L1.2 | Transaction model & validation | `core/transaction.py` | critical |
| L1.3 | Block structure & header hashing | `core/block.py` | critical |
| L1.4 | Merkle tree & inclusion proofs | `core/merkle.py` | high (demo moment) |
| L1.5 | World state & state root | `core/state.py` | high |
| L1.6 | Persistence & indexing | `core/storage.py` | medium |
| L2.1 | Validator set & PoA engine | `core/consensus.py` | high |
| L2.2 | Block pipeline (validate → execute → commit) | `core/chain.py` | critical |
| L2.3 | Fork choice, finality, reorg | `core/chain.py` | medium |
| L2.4 | PoW baseline for benchmarking | `core/consensus.py` | medium |
| L2.5 | Mempool, nonce & fee ordering | `core/mempool.py` | medium |
| L3.1 | Deterministic rule engine (sandbox) | `contracts/engine.py` | high |
| L3.2 | Policy DSL | `contracts/policies.py` | high (novelty) |
| L3.3 | Custody & access-control contract | `contracts/access_control.py` | high |
| L3.4 | Cold-chain quality gate | `contracts/quality_gate.py` | high |
| L3.5 | Payment escrow & dispute | `contracts/escrow.py` | medium |
| L4.1 | Asset/batch model & state machine | `domain/asset.py` | critical |
| L4.2 | Event catalog & schemas | `domain/events.py` | high |
| L4.3 | Provenance reconstruction | `domain/provenance.py` | high (demo moment) |
| L4.4 | Document anchoring (hash + CID) | `domain/documents.py` | medium |
| L4.5 | Recall traceability | `domain/provenance.py` | high (story) |
| L5.1 | IoT oracle ingestion | `integrations/oracle.py` | high |
| L5.2 | ERP / CSV connector | `integrations/erp_connector.py` | low |
| L6.1 | REST API | `api/app.py` | high |
| L6.2 | Live dashboard | `web/` | critical (usability 25%) |
| L6.3 | Audit certificate / selective disclosure | `audit/certificate.py` | high |
| L6.4 | CLI & demo scripts | `cli.py`, `scripts/` | medium |
| L6.5 | Metrics & benchmark harness | `bench/` | medium |

---

# L0 — Trust & Identity

*Who is allowed to say anything at all?* In a permissioned chain this layer replaces "proof of
work" as the source of Sybil resistance: membership is the scarce resource.

### L0.1 Consortium, genesis & governance

**Why.** A supply chain chain has no anonymous miners. The genesis block must encode *who the
founders are, which keys they hold, and how the set changes*. Without this you cannot answer
"why is this block valid?".

**Build.**
- `ChainConfig` (frozen dataclass): `chain_id="traceledger-vacci-1"`, `block_time_ms`,
  `max_tx_bytes`, `max_block_txs`, `finality_threshold=2/3`, `epoch_length=100`.
- Genesis payload: validator list (DID, pubkey, voting power), actor registry root, initial
  policy set, chain start timestamp.
- Governance transactions: `ADD_VALIDATOR`, `REMOVE_VALIDATOR`, `UPDATE_POLICY`, `ADMIT_ACTOR`.
  They take effect at the next epoch boundary — never mid-block (determinism).
- Genesis file is a human-readable JSON committed to git; its hash is printed at node startup so
  every node can prove it booted the same network.

**Example.**
```json
{
  "chain_id": "traceledger-vacci-1",
  "genesis_time": "2026-11-20T00:00:00Z",
  "validators": [
    {"did": "did:sc:biogen.hk",   "pubkey": "9f2c…", "power": 1},
    {"did": "did:sc:coldmove.hk", "pubkey": "71ab…", "power": 1},
    {"did": "did:sc:hkchub.hk",   "pubkey": "c4d0…", "power": 1},
    {"did": "did:sc:customs.hk",  "pubkey": "0e88…", "power": 1}
  ],
  "params": {"block_time_ms": 3000, "finality_threshold": 0.667, "epoch_length": 100}
}
```

**Done when.** Two nodes started from the same genesis file agree on `genesis_hash`; starting
from a modified genesis produces a different hash and nodes refuse to sync.

---

### L0.2 DID + key management

**Why.** Every event must be attributable. "Account 0xabc" is not an identity a hospital can
verify. A DID document gives you a stable name plus rotatable keys.

**Build.**
- DID format: `did:sc:<org-slug>` for organisations, `did:sc:iot:<device-id>` for devices.
- Key id: `did:sc:biogen.hk#key-1`; rotation adds `#key-2` and revokes `#key-1` with an
  effective timestamp.
- Keys: Ed25519 (32-byte seed → 32-byte public key). Sign/verify over raw canonical bytes.
  Ed25519 is chosen over secp256k1 for speed and because deterministic signatures simplify tests.
- Local keystore: `data/keys/<did>.json` with `mode 0600`; **never** commit it (`.gitignore`).
  For the demo, a `--insecure-dev-keys` flag may derive keys from a passphrase so the marker can
  reproduce your run — document the risk loudly.
- The DID document (public keys, service endpoints, roles) is stored in genesis and updated by
  governance tx, so resolution is deterministic and offline.

**Example.**
```python
# target API
sk = PrivateKey.generate()
did = did_from_pubkey(sk.public_key())        # did:sc:9f3a…   (hash-based fallback)
doc = DidDocument(did="did:sc:biogen.hk", keys=[Key("key-1", pk, created_at=…)], roles=["PRODUCER"])
sig = sk.sign(canonical_bytes(tx.body))
assert verify(doc.key("key-1").pub, canonical_bytes(tx.body), sig)
```

**Done when.** `tests/test_crypto.py` passes: sign/verify round-trip, tampered byte fails,
wrong key fails, malformed base64 raises a typed error rather than crashing.

---

### L0.3 Roles, permissions & certifications

**Why.** A carrier must not be able to mint a batch; a clinic must not be able to clear customs.
Permissions are the supply-chain analogue of access control, and they are the first thing a
marker will try to break in the demo.

**Build.**
- Roles: `PRODUCER`, `CARRIER`, `WAREHOUSE`, `CUSTOMS`, `CLINIC`, `AUDITOR`, `INSURER`,
  `VALIDATOR` (a role may hold several).
- Permission matrix `(role, tx_type) -> allow|deny`, default deny.
- Certifications with expiry: `GDP`, `GDP_COLD`, `ISO_28000`, `CUSTOMS_BROKER`. The access-control
  contract checks `cert.valid_until > block_time` — expiry is evaluated against block time, never
  wall clock, or nodes disagree.
- Revocation list checked on every tx; revoked key ⇒ `AuthError.KEY_REVOKED`.

**Example.**
```python
PERMISSIONS = {
  "PRODUCER": {"ASSET_CREATE", "CUSTODY_TRANSFER", "QUALITY_ATTEST"},
  "CARRIER":  {"CUSTODY_TRANSFER", "SHIPMENT_EVENT", "ORACLE_REPORT"},
  "CUSTOMS":  {"CUSTOMS_CLEAR", "RECALL_ORDER"},
  "CLINIC":   {"DELIVERY_CONFIRM", "PAYMENT_RELEASE"},
  "AUDITOR":  set(),                    # read + verify only
}
```

**Done when.** A `CARRIER` submitting `ASSET_CREATE` is rejected with `PERMISSION_DENIED`, and
the rejection is visible in the API response (not a silent no-op).

---

# L1 — Ledger & Data

### L1.1 Canonical serialization & hashing

**Why.** 80 % of "my chain says invalid" bugs are non-deterministic serialization: dict ordering,
float formatting, Unicode normalization. Fix this first; everything hashes through it.

**Build.**
- `canonical_bytes(obj)`: UTF-8 of `json.dumps(obj, sort_keys=True, separators=(",", ":"),
  ensure_ascii=False)`. Reject `float` anywhere in a signed structure — money is integer cents,
  measurements are integers in milli-units (`temp_mc` = 4 250 means 4.250 °C).
- Domain-separated hashing:
  - leaf: `sha256(b"\x00" + tx_id_bytes)`
  - internal: `sha256(b"\x01" + left + right)`
  - object hash: `sha256(b"TL1" + canonical_bytes(obj))`
- `normalize_text()`: NFC Unicode + strip; reject control characters.

**Example.**
```python
canonical_bytes({"b": 1, "a": "café"}) == b'{"a":"caf\xc3\xa9","b":1}'
hash_object({"x": 1})[:8]  # stable across CPython 3.11/3.12, macOS/Linux
```

**Done when.** The same fixture hashes to the same value under `PYTHONHASHSEED=0` and `=random`;
a test asserts floats raise `NonDeterministicPayload`.

---

### L1.2 Transaction model & validation

**Why.** The tx is the atomic unit of truth: one signed statement by one actor.

**Build.**
```json
{
  "tx_id": "sha256:7f3c…",
  "chain_id": "traceledger-vacci-1",
  "type": "CUSTODY_TRANSFER",
  "asset_id": "VAC-PFZ-2026-L04-0091",
  "sender": "did:sc:biogen.hk",
  "recipient": "did:sc:coldmove.hk",
  "payload": {"from_location": "HK-Shatin-DC1", "to_location": "HK-KwaiChung-Hub"},
  "nonce": 41,
  "timestamp_ms": 1795000000123,
  "fee_cents": 0,
  "signer_key_id": "did:sc:biogen.hk#key-1",
  "sig": "base64url:MEUCIQ…"
}
```
- `tx_id` = `sha256(canonical(body))` where `body` is everything except `sig`.
- Validation pipeline, **in this order**, with typed errors: schema/unknown type → size ≤ 8 KiB →
  `chain_id` match → `timestamp_ms` within ±5 min of median peer time → nonce matches state →
  signature valid → stateless domain rules. Stateful rules run only during block execution.
- Replay defence: `(sender, nonce)` monotonic; `chain_id` prevents cross-network replay.

**Example rejection.**
```json
{"error": "NONCE_TOO_LOW", "expected": 42, "got": 41, "tx_id": "sha256:7f3c…"}
```

**Done when.** `tests/test_transaction.py` covers: happy path, bad signature, stale timestamp,
wrong chain_id, oversized payload, duplicate nonce, unknown type — each with its own error code.

---

### L1.3 Block structure & header hashing

**Why.** The header is the commitment: change one byte of any transaction and every downstream
hash breaks. Keep header small and body separate.

**Build.**
```json
{
  "header": {
    "version": 1,
    "chain_id": "traceledger-vacci-1",
    "height": 1284,
    "prev_hash": "sha256:ab12…",
    "merkle_root": "sha256:9d77…",
    "state_root": "sha256:3f10…",
    "timestamp_ms": 1795000003123,
    "proposer": "did:sc:coldmove.hk",
    "round": 0,
    "tx_count": 37,
    "consensus": {"type": "poa", "epoch": 12}
  },
  "hash": "sha256:5c0e…",
  "txs": ["…full tx objects…"],
  "seals": [{"validator": "did:sc:biogen.hk", "sig": "base64url:…"}]
}
```
- `hash = hash_object(header)`; seals sign the hash. Seals live **outside** the header so adding a
  signature does not change the block identity.
- `merkle_root` over `tx_id`s; `state_root` after executing all txs in order.
- Empty block: `merkle_root = sha256(b"\x00")` sentinel — define it, or you will debug `None`
  roots at 2 a.m.

**Done when.** Mutating one char in `txs[3].payload` makes `merkle_root` and `hash` recompute
differently, and `verify_block` returns `MERKLE_ROOT_MISMATCH` pointing at index 3.

---

### L1.4 Merkle tree & inclusion proofs

**Why.** This is the feature that makes "blockchain" more than a shared database: a clinic or
customs officer can verify *one* shipment event against a block header **without downloading the
block**. It is also your best 60-second demo moment.

**Build.**
- `MerkleTree(leaves: list[bytes])` → `root`, `levels`.
- Odd node count: duplicate the last node (document this; Bitcoin does the same).
- `prove(index) -> list[(sibling_hash, side)]`; `verify_proof(root, leaf, index, proof) -> bool`.
- Canonical JSON proof for export:
```json
{
  "tx_id": "sha256:7f3c…",
  "block_height": 1284,
  "block_hash": "sha256:5c0e…",
  "index": 3,
  "siblings": [{"hash": "sha256:aa…", "side": "left"}, {"hash": "sha256:bb…", "side": "right"}]
}
```
- Edge cases: 1 leaf (proof is empty, root == leaf), 0 leaves (sentinel), 1 000 leaves (depth 10).

**Done when.** `verify_proof` accepts every index of trees sized 1–257 and rejects a proof with
one flipped sibling bit. Keep the property test — markers love it.

---

### L1.5 World state & state root

**Why.** Blocks record *changes*; the state answers "who owns batch L04 right now?" without
replaying 1 284 blocks on every API call.

**Build.**
```
assets:    asset_id -> {owner, status, gtin, lot, expiry, flags[], policy_id, doc_hashes[]}
balances:  did -> cents
nonces:    did -> int
actors:    did -> {roles[], certs[], revoked_at}
contracts: policy_id -> {version, code_hash, params}
oracle:    device_id -> {last_seq, quorum_config}
```
- `apply(tx)` is a **pure function** `(state, tx, block_ctx) -> (state', events[])`. Copy-on-write
  or journal-then-commit; a failed tx must leave **zero** trace.
- `state_root` = Merkle root over `sorted((path, hash_object(value)))`. It is O(n log n) per block;
  fine below ~10⁵ assets. Say in the report that a production system uses a Patricia trie.
- Determinism rules: no iteration over unsorted dicts, no wall clock, no randomness, integer math.

**Example.**
```python
s2, ev = apply(state, tx, ctx)          # tx fails -> raise TxError, state untouched
assert s2.assets["VAC-…-0091"].owner == "did:sc:coldmove.hk"
assert state_root(s2) != state_root(state)
```

**Done when.** Executing the same block twice from the same pre-state yields byte-identical
`state_root`; a tx that raises mid-way leaves `state_root` unchanged.

---

### L1.6 Persistence & indexing

**Why.** Users judge stability (25 % of the rubric). A crash that corrupts JSON files loses marks;
SQLite with WAL does not.

**Build.** SQLite, WAL mode, one writer.
```sql
blocks(height INTEGER PRIMARY KEY, hash TEXT UNIQUE, prev_hash TEXT, header_json TEXT,
       txs_json TEXT, state_root TEXT, finalized INTEGER DEFAULT 0, received_at INTEGER)
txs(tx_id TEXT PRIMARY KEY, block_height INTEGER, idx INTEGER, sender TEXT, type TEXT,
    asset_id TEXT, ts INTEGER, raw_json TEXT)
assets(asset_id TEXT PRIMARY KEY, owner TEXT, status TEXT, gtin TEXT, lot TEXT, updated_height INTEGER)
events(seq INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT, tx_id TEXT, height INTEGER,
       type TEXT, actor TEXT, payload_json TEXT)
kv(key TEXT PRIMARY KEY, value BLOB)          -- state snapshots, last_finalized_height
```
- Indices on `txs.asset_id`, `txs.sender`, `events.asset_id`.
- Write path: append block + txs + events + state snapshot in **one** transaction.
- Recovery: on boot, load latest snapshot, replay blocks after it, verify `state_root`.
- `PRAGMA integrity_check` on startup; expose result at `/health`.

**Done when.** `kill -9` during a 1 000-tx load test, restart, `/chain/validate` returns valid and
`state_root` matches the pre-crash value.

---

# L2 — Consensus & Network

### L2.1 Validator set & PoA engine

**Why.** Consortium members are known; paying for hash power is wasteful and slow. PoA gives
sub-second finality and makes "who approved this block" a first-class fact.

**Build.**
- `ValidatorSet`: ordered list of `(did, pubkey, power)`, total power, quorum = `floor(2*P/3)+1`.
- Proposer selection: `validators[(height + round) % n]` (weighted variant: cumulative power
  bucket). Deterministic from public data — every node computes the same proposer.
- Lifecycle: `propose(block)` → peers validate → each signs the block hash → proposer aggregates
  seals → block is **final** at quorum. Broadcast the sealed block.
- Safety rules: one block per `(height, proposer)`; equivocation (two different hashes signed at
  the same height) ⇒ evidence tx ⇒ validator removed and bond forfeited.
- Liveness: if the proposer is silent for `round_timeout`, `round += 1` and the next validator
  proposes. Log it — a stalled demo with no explanation is a lost mark.

**Example.**
```python
eng = PoAEngine(validator_set, quorum=0.667)
blk = eng.propose(mempool.select(200), state, height=1285, prev=tip)
assert eng.expected_proposer(1285) == blk.header.proposer
seals = [v.sign(blk.hash) for v in eng.validators if v.did != blk.header.proposer]
assert eng.is_final(blk, seals)
```

**Done when.** 4 validators, one stopped: the chain still produces blocks after one round timeout
(3/4 = 75 % > 66.7 %). Two stopped: no new blocks, and `/health` reports `DEGRADED_NO_QUORUM`.

---

### L2.2 Block pipeline (validate → execute → commit)

**Why.** This is the heart. A single ordered pipeline prevents the classic bugs: state mutated
before validation, mempool not pruned, reorg leaving ghost events.

**Build.** `Chain.process_block(block)`:
1. structural check (height, prev_hash, hash recomputation, size limits);
2. proposer check + seal quorum check;
3. stateless tx validation, then **execute on a scratch copy** of state in order;
4. recompute `merkle_root` and `state_root`, compare with header;
5. persist atomically, mark finalized, prune mempool, emit `NewBlock` event;
6. on any failure: reject, keep old tip, record peer reputation.

**Example log line.**
```
INFO block 1284 accepted txs=37 exec_ms=41 state_root=3f10… seals=3/4
WARN block 1285 rejected reason=STATE_ROOT_MISMATCH expected=aa11 got=bb22
```

**Done when.** `tests/test_chain.py` feeds a block with a valid hash but tampered state root and
asserts rejection with no state change; then feeds the correct block and asserts acceptance.

---

### L2.3 Fork choice, finality & reorg

**Why.** Networks partition. You need a rule, and you need to show you thought about it.

**Build.**
- Rule: highest **finalized** height wins; among unfinalized forks, highest height, then lowest
  hash (deterministic tie-break).
- Finality: a block with quorum seals is irreversible; `finalized_height` exposed via API and used
  to prune. Never reorg below it.
- Reorg: roll back unfinalized blocks by replaying state from the last snapshot; re-apply the
  winning branch; regenerate `events` rows; emit `Reorg` event so the UI can react.
- Test harness: `scripts/partition_demo.py` starts two in-process nodes, disconnects, mines
  divergent blocks, reconnects, asserts convergence.

**Done when.** The partition test converges to one chain with identical `state_root` on both nodes,
and no event is duplicated or lost.

---

### L2.4 PoW baseline (for the comparison, not for production)

**Why.** "Why PoA?" is a guaranteed question. A measured answer ("PoW: 12 tx/s, 40 s to finality,
~2.1 M hashes per block; PoA: 640 tx/s, 0.8 s finality") is worth more than any citation.

**Build.**
- Same `Block` structure plus `nonce` in the header; `target = 2**(256-difficulty)`.
- Mine loop with progress callback; verify `int(hash,16) <= target`.
- Difficulty retarget every 10 blocks to a 5 s target (simple, documented).
- Benchmark harness measures: TPS, block time, finality latency, hashes/block (energy proxy).
- Emit `bench/results/consensus_comparison.csv` + a chart for the report.

**Done when.** `python -m bench.benchmark_consensus --engine pow --difficulty 3 --txs 200`
produces a CSV row, and the report contains the chart with both engines.

---

### L2.5 Mempool, nonce & fee ordering

**Why.** Ordering is consensus. Two nodes with different mempool order produce different state
roots — a subtle bug that only appears under load.

**Build.**
- `dict[tx_id] -> Tx` plus `heap[( -fee, timestamp_ms, tx_id)]`; **canonical ordering** by
  `(fee desc, timestamp asc, tx_id asc)`.
- Per-sender queue: only the next nonce is executable; later nonces wait ("nonce gap").
- Limits: 5 000 txs / 20 MB; evict lowest fee; TTL 2 h; drop on `NONCE_TOO_LOW` after a block.
- `select_for_block(max_txs, max_bytes)` must be deterministic and stop at the byte budget.

**Done when.** Two nodes given the same 1 000 txs in shuffled order produce identical blocks;
a sender's txs never appear out of nonce order.

---

# L3 — Contracts & Rules

> Design choice: **no EVM**. A deterministic Python rule engine over a JSON policy DSL is smaller,
> auditable, and easier to explain in 8 minutes — and explaining *why* is itself a mark.

### L3.1 Deterministic rule engine (sandbox & metering)

**Why.** Rules must run identically on every node, forever, with no I/O.

**Build.**
- Contract interface:
```python
class Contract:
    id: str
    version: int
    def on_tx(self, ctx: TxContext, state: StateView) -> list[Effect]: ...
    def on_block_end(self, ctx: BlockContext, state: StateView) -> list[Effect]: ...
```
- Sandbox rules: no imports, no file/network/clock, no `eval`, no randomness, no unbounded loops.
  Enforce with a **step budget** (e.g. 10 000 operations) and recursion depth ≤ 8; exceeding it
  aborts the tx with `OUT_OF_GAS` and the tx still pays its fee.
- `Effect` = declarative mutation (`SET_ASSET_FLAG`, `MOVE_CUSTODY`, `RELEASE_ESCROW`, `EMIT`),
  applied by the state layer. Contracts never mutate state directly — that is what makes replay
  and dry-run trivial.
- `dry_run(tx)` executes against a copy for the API's "what would happen?" endpoint.

**Done when.** A policy with a `while True` loop is rejected at load time; a tx that exceeds the
budget fails cleanly and does not corrupt state.

---

### L3.2 Policy DSL

**Why.** Business rules change per product and per jurisdiction. Hard-coding them means a code
change and a chain upgrade for every new customer. A DSL is the "smart contract" story in a form
you can actually finish in three weeks.

**Build.** JSON, no `eval`. Objects: `when` (condition tree), `then` (effects), `params`.
```json
{
  "id": "coldchain-pharma-v1",
  "version": 3,
  "applies_to": {"gtin_prefix": "VAC-"},
  "rules": [
    {"id": "excursion-flag",
     "when": {"all": [
        {"event": "TEMPERATURE_REPORT"},
        {"field": "temp_mc", "op": ">", "value": 8000}
     ]},
     "then": [{"action": "SET_ASSET_FLAG", "flag": "EXCURSION"}]},

    {"id": "auto-quarantine",
     "when": {"all": [
        {"event": "SHIPMENT_ARRIVE"},
        {"field": "excursion_minutes", "op": ">", "value": 30}
     ]},
     "then": [{"action": "MOVE_CUSTODY", "to": "did:sc:hkchub.hk"},
              {"action": "SET_STATUS", "status": "QUARANTINED"},
              {"action": "EMIT", "event": "QUARANTINE_ORDER"}]},

    {"id": "pay-on-clean-delivery",
     "when": {"all": [
        {"event": "DELIVERY_CONFIRM"},
        {"field": "excursion_minutes", "op": "<=", "value": 10},
        {"field": "data_gaps", "op": "=", "value": 0}
     ]},
     "then": [{"action": "RELEASE_ESCROW", "to": "did:sc:biogen.hk"}]}
  ]
}
```
- Operators: `eq, ne, gt, gte, lt, lte, in, between, exists`.
- Combinators: `all`, `any`, `not`.
- Every rule evaluation is logged with `(rule_id, matched, gas_used)` — this trace is gold in the
  demo and in the report's evaluation section.

**Done when.** Editing the threshold in the JSON changes behaviour with no code change; the
`/contracts/{id}/simulate` endpoint returns the matched rule ids.

---

### L3.3 Custody & access-control contract

**Why.** Counterfeit risk concentrates at custody handovers. Enforce: right role, valid
certification, no sanctions, and one owner at a time.

**Build.**
- On `CUSTODY_TRANSFER`: sender is current owner; recipient has a role allowed for the asset class;
  recipient's `GDP_COLD` cert valid; recipient not revoked; asset not `RECALLED`/`QUARANTINED`.
- Atomic swap: owner changes and a `CustodyTransferred` event is appended in the same tx.
- Delegation: a carrier may nominate a subcontractor only if the policy allows and the
  subcontractor is registered — otherwise `DELEGATION_NOT_PERMITTED`.

**Example failure.**
```json
{"error":"CERT_EXPIRED","actor":"did:sc:coldmove.hk","cert":"GDP_COLD","expired_at":"2026-10-31T00:00:00Z"}
```

**Done when.** A transfer to an uncertified actor is rejected with a message naming the missing
cert; the asset owner is unchanged.

---

### L3.4 Cold-chain quality gate

**Why.** This is the domain-specific core: the chain must be able to *prove* the batch stayed
within 2–8 °C and act on violations without a human in the loop.

**Build.**
- Input: signed `TEMPERATURE_REPORT` events (`temp_mc`, `seq`, `device_id`, `ts`).
- Compute per-leg and end-to-end: `min`, `max`, `mean`, `mrd_minutes` (mean kinetic temperature —
  optional bonus), `excursion_minutes` (time above 8 000 mc or below 2 000 mc).
- Excursion > 30 min ⇒ `QUARANTINED`; 10–30 min ⇒ `REVIEW_REQUIRED`; `> 60 min` ⇒ `REJECTED`
  and trigger a recall candidate.
- Missing readings for a leg ⇒ `DATA_GAP`, which blocks escrow release (no data, no payment).
- Emit a `QualitySummary` object attached to the asset passport and the certificate.

**Example.**
```json
{"asset_id":"VAC-PFZ-2026-L04-0091","leg":"HKG→SZX","readings":288,
 "temp_min_mc":2100,"temp_max_mc":9400,"excursion_minutes":42,
 "verdict":"QUARANTINED","rule_id":"excursion-flag"}
```

**Done when.** Replaying the recorded IoT fixture yields exactly the same verdict and excursion
minutes on two different machines; a 9-minute excursion does not quarantine.

---

### L3.5 Payment escrow & dispute

**Why.** Closing the loop from "data" to "money" is what makes the project a system, not a log.

**Build.**
- `ESCROW_LOCK` on shipment creation (payer → contract address, integer cents).
- Release conditions: `DELIVERY_CONFIRM` + clean quality summary + geofence match (±500 m).
- Timeout: after `delivery_deadline`, payer may `ESCROW_REFUND`; carrier may open a dispute.
- Dispute: `ARBITRATOR` role decides `SPLIT` with basis points; decision is a signed tx and is
  itself auditable. Show the dispute flow in the video — it is memorable.
- Fees: flat `fee_cents` per tx, burned or paid to the proposer (pick one, state it).

**Example.**
```json
{"type":"ESCROW_RELEASE","asset_id":"VAC-…-0091",
 "amount_cents":1250000,"to":"did:sc:biogen.hk",
 "conditions":{"delivery":true,"quality":"CLEAN","geofence_m":37}}
```

**Done when.** A clean delivery releases funds exactly once (replay of the release tx fails with
`ALREADY_RELEASED`); a quarantined delivery leaves funds locked and the UI shows why.

---

# L4 — Domain & Provenance

### L4.1 Asset/batch model & lifecycle state machine

**Why.** Generic "key-value on a chain" demos feel hollow. A rigorous state machine shows domain
modelling — and the rubric's functionality criterion rewards completeness.

**Build.**
- Identity: `asset_id = "VAC-PFZ-2026-L04-0091"` (GTIN + lot + serial). Serialised unit tracked
  separately as `item_id` when the batch is split — say explicitly whether you track batch or unit.
- States:
```
CREATED → IN_TRANSIT → AT_WAREHOUSE → CUSTOMS_HOLD → IN_TRANSIT → DELIVERED → SOLD
   │            │             │              │
   └────────────┴─────────────┴──────────────┴──→ QUARANTINED → RECALLED
                                              └──→ REJECTED
```
- Transitions table `(state, event) -> state` with guards; unknown transition ⇒ `ILLEGAL_TRANSITION`.
- Fields: `gtin, lot, serial, name, quantity, unit, expiry_date, origin, metadata_hash,
  doc_hashes[], policy_id, owner, status, flags[]`.

**Example illegal transition.**
```json
{"error":"ILLEGAL_TRANSITION","asset_id":"VAC-…-0091","state":"RECALLED","event":"CUSTODY_TRANSFER"}
```

**Done when.** Every edge in the diagram has a test; every non-edge is rejected. Keep the diagram
in the report — it is a free "architecture" figure.

---

### L4.2 Event catalog & payload schemas

**Why.** The chain is an event log; if event payloads are ad-hoc dicts, provenance queries become
guesswork. Define them once.

**Build.** Typed dataclasses + JSON schema per event:

| Event | Sender roles | Required fields |
|---|---|---|
| `ASSET_CREATE` | PRODUCER | gtin, lot, quantity, expiry, metadata_hash |
| `CUSTODY_TRANSFER` | owner | from_location, to_location, recipient |
| `SHIPMENT_DEPART` / `ARRIVE` | CARRIER | location, vehicle_id, ts |
| `TEMPERATURE_REPORT` | CARRIER/IoT | device_id, seq, temp_mc, lat, lon |
| `QUALITY_ATTEST` | WAREHOUSE | inspector_did, result, doc_hash |
| `CUSTOMS_CLEAR` | CUSTOMS | declaration_id, doc_hash |
| `DELIVERY_CONFIRM` | CLINIC | received_by_hash, condition |
| `PAYMENT_RELEASE` / `ESCROW_*` | CLINIC/contract | amount_cents, to |
| `RECALL_ORDER` | PRODUCER/CUSTOMS | reason_code, scope |

- Every event gets `seq` (per asset, monotonic), so gaps are detectable.
- Schema version per event type; old events stay valid forever (append-only).

**Done when.** A payload missing a required field fails at the API boundary with a field-level
error, not deep inside execution.

---

### L4.3 Provenance reconstruction & verification

**Why.** This is the user-facing payoff: "show me everything that happened to this batch, and
prove it." It exercises every lower layer at once.

**Build.**
- `build_journey(asset_id)` → ordered events with block height, tx hash, signer, Merkle proof
  reference, location, timestamp.
- `verify_asset(asset_id)` checks, in order:
  1. asset exists and `created` event is at height ≥ genesis;
  2. custody continuity: for each transfer, `tx.sender == previous owner`;
  3. every event signature valid against the DID document **at that height** (key rotation!);
  4. event `seq` has no gaps;
  5. each `doc_hash` matches the off-chain document;
  6. quality summary recomputes from raw readings;
  7. every block header in the range is linked and Merkle-valid.
- Output: `VerificationReport{ok, checks[], first_failure, confidence}` — never a bare boolean.

**Example.**
```json
{"asset_id":"VAC-…-0091","ok":true,
 "checks":[{"name":"hash_chain","ok":true},{"name":"signatures","ok":true,"count":41},
           {"name":"custody_continuity","ok":true},{"name":"merkle","ok":true}],
 "chain":{"from_height":1180,"to_height":1284}}
```

**Done when.** Deleting one `CUSTODY_TRANSFER` row from SQLite makes `verify_asset` fail at
`custody_continuity` with the exact asset and height.

---

### L4.4 Document anchoring (hash + CID)

**Why.** Certificates of analysis, customs declarations and GDP certificates are megabytes; they
must not go on-chain. Anchor the hash, keep the file off-chain, verify on demand.

**Build.**
- `doc_hash = sha256(file_bytes)`; store `{"name","mime","size","sha256","cid"}` on-chain.
- Off-chain store: `data/docs/<sha256>` (content-addressed, dedupes automatically); a stub
  `IpfsStub` shows where a real CID would go.
- Verification: `GET /documents/{hash}/verify?asset_id=…` recomputes and compares.
- Redaction: never store the file's contents in a tx payload; only the hash and metadata.

**Done when.** Replacing a PDF in `data/docs/` with a different file makes `verify_asset` fail at
`document_hash` and names the document.

---

### L4.5 Recall traceability

**Why.** Recalls are the highest-stakes supply-chain operation and the clearest blockchain story:
"which clinics received batch L04, and when?" Answering in seconds, with proof, is the demo climax.

**Build.**
- Forward trace: from batch → all custody transfers → all downstream assets/units → clinics.
- Backward trace: from a clinic's unit → all upstream handlers and temperature history.
- Impact set: `{clinics[], units, contact_hash, deadline}`; the recall tx carries `scope` and
  `reason_code`.
- Freeze: policy blocks any further transfer of recalled assets; escrow auto-refunds.
- Export a recall report (JSON + printable HTML) with per-event Merkle proofs.

**Example.**
```json
{"recall_id":"RCL-2026-11-0091","scope":["VAC-PFZ-2026-L04-0091"],
 "affected_units":1200,"affected_sites":["did:sc:qmc.hk","did:sc:pwh.hk"],
 "first_event_height":1180,"proof_root":"sha256:…"}
```

**Done when.** Recall of one batch marks exactly the downstream units and no others; the affected
site list matches the fixture hand-computed in the test.

---

# L5 — Integration

### L5.1 IoT oracle ingestion

**Why.** The chain is only as good as its inputs. Design the oracle as an adversarial component,
not as `requests.post(temp=4.2)`.

**Build.**
- Device DID + key; reading `{asset_id, device_id, seq, ts, temp_mc, lat, lon, humidity}`.
- Gateway collects 3 sensors per container, requires 2-of-3 agreement within ±0.5 °C and ±100 m;
  otherwise `ORACLE_DISAGREEMENT` and no tx.
- Replay protection: `seq` strictly increasing per device; state stores `last_seq`; a replayed
  reading is rejected.
- Plausibility: timestamp within ±2 min, temperature within −80…+60 °C, location jump < 1 000 km/h.
- Signed aggregate submitted as one `TEMPERATURE_REPORT` tx carrying the three signatures.
- `iot_simulator.py` replays a CSV trace so the demo is repeatable and offline.

**Example.**
```json
{"device_id":"iot:container-42","seq":1043,"temp_mc":4250,"lat":22.3193,"lon":114.1694,
 "sig":"base64url:…","witnesses":[{"device_id":"iot:c42-b","temp_mc":4300,"sig":"…"},
                                  {"device_id":"iot:c42-c","temp_mc":4210,"sig":"…"}]}
```

**Done when.** A replayed `seq` is rejected with `ORACLE_REPLAY`; a 2.0 °C disagreement aborts
ingestion; the fixture trace produces the documented excursion.

---

### L5.2 ERP / CSV connector

**Why.** Real partners will not rewrite their ERP for your demo. A connector proves the system
fits an organisation, and it is cheap to build.

**Build.** CSV import (`batch_id, gtin, lot, qty, expiry, origin`) → draft tx batch;
idempotency key per row (`sha256(erp_row)`), so re-running the import does not duplicate assets;
dry-run mode prints the tx plan; error report lists rejected rows with reasons.

**Done when.** Importing the same CSV twice creates the assets once, and the second run reports
`skipped: 250, created: 0`.

---

# L6 — Application & UX

> Usability is 25 % of the coding stream. A brilliant chain behind an ugly, crashing UI loses
> marks; a clean UI over a decent chain gains them.

### L6.1 REST API

**Why.** The UI and the CLI should both be thin clients of one API. It also gives the marker a
way to poke the system without your UI.

**Build.** FastAPI + pydantic, OpenAPI at `/docs`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/transactions` | submit signed tx (returns tx_id, or typed error) |
| GET | `/api/v1/transactions/{tx_id}` | status + block + proof |
| GET | `/api/v1/transactions/{tx_id}/proof` | Merkle inclusion proof |
| GET | `/api/v1/assets` | list/filter by owner, status, gtin |
| GET | `/api/v1/assets/{id}` | passport: state + journey + quality |
| GET | `/api/v1/assets/{id}/verify` | `VerificationReport` |
| GET | `/api/v1/assets/{id}/journey` | timeline for the UI |
| POST | `/api/v1/oracle/readings` | ingest signed IoT reading |
| GET | `/api/v1/blocks` `/blocks/{height}` | explorer |
| GET | `/api/v1/chain/validate` | full verification |
| GET | `/api/v1/actors` | registry (public fields only) |
| POST | `/api/v1/contracts/{id}/simulate` | dry-run a policy |
| GET | `/api/v1/metrics` | TPS, block time, mempool, finality |
| GET | `/health` | liveness + DB integrity + quorum status |
| WS | `/ws` | live blocks and events |

- Error envelope: `{"error":{"code","message","details","trace_id"}}` — consistent codes everywhere.
- Pagination: `?limit=&cursor=`, never unbounded lists.
- Auth: signature challenge (`GET /auth/challenge` → sign nonce → `POST /auth/verify` → short-lived
  token). Actors may only submit txs for themselves — the server re-checks the signature anyway.

**Done when.** `curl` covers the whole demo without the UI; `/docs` is usable; every error has a
stable code documented in `docs/ARCHITECTURE.md`.

---

### L6.2 Live dashboard

**Why.** This is what the marker sees for 8 minutes. It must tell the story without narration:
batch created → moved → temperature spike → quarantine → proof.

**Build (3 pages).**
1. **Overview** — KPI cards (height, TPS, assets, open escrows), live block feed, consensus health.
2. **Asset passport** — stepper timeline, map route (SVG, no external tiles), temperature chart
   with the 2–8 °C band shaded, document list with verify badges, "Verify provenance" button that
   runs the checks with per-check spinners.
3. **Explorer** — blocks → txs → JSON + Merkle proof visualiser (tree drawn with SVG).
- Plus a **Tamper Lab** panel: mutates a SQLite row, then shows verification failing at the exact
  height. This is the 30-second "wow" — build it.
- Tech: vanilla JS or React; Chart.js via CDN or hand-rolled SVG. No build step is a feature
  (the marker just opens the page).
- Accessibility: keyboard focus, colour-blind-safe palette, no colour-only status.

**Done when.** A non-CS friend can answer "did this batch stay cold?" in under 30 seconds without
being told where to click. Run a 5-person informal test and record the result in the report.

---

### L6.3 Audit certificate & selective disclosure

**Why.** "Prove it to someone who was not there" is the point of the whole system. A PDF/JSON
certificate with Merkle proofs is concrete, demo-able, and impressive.

**Build.**
- `GET /api/v1/assets/{id}/certificate` → signed JSON: asset summary, event list, per-event Merkle
  proof, block headers, verification instructions, verifier command.
- `verify_certificate(cert)` offline: recompute hashes, check signatures, check proofs — no node
  needed. Ship `scripts/verify_certificate.py`.
- Selective disclosure: `?disclose=temperature,custody` omits commercial fields; the verifier still
  validates hashes because omitted fields are replaced by commitments, not deleted.
- Optional: QR code on the certificate linking to the passport page.

**Done when.** The certificate verifies on a laptop with no network and no database; tampering with
one event invalidates exactly that event.

---

### L6.4 CLI & demo scripts

**Why.** Reproducibility is explicitly marked ("ensuring reproducibility").

**Build.** `traceledger` CLI: `init`, `node start`, `wallet new`, `tx submit`, `asset show`,
`chain verify`, `demo seed`, `demo tamper`. Scripts:
- `scripts/seed_demo_data.py` — 6 actors, 12 batches, 3 legs each, deterministic seed.
- `scripts/demo_pharma_coldchain.py` — the full happy path + one excursion, prints a readable log.
- `scripts/tamper_demo.py` — mutate → verify → show failure → restore.
- `scripts/verify_certificate.py` — offline verifier.

**Done when.** `make demo` from a clean clone produces the same output on a fresh machine
(except timestamps), in under 60 seconds.

---

### L6.5 Metrics & benchmark harness

**Why.** Numbers turn a demo into an evaluation. One table with PoA vs PoW, TPS, latency and
proof size is worth a lot of report credibility.

**Build.**
- Instrument: block time, tx execution time, mempool depth, rejection counts by code, proof size,
  verification time.
- Bench scenarios: (a) 1 000 transfers, (b) 10 000 IoT readings, (c) tamper detection latency,
  (d) proof verification time vs tree size.
- Output `bench/results/*.csv` + `docs/figures/*.png` from a deterministic script.

**Done when.** The report's evaluation section cites numbers produced by `make bench`, and the
chart regenerates from the CSV.

---

## 4. Cross-cutting concerns

### 4.1 Threat model (put this table in the report)

| Threat | Mitigation | Demo |
|---|---|---|
| Record tampering by a partner | hash chain + signatures + Merkle root | Tamper Lab |
| Counterfeit batch | signed `ASSET_CREATE` + GTIN/lot uniqueness + custody continuity | duplicate create rejected |
| Forged temperature data | device keys + 2-of-3 oracle + `seq` replay guard + plausibility | replay rejected |
| Custody theft / double transfer | owner check + atomic swap + nonce | transfer by non-owner rejected |
| Replay of a valid tx | `chain_id` + per-sender nonce | resubmit → `NONCE_TOO_LOW` |
| Key compromise | rotation + revocation list + short-lived API tokens | revoke then submit → `KEY_REVOKED` |
| Equivocating validator | double-sign evidence → removal + bond | `scripts/partition_demo.py` |
| Escrow fraud | conditions evaluated on-chain from signed events | quarantine keeps funds locked |
| Data poisoning at source | independent witnesses + audits + reputation | oracle disagreement |
| Privacy leak | no PII on-chain, hashes only, selective disclosure | certificate redaction |

### 4.2 Determinism checklist (every consensus bug lives here)

- [ ] no `float` in signed data
- [ ] no wall clock — use `block.timestamp_ms`
- [ ] no `set`/`dict` iteration without sorting
- [ ] no randomness
- [ ] no locale-dependent formatting (`str.lower`, `%f`)
- [ ] integer division only for money
- [ ] same Python version pinned in `pyproject.toml`

### 4.3 Testing strategy

| Level | What | Tool |
|---|---|---|
| Unit | hash, sign, Merkle, tx validation, state transitions | pytest |
| Property | Merkle proofs for n=1..257; canonical hash stability | pytest + hypothesis (optional) |
| Integration | block pipeline, reorg, escrow, oracle | pytest fixtures |
| System | 4 in-process nodes, partition, replay | `scripts/partition_demo.py` |
| API | contract tests against OpenAPI | httpx TestClient |
| Adversarial | tamper, replay, forged signature, oversized tx | `tests/test_attacks.py` |
| Performance | TPS, proof size, verification time | `bench/` |

Target: ≥ 75 % line coverage on `core/` and `contracts/`, and **zero** failing tests in the
submitted zip. A failing test in the zip costs more than it gains.

### 4.4 Privacy & compliance

- GDPR/PDPO: personal data off-chain; `received_by_hash` is a salted hash.
- Data minimisation: only fields required by the rule are on-chain.
- Right to erasure vs immutability: store PII in a deletable off-chain store keyed by hash; the
  chain keeps only the hash. Discuss the tension in the report — it is a strong "critical
  evaluation" paragraph.

### 4.5 Governance

- Who admits an actor? Majority of validator power.
- Who changes a policy? Majority, effective next epoch.
- Who arbitrates? `ARBITRATOR` role, decisions on-chain and appealable by governance.
- Who pays? Flat fee, waived for `AUDITOR`/`CUSTOMS` reads.

---

## 5. The 12 features that earn the "technical depth" marks

1. Merkle inclusion proof + offline certificate verifier.
2. 2-of-3 oracle quorum with replay protection.
3. JSON policy DSL with dry-run and per-rule gas trace.
4. Measured PoA vs PoW comparison (TPS, finality, energy proxy).
5. Double-sign detection and slashing.
6. Reorg handling with event regeneration.
7. Tamper Lab: live demonstration that verification pinpoints the modified block.
8. Selective disclosure certificate.
9. Deterministic replay from a state snapshot.
10. Recall impact analysis (forward + backward trace).
11. Idempotent ERP import.
12. Accessibility + usability test result in the report.

Pick 6–8. **Finish them** rather than starting all 12.

---

## 6. How the pieces run together (the 60-second story)

1. `BioGen` creates batch `VAC-PFZ-2026-L04-0091` and locks 12 500 HKD in escrow (L4.1, L3.5).
2. `ColdMove` takes custody; a container sensor reports 4.1 °C every 30 s through the oracle (L5.1).
3. The chain batches readings into blocks; PoA validators seal them (L2.1, L2.2).
4. Mid-route the container hits 9.4 °C for 42 minutes; the quality gate flags `EXCURSION` and
   quarantines the batch on arrival (L3.2, L3.4).
5. Escrow does **not** release. `ColdMove` disputes; the arbitrator splits 60/40 (L3.5).
6. `HK Cold Hub` recalls the batch; the forward trace lists the two affected clinics (L4.5).
7. A customs officer scans the QR, downloads the certificate, and verifies every Merkle proof
   offline in 40 ms (L1.4, L6.3).
8. Someone edits SQLite to hide the excursion; the Tamper Lab shows verification failing at the
   exact height, and the edit is rejected by every other node (L1.6, L6.2).

---

## 7. Rubric mapping (coding stream)

| Criterion | Weight | Where you earn it |
|---|---|---|
| Usability — runnable & accessible | 25 % | `make demo`, Dockerfile, seeded data, no manual DB setup |
| Usability — UI & interaction | | 3-page dashboard, Tamper Lab, clear states, accessibility |
| Usability — stability | | SQLite WAL, typed errors, 0 failing tests, `/health` |
| Functionality — features | 50 % | all 7 layers present and cohesive |
| Functionality — depth/innovation | | oracle quorum, DSL, Merkle proofs, PoA/PoW benchmark |
| Functionality — completeness | | happy path **and** dispute, recall, tamper paths |
| Functionality — code quality | | modularity, docstrings, typed errors, 75 % coverage |
| Writing — report | 25 % | 1–2 page brief, architecture figure, evaluation numbers |
| Writing — docs | | README, ARCHITECTURE, this framework, API docs |
| Video | 20 % | scripted 8 min, live demo, one failure shown honestly |

Full breakdown: `docs/RUBRIC_MAPPING.md`.

---

## 8. Definition of done (checklist before you zip)

- [ ] `make install && make demo` works from a clean clone on a machine that is not yours.
- [ ] 4-node local network starts with one command; one node can be killed and restarted.
- [ ] Seed data produces 12 assets, 3 with excursions, 1 recall.
- [ ] All tests pass; coverage ≥ 75 % on `core/` and `contracts/`.
- [ ] `/docs` (OpenAPI) is complete; every error code is documented.
- [ ] Certificate verifies offline, with the node **stopped**.
- [ ] Tamper Lab demonstrates detection in < 5 s.
- [ ] README has screenshots and a 3-command quickstart.
- [ ] Report is 2 pages, includes the architecture figure and the PoA/PoW table.
- [ ] Video is 5–10 min, face + voice, 1024×768+, mp4.
- [ ] No secrets, no `data/`, no `__pycache__`, no venv in the zip.
