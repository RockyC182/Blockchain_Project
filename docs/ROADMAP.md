# Roadmap — 9 Nov → 5 Dec 2026

26 days, ~70–90 focused hours. The plan is **vertical-slice first**: a thin end-to-end path that
works (one asset, one transfer, one block, one screen) beats seven perfect layers that never meet.
Every week ends with something you can demo, even if ugly.

```
Week 1  Nov 9–15   L0 + L1 + skeleton           → "one signed tx in one valid block"
Week 2  Nov 16–22  L2 + L3 + L4                 → "4 nodes agree; a cold-chain rule fires"
Week 3  Nov 23–29  L5 + L6.1 + L6.2             → "dashboard tells the story end to end"
Week 4  Nov 30–Dec 5 tests, benchmark, report, video, packaging
```

---

## Week 1 — Foundations (L0, L1)

**Goal.** A single process that creates a key, signs a transaction, mines/creates a block, and
verifies the chain from scratch. No API, no UI.

| Day | Task | Done when |
|---|---|---|
| 1 | Repo, `pyproject.toml`, config, CI script, `pre-commit` | `make lint test` runs (tests empty but green) |
| 2 | `canonical.py` + `crypto.py` | golden vectors from `EXAMPLES.md` §10 pass |
| 3 | `merkle.py` | proofs valid for n = 1…257; flipped bit fails |
| 4 | `transaction.py` + validation pipeline | 7 rejection cases with typed codes |
| 5 | `block.py` + `state.py` (assets/nonces/balances) | block hash matches the vector |
| 6 | `storage.py` + `chain.py` append/verify | restart → `/chain/validate` true |
| 7 | **Gate 1**: `scripts/demo_minimal.py` | prints a 3-block chain, all hashes verify |

**Risk.** Canonicalization bugs. Mitigation: write the golden-vector test **before** the other code
and never change the vectors to make a test pass — change the code.

---

## Week 2 — Consensus, rules, domain (L2, L3, L4)

**Goal.** Four validators seal blocks; the cold-chain policy quarantines a batch; custody
continuity is verifiable.

| Day | Task | Done when |
|---|---|---|
| 8 | `mempool.py` + ordering | two shuffled inputs → identical blocks |
| 9 | `consensus.py` PoA propose/seal/finality | 3/4 seals final; 2/4 not |
| 10 | Block pipeline + reorg + peer sync | partition script converges |
| 11 | `engine.py` + `policies.py` DSL interpreter | policy change alters behaviour, no code edit |
| 12 | `access_control.py` + `quality_gate.py` | cert expiry + excursion tests pass |
| 13 | `asset.py` state machine + `events.py` catalog | every edge tested, every non-edge rejected |
| 14 | `escrow.py` + **Gate 2** | clean delivery releases once; replay fails |

**Risk.** Scope creep in the DSL. Mitigation: 6 operators, 4 actions, no nesting beyond depth 3.
Anything more is a stretch goal *after* the video is recorded.

---

## Week 3 — Integration & interface (L5, L6.1, L6.2)

**Goal.** The demo exists: seed data, live dashboard, asset passport, verification button.

| Day | Task | Done when |
|---|---|---|
| 15 | `oracle.py` 2-of-3 + replay + simulator | replayed seq rejected; fixture reproduces 42 min |
| 16 | `api/app.py` + schemas + error envelope | OpenAPI complete; curl-only demo works |
| 17 | Dashboard shell + KPI + live feed | blocks appear without refresh |
| 18 | Asset passport: timeline, chart, documents | a stranger can read the batch's story |
| 19 | Verify button + per-check UI + Merkle viewer | failure pinpoints height 1284 |
| 20 | Tamper Lab + recall view | tamper detected in < 5 s, restored cleanly |
| 21 | **Gate 3**: `make demo` on a clean clone | 60 s from clone to populated dashboard |

**Risk.** UI eats the week. Mitigation: timebox each page to one day; a plain table beats a broken
chart. Record a backup video at Gate 3 in case the demo breaks later.

---

## Week 4 — Evidence (tests, benchmark, report, video)

| Day | Task | Done when |
|---|---|---|
| 22 | Adversarial tests + coverage to ≥ 75 % | tamper/replay/forgery suites green |
| 23 | Benchmark PoA vs PoW + charts | CSV + PNG regenerate from `make bench` |
| 24 | README with screenshots; ARCHITECTURE polish | a friend can run it unaided |
| 25 | 2-page report + figures | fits 2 pages, rubric mapped |
| 26 | Video: script, record, edit, upload | 5–10 min, face + voice, 1080p |
| 27 | Package: zip, remove data/secrets, final test | fresh machine, `make demo` passes |
| 28 | Buffer | — |

> **Submit one day early.** Late penalty is 10 % per day — the most expensive mistake available.

---

## Milestones (hard gates)

| Gate | Date | Artefact | If missed |
|---|---|---|---|
| G1 | 15 Nov | 3-block chain with valid hashes | cut PoW, cut recall view |
| G2 | 22 Nov | 4 nodes + quarantine + escrow | cut escrow dispute, keep release |
| G3 | 29 Nov | full demo + dashboard | cut certificate, keep Tamper Lab |
| G4 | 3 Dec | report + video recorded | cut benchmark chart, keep tests |
| G5 | 4 Dec | zip submitted | — |

**Cut order (decide now, not at 2 a.m.):** PoW engine → selective disclosure → QR code →
recall report export → insurer view → benchmark chart → certificate PDF (keep JSON).

**Never cut:** Merkle proofs, oracle replay protection, tamper demo, tests, README. These are the
difference between "a CRUD app with hashes" and a blockchain project.

---

## Effort budget

| Area | Hours | Notes |
|---|---|---|
| Core ledger (L1) | 14 | hashing discipline is most of it |
| Consensus (L2) | 12 | PoA simple; reorg is the time sink |
| Rules + domain (L3, L4) | 16 | domain modelling pays back in the demo |
| Integration (L5) | 6 | simulator + quorum |
| API + UI (L6) | 14 | UI is the visible 25 % |
| Tests | 8 | golden vectors + adversarial |
| Report + video | 10 | script first, record twice |
| Buffer | 6 | you will need it |

---

## Weekly self-check (5 questions)

1. Can someone else run what I built, from the README alone?
2. What did I demo this week, and did it work twice in a row?
3. Which rubric line did this week's work earn marks on?
4. What is the most likely thing to break during the video?
5. Am I still on the cut list, or have I added a feature?

---

## Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Non-deterministic hashing | high | fatal | golden vectors, no floats, sorted keys |
| UI overruns | high | medium | one page per day, static fallback screenshots |
| Scope creep (EVM, ZK) | medium | high | cut list, Gate reviews |
| Demo fails live | medium | high | pre-recorded backup clip, seed data, `make demo` |
| Laptop/OS differences | medium | medium | pin Python 3.12, no native deps beyond `cryptography` |
| Report written last | high | medium | keep a `NOTES.md` daily log; outline from day 1 |
| Team member unavailable | low | high | every module has one owner and one reviewer |

---

## Daily log habit

Append to `docs/NOTES.md` every day:

```
## 2026-11-14
Done: merkle.py + proofs; fixed odd-leaf duplication bug.
Decided: duplicate last node (Bitcoin-style) — documented in ADR-12.
Blocked: none.
Tomorrow: transaction validation pipeline.
Numbers: 200 tx/s single-node block build.
```

This file becomes 60 % of the report and the video script, and it costs two minutes a day.
