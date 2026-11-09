# Brief Report Outline (1–2 pages, 10 %)

The coding stream asks for **1–2 pages explaining your code**, plus the GitHub link. Two pages is
~1 100 words at 11 pt with one figure. This is not the research stream: no literature review, no
long methodology. Spend the space on **architecture, the hard parts, and evidence**.

---

## Page budget

| Section | Words | Content |
|---|---|---|
| Title + metadata | 30 | name, SID, course, date, GitHub URL, demo video URL |
| 1. Problem & scope | 130 | the trust problem, the consortium, what is in/out of scope |
| 2. Architecture | 220 + figure | the 7-layer diagram, one sentence per layer, data flow |
| 3. Key design decisions | 260 | PoA, no EVM, hash-on-chain, integers not floats, SQLite |
| 4. Hard parts solved | 220 | Merkle proofs, oracle quorum, deterministic replay, reorg |
| 5. Evaluation | 180 + table | PoA vs PoW numbers, tamper detection, test coverage, usability test |
| 6. Limitations & future work | 110 | oracle problem, governance, privacy, scale |
| 7. Reproducibility | 80 | `make demo`, versions, seed, where the fixtures live |
| Figure + caption | — | architecture; block/tx/Merkle inset |

Total ≈ 1 230 words + 1 figure + 1 table. Fits two pages if you use 10.5–11 pt and narrow margins.

---

## Skeleton (copy this, then fill)

### Title
**TraceLedger: A Permissioned Blockchain with Merkle-Verifiable Provenance for Cold-Chain Pharmaceuticals**
*CSCI2730 Blockchain Project — Development Coding Stream*
Name · SID · 5 Dec 2026 · `github.com/<you>/traceledger` · video: `<link>`

### Abstract (60–80 words)
> Pharmaceutical recalls and cold-chain disputes cost billions because each party keeps its own
> records, and the party that owns a record can rewrite it. TraceLedger is a runnable four-node
> proof-of-authority blockchain in which custody handovers, temperature readings and customs
> clearances are signed by the party that causes them, checked by a deterministic JSON policy
> engine, and verifiable by a third party from a 64-byte Merkle proof. I report throughput, tamper
> detection and usability measurements.

