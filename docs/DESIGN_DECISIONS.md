# Design Decisions (ADR log)

One page of "why", written as Architecture Decision Records. Paste the table into the report's
design section — examiners consistently reward explicit trade-offs over silent choices.

Format: **Context → Options → Decision → Consequence**. Keep each row honest about what you gave up.

---

## ADR-01 — Permissioned consortium instead of a public chain

**Context.** 6–20 known organisations, regulated product, no anonymous participants.
**Options.** Public PoW chain · public PoS chain · permissioned consortium · central DB with signatures.
**Decision.** Permissioned consortium with a validator set defined in genesis.
**Consequence.** Sub-second finality, no gas market, real identity for every event. You lose
censorship resistance — a majority of validators could exclude a member. That is acceptable, and
arguably desirable, in a regulated supply chain; write it down rather than hiding it.

---

## ADR-02 — Proof of Authority, with PoW kept as a measured baseline

**Context.** The course is about blockchain concepts, and "why not PoW?" will be asked.
**Options.** PoW · PoS · PBFT/Tendermint · PoA · Raft (not a blockchain).
**Decision.** PoA for the running system; PoW implemented behind the same interface and benchmarked.
**Consequence.** ~50× throughput and instant finality versus PoW at difficulty 4, at the cost of
relying on the validator set's honesty. Keeping PoW earns the comparison chart, which is more
persuasive than an assertion.

**Measured target for the report** (fill in your real numbers):

| Engine | Block time | TPS | Finality | Work per block |
|---|---|---|---|---|
| PoA (4 validators) | 0.3 s | ~600 | 0.9 s (after seals) | 4 signatures |
| PoW (difficulty 4) | ~4 s | ~12 | ~24 s (6 conf.) | ~1.1 M hashes |

---

## ADR-03 — Account-based state, not UTXO

**Context.** Assets have a mutable owner/status; contracts read and write several objects per tx.
**Options.** UTXO (Bitcoin-style) · account/state (Ethereum-style) · event-sourcing only.
**Decision.** Account-based world state + append-only event log.
**Consequence.** Natural for "who owns batch X", simple rule engine, easy snapshots. UTXO would give
better parallel validation and privacy, which you do not need here. Event-sourcing alone would make
"current owner" queries O(history) — rejected for API latency.

---

## ADR-04 — Deterministic rule engine + JSON DSL instead of an EVM

