# TraceLedger

**A permissioned blockchain for cold-chain pharmaceutical provenance.**
CSCI2730 Blockchain Project · Development-coding stream · Due **5 Dec 2026**

A four-node Proof-of-Authority chain where every custody handover, temperature reading and customs
clearance is signed by the party that causes it, checked by deterministic on-chain policies, and
verifiable by an outsider from a 64-byte Merkle proof.

> **Status: Phase 0 — scaffold.** The repository currently contains the full specification
> (docs), the project skeleton, configuration, policy files and comment-only code files.
> Each `src/**/*.py` file is a docstring spec: what it owns, the data contract, implementation
> steps, pitfalls and acceptance tests. Nothing runs yet — that is intentional, so the design is
> agreed before code is written.

---

## The 30-second version

A vaccine batch leaves a manufacturer at 4 °C. Mid-route a container reaches 9.4 °C for 42 minutes.
On arrival the chain **quarantines the batch, blocks the escrow payment and notifies the clinics** —
without a human deciding, and without anyone trusting the dashboard. An auditor later verifies the
whole history offline, and a deliberate database edit is detected at the exact block height.

---

## Quickstart (target behaviour, after implementation)

```bash
git clone <your-repo> traceledger && cd traceledger
python3.12 -m venv .venv && source .venv/bin/activate
make install                 # pip install -r requirements.txt
make demo                    # 4 nodes + seed data + dashboard at :8000
```

Then open <http://127.0.0.1:8000> → asset `VAC-PFZ-2026-L04-0091` → **Verify provenance**.

```bash
make test                    # pytest, golden vectors + adversarial suite
make bench                   # PoA vs PoW numbers -> bench/results/*.csv
make verify-cert             # offline certificate check (node stopped)
```

---

## Repository map

```
traceledger/
├── docs/
│   ├── FRAMEWORK.md        ★ the 7-layer framework, 31 elements, each with an example
│   ├── EXAMPLES.md         ★ one batch end-to-end, real hashes and Merkle proofs
│   ├── ARCHITECTURE.md       diagrams, sequences, storage schema, error taxonomy
│   ├── DESIGN_DECISIONS.md   ADR log: PoA vs PoW, no EVM, hash-on-chain, integers
│   ├── ROADMAP.md            9 Nov → 5 Dec plan, gates, cut list, risk register
│   ├── REPORT_OUTLINE.md     2-page brief report skeleton with word budget
│   ├── DEMO_SCRIPT.md        8-minute video script, shot list, delivery notes
│   └── RUBRIC_MAPPING.md     every rubric line → artefact
├── src/traceledger/
│   ├── core/                 canonical, crypto, merkle, tx, block, state,
│   │                         mempool, chain, consensus, storage, node
│   ├── identity/             DID documents, roles, certifications, auth
│   ├── domain/               asset lifecycle, event catalog, provenance, docs, metrics
│   ├── contracts/            rule engine, policy DSL, escrow, quality gate, access control
│   ├── integrations/         IoT oracle, simulator, ERP import, IPFS stub
│   ├── api/                  FastAPI routes and schemas
│   ├── audit/                full-chain verifier, certificate builder
│   └── cli.py
├── web/                      dashboard (HTML/CSS/JS, no build step)
├── tests/                    18 test modules: unit → property → adversarial → e2e
├── bench/                    PoA vs PoW benchmark harness
├── scripts/                  seed, demo, tamper, offline verifier, partition
├── config/                   genesis + node config examples
├── policies/                 cold-chain policy DSL example
├── fixtures/                 deterministic inputs (test vectors)
└── data/                     runtime only, gitignored
```

---

## The framework in one picture

```
L6  APPLICATION & UX      dashboard · REST · proof certificates · CLI
L5  INTEGRATION           IoT oracle (2-of-3) · ERP · document anchoring
L4  DOMAIN & PROVENANCE   asset lifecycle · events · recall · verification
L3  CONTRACTS & RULES     rule engine · JSON DSL · escrow · quality gate
L2  CONSENSUS & NETWORK   mempool · PoA · finality · PoW baseline
L1  LEDGER & DATA         tx · block · Merkle · state · SQLite
L0  TRUST & IDENTITY      consortium · DID/Ed25519 · roles & certifications
```

Full element table with code file, example and acceptance test: [`docs/FRAMEWORK.md`](docs/FRAMEWORK.md).
Generated figure: [`docs/figures/architecture.png`](docs/figures/architecture.png).

---

## Why this project scores well

| Rubric | How |
|---|---|
| Usability 25 % | one-command run, zero external services, 3-page dashboard, Tamper Lab |
| Functionality 50 % | 7 layers cohesive; Merkle proofs, 2-of-3 oracle, policy DSL, PoA/PoW benchmark |
| Documentation 25 % | framework + ADRs + API docs + reproducible fixtures + 2-page report |
| Depth / originality | selective disclosure certificate, gas-metered DSL, replay-protected oracle, reorg demo |
| Completeness | happy path **and** dispute, recall, tamper, partition, no-quorum |

Honest limitations (state these in the report): the oracle problem, human governance, throughput,
and privacy by redaction rather than zero-knowledge.

---

## How to use this repo

1. **Read** `docs/FRAMEWORK.md` §1–3, then `docs/EXAMPLES.md` §2–3 — 20 minutes, and you know what
   you are building.
2. **Follow** `docs/ROADMAP.md` week by week. Each week ends with a demoable slice.
3. **Implement** in the order printed at the top of `src/traceledger/__init__.py`; each file's
   docstring is the brief for that step.
4. **Never** change the golden vectors to make a test pass — change the code.
5. **Record** what you did in `docs/NOTES.md` daily; it becomes the report.

---

## Key technical decisions

| Decision | Choice | Why |
|---|---|---|
| Consensus | PoA (PoW baseline for comparison) | known members, sub-second finality |
| Execution | deterministic JSON policy DSL | safe, auditable, finishable in 3 weeks |
| Data | hash on-chain, bytes off-chain | size and privacy |
| Numerics | scaled integers (cents, milli-°C) | determinism across machines |
| Storage | SQLite WAL | zero-install, crash-safe, single writer |
| Identity | Ed25519 DIDs with height-aware keys | fast, rotation-safe verification |

Details and trade-offs: [`docs/DESIGN_DECISIONS.md`](docs/DESIGN_DECISIONS.md).

---

## Requirements

- Python 3.12
- `cryptography`, `fastapi`, `uvicorn`, `pydantic` (pinned in `requirements.txt`)
- No database server, no Node.js build, no Docker required

---

## Licence / academic integrity

Course project. Cite every external source in the report; the code here is original work. Do not
commit real keys, real personal data, or any partner's confidential documents.