### 1. Problem and scope (130)
- Two failure modes: **counterfeit/recall** (can't trace forward fast enough) and **dispute**
  (each side's data is editable).
- Why a consortium chain rather than a shared database: no single administrator; every claim
  attributable to a key; independent verification by an outsider.
- Scope: batch-level tracking of a vaccine, 6 actors, 4 validators. Out of scope: unit-level serials,
  real IPFS, production P2P, ZK privacy.

### 2. Architecture (220 + figure)
Walk the 7 layers **top-down** in prose (the reader cares about the demo), then one sentence each:

1. **L6 Application** — dashboard, REST, offline certificate verifier.
2. **L5 Integration** — 2-of-3 IoT oracle, ERP CSV import, content-addressed documents.
3. **L4 Domain** — batch lifecycle state machine, typed event catalog, provenance reconstruction.
4. **L3 Contracts** — deterministic rule engine over a JSON policy DSL, escrow.
5. **L2 Consensus** — mempool, PoA proposer/seal/finality, PoW baseline.
6. **L1 Ledger** — transaction, block, Merkle tree, world state, SQLite.
7. **L0 Identity** — DIDs, Ed25519 keys, role/certification registry.

Then one paragraph of **data flow**: signed tx → mempool → proposer executes on scratch state →
Merkle + state root → 3/4 seals → commit → event → dashboard.

> **Figure 1** (full width): the layered diagram from `docs/figures/architecture.png`, with a small
> inset showing `tx → block header → merkle root → proof`.

### 3. Key design decisions (260)
Use a compact table — it reads as engineering maturity:

| Decision | Choice | Why | Cost |
|---|---|---|---|
| Consensus | PoA | known members, fast finality | trust in validator set |
| Execution | JSON DSL, no EVM | safe, auditable, finishable | no arbitrary logic |
| Data | hash on-chain, file off-chain | size, GDPR | availability risk |
| Numeric | scaled integers | determinism | UI conversion |
| Storage | SQLite WAL | zero-install, crash-safe | single writer |
| Identity | Ed25519 DIDs | speed, deterministic sigs | no MetaMask |

Then 2–3 sentences on the **most consequential** choice: no `float` in signed payloads, because a
single formatting difference between two nodes forks the chain.

### 4. Hard parts solved (220)
Pick **three**, with the mechanism and the test that proves it:

1. **Determinism.** Canonical JSON (sorted keys, no floats) + golden hash vectors; two nodes replay
   the same blocks to byte-identical state roots.
2. **Selective verification.** Merkle inclusion proof (64 bytes for a 4-tx block) lets an auditor
   verify one event without the chain; the offline verifier needs no database.
3. **Oracle trust.** 2-of-3 sensor quorum ±0.5 °C, monotonic `seq` replay guard, plausibility bounds.
4. *(optional)* **Reorg safety.** Finality at 2/3 seals; unfinalized branches replayed from the last
   snapshot; events regenerated so the UI never shows ghosts.

### 5. Evaluation (180 + table)
Report **measured** numbers, not adjectives.

| Metric | Result |
|---|---|
| Throughput, PoA (4 validators, 1 laptop) | ___ tx/s |
| Block time / finality | ___ s / ___ s |
| Throughput, PoW (difficulty 4) | ___ tx/s |
| Merkle proof size (1 000-tx block) | ___ bytes |
| Offline proof verification | ___ ms |
| Tamper detection (Tamper Lab) | ___ s, correct height |
| Unit + integration tests | ___ passed, ___ % coverage on core |
| Usability (5 testers, task completion) | ___/5, mean time ___ s |

One sentence of interpretation: *"PoA is ~__× faster than PoW at difficulty 4, which is why the
consortium design is appropriate; the trade-off is that safety depends on 3 of 4 known validators
being honest."*

### 6. Limitations and future work (110)
- Oracle problem: a valid signature is not truth; needs independent audits and device attestation.
- Governance is human: validator admission and arbitration are on-chain but decided off-chain.
- Privacy: selective disclosure is redaction + commitments, not zero-knowledge.
- Scale: state root is O(n log n) per block; a Patricia trie is the production answer.
- Future: ZK range proof for "stayed under 8 °C" without revealing readings; PoS with slashing;
  libp2p gossip.

### 7. Reproducibility (80)
```
git clone … && cd traceledger
python -m venv .venv && source .venv/bin/activate
make install && make demo        # seeds 12 assets, starts 4 nodes, opens :8000
make test && make bench
```
Python 3.12 · pinned deps in `requirements.txt` · deterministic seed 42 · fixtures in `fixtures/`.

---

## Writing rules that gain marks

1. **No adjective without a number.** "Fast" → "≈600 tx/s, 0.9 s to finality".
2. **Every figure is referenced in the text** ("Figure 1 shows…"), every table has a caption.
3. **Past tense for what you built, present for what it does.** "The engine validates…" / "I implemented…".
4. **Say what failed.** A paragraph on a bug you found and fixed (non-deterministic dict ordering,
   odd Merkle leaves) is more convincing than a flawless narrative.
5. **Check the page limit.** 3 pages of dense text will be penalised; cut section 3's prose, keep the table.
6. **Links that work.** GitHub repo public (or instructor added), video unlisted-but-accessible,
   test it in an incognito window.

---

## Pre-submission checklist

- [ ] Both pages fit; no orphan headings
- [ ] Figure legible when printed greyscale
- [ ] GitHub link opens without login
- [ ] Video link plays in incognito, duration 5–10 min
- [ ] Numbers in the report match `bench/results/*.csv`
- [ ] Name/SID correct; course code CSCI2730
- [ ] No "TODO", no placeholder brackets, no tracked secrets
- [ ] PDF exported (not .docx), fonts embedded