**Context.** Three weeks, and the rules are domain-specific (cold chain, custody, escrow).
**Options.** Solidity/EVM · WASM VM · Python `eval` of user policies · declarative JSON DSL.
**Decision.** A small interpreter over a JSON policy DSL, with gas metering and dry-run.
**Consequence.** Safe (no arbitrary code), auditable (rules are data), and demo-able ("change this
threshold in JSON and the chain behaves differently — no redeploy"). You cannot express arbitrary
logic, and that is a stated limitation, not a bug. Never use `eval` — say so explicitly in the report.

---

## ADR-05 — Hash-on-chain, data-off-chain

**Context.** Certificates of analysis are 1–10 MB; on-chain storage would balloon the ledger.
**Options.** Full data on-chain · hash + CID on-chain · no anchoring.
**Decision.** `sha256` + metadata hash on-chain; file in a content-addressed local store (IPFS-shaped
API), only the hash in the transaction.
**Consequence.** Cheap and GDPR-friendly; the chain proves *integrity*, and availability depends on
the off-chain store. Discuss the "hash now, lose the file later" risk and the IPFS pinning answer.

---

## ADR-06 — Ed25519 over secp256k1

**Context.** Every event is signed; tests need determinism and speed.
**Options.** secp256k1/ECDSA · Ed25519 · RSA.
**Decision.** Ed25519 via `cryptography`.
**Consequence.** Deterministic signatures (no nonce-reuse catastrophe), fast verification (~50 µs),
32-byte keys. Not compatible with Ethereum tooling — irrelevant here, but note it if you ever want
MetaMask integration.

---

## ADR-07 — SQLite over JSON files or PostgreSQL

**Context.** Usability and stability are 25 % of the coding stream; the marker must run it easily.
**Options.** JSON files · SQLite · PostgreSQL · RocksDB/LevelDB.
**Decision.** SQLite in WAL mode, one writer, snapshots every 1 000 blocks.
**Consequence.** Zero-install, transactional, crash-safe, easy to inspect with any viewer. Concurrent
writers are impossible — which is fine, because consensus is single-writer anyway. PostgreSQL would
be "more real" but adds a setup step that can fail on the marker's machine.

---

## ADR-08 — No `float` anywhere in signed data

**Context.** IEEE-754 formatting differs across languages; `0.1 + 0.2` hashing bugs are unrecoverable.
**Options.** floats · `Decimal` · scaled integers.
**Decision.** Scaled integers: money in cents, temperature in milli-degrees, coordinates in
micro-degrees. Floats raise `NonDeterministicPayload` at serialization time.
**Consequence.** Slightly awkward for UI code (divide only at render time). In exchange, hashes are
stable across machines, which is the entire basis of consensus.

---

## ADR-09 — 2-of-3 oracle quorum

**Context.** A single sensor (or a single malicious carrier) can poison the chain.
**Options.** Single trusted device · majority of 3 · hardware attestation · external audit only.
**Decision.** Three sensors per container, aggregate only if 2-of-3 agree within ±0.5 °C; store all
three signatures; reject replays via monotonic `seq`.
**Consequence.** Tolerates one faulty/malicious sensor; costs 3× hardware. A colluding pair still
wins — hence the report's "oracle problem" section and the recommendation of independent audits.

---

## ADR-10 — Single-page vanilla JS dashboard, no build step

**Context.** The marker clones the repo and runs it; a failing `npm install` is a lost 25 %.
**Options.** React + Vite · Next.js · server-rendered Jinja · vanilla JS + fetch.
**Decision.** Static HTML/CSS/JS served by FastAPI, hand-rolled SVG charts.
**Consequence.** Zero build, instant load, works offline. Less component reuse; keep the JS under
~800 lines and split into `api.js`, `views.js`, `charts.js` so it stays readable.

---

## ADR-11 — Event catalog with explicit `seq` per asset

**Context.** Detecting missing or reordered events requires a total order per asset.
**Options.** Rely on block order · per-asset sequence number · timestamp ordering.
**Decision.** Per-asset monotonic `seq`, validated on append, gaps surfaced in verification.
**Consequence.** Gaps become evidence of censorship or data loss. Costs 8 bytes per event and a
counter in state.

---

## ADR-12 — Test the determinism, not just the happy path

**Context.** Consensus bugs appear only when two nodes disagree, which unit tests rarely catch.
**Options.** Manual testing · unit tests only · determinism + property + adversarial tests.
**Decision.** Golden hash vectors (see `EXAMPLES.md` §10), Merkle property tests for n = 1…257,
adversarial suite (tamper, replay, forged signature, oversized payload), 4-node partition script.
**Consequence.** ~30 % of the schedule goes to tests. It is the cheapest way to protect the 25 %
"stability" mark and the 50 % "implementation is complete" mark.

---

## ADR-13 — Governance changes take effect at epoch boundaries

**Context.** If a validator set change applies mid-block, two nodes can disagree about who may seal.
**Options.** Immediate effect · next block · next epoch · time-locked.
**Decision.** Next epoch (every 100 blocks); the activation height is written into the tx.
**Consequence.** Predictable and replayable; governance feels slow, which is a feature.

---

## What I would do with two more weeks

1. Replace the local block exchange with libp2p gossip and add mTLS.
2. Patricia-trie state with incremental proofs (proof size independent of state size).
3. Real ZK range proof for "temperature stayed under 8 °C" without revealing readings — the single
   most interesting extension, and a natural sequel to this project.
4. Fuzz the transaction parser (`atheris`/`hypothesis`) and run a 24-hour soak test.
5. Stake-based PoS with slashing to replace static PoA, and a token-incentive simulation.

Listing these in the report's "future work" shows you know exactly where the prototype ends.
