# Rubric Mapping — where each mark comes from

Coding stream: **Program 70 % · Brief report 10 % · Video 20 %**.
Within the program: **Usability 25 % · Functionality 50 % · Writing & Documentation 25 %**.

Use this table as a self-audit two weeks before submission. If a row has no artefact, that mark is
being left on the table.

---

## Usability — 25 %

| Rubric line | Evidence to have | Where |
|---|---|---|
| "Fully runnable and accessible (preferably GitHub)" | public repo, `make install && make demo` from a clean clone, pinned Python 3.12 | `README.md`, `Makefile`, `requirements.txt` |
| Simple setup | no external DB/service; SQLite + local files; one command seeds everything | `scripts/seed_demo_data.py` |
| "UI and interaction design: clarity, consistency, ease of use" | 3 pages, consistent nav, status colours + text labels, empty states, loading states | `web/` |
| Domain clarity in the UI | asset passport answers "where is it, who has it, was it cold?" in one screen | `web/index.html` (passport view) |
| Accessibility | keyboard reachable, contrast ≥ 4.5:1, no colour-only meaning, semantic HTML | `web/styles.css` |
| "Stability, minimal errors" | 0 failing tests, typed errors, `/health`, crash-restart test, no unhandled 500s in the demo path | `tests/`, `api/app.py` |
| Graceful failure | rejection messages explain *why* (expired certificate, wrong role) and what to do | `docs/ARCHITECTURE.md` §6 |
| Performance feels fine | dashboard first paint < 1 s, block feed without refresh | `web/app.js` |

**Quick win:** record a 20-second GIF of the demo path and put it at the top of the README.
Markers open READMEs for ~30 seconds before deciding how generous to be.

---

## Functionality — 50 %

### "Well-implemented features aligned with objectives"

| Objective | Implemented as | Test |
|---|---|---|
| Track a batch across parties | `domain/asset.py`, `provenance.py` | `test_e2e_supplychain.py` |
| Prove authenticity | `core/merkle.py`, `audit/certificate.py` | `test_merkle.py`, `test_certificate.py` |
| Enforce business rules | `contracts/engine.py`, `policies.py` | `test_contracts.py` |
| Agree without a central admin | `core/consensus.py` | `test_consensus_poa.py` |
| Trust the sensor data | `integrations/oracle.py` | `test_oracle.py` |
| Handle recalls | `domain/provenance.py` | `test_recall.py` |

### "Technical depth, innovation, insightful integration"

Depth is not "more code"; it is **a mechanism plus evidence that it works**. Ship 6–8 of these:

| Depth marker | Where | What to say in the report |
|---|---|---|
| Merkle inclusion proofs + offline verifier | `core/merkle.py`, `scripts/verify_certificate.py` | "64-byte proof vs 40 KB block; 0.4 ms verification" |
| 2-of-3 oracle quorum + replay guard | `integrations/oracle.py` | "tolerates one faulty sensor; detects replay" |
| Deterministic rule engine with gas metering | `contracts/engine.py` | "10 000-step budget, no I/O, dry-run" |
| Policy DSL (rules as data) | `contracts/policies.py` | "threshold change without redeploy" |
| Measured PoA vs PoW | `bench/` | the comparison table |
| Double-sign detection / slashing | `core/consensus.py` | "equivocation evidence tx" |
| Reorg with event regeneration | `core/chain.py` | "no ghost events after partition" |
| Deterministic replay from snapshot | `core/storage.py`, `state.py` | "byte-identical state root" |
| Selective disclosure certificate | `audit/certificate.py` | "redaction without breaking proofs" |
| Tamper Lab | `web/app.js`, `scripts/tamper_demo.py` | the demo moment |

### "Implementation complete — all major components cohesive"

The marker will look for the **unhappy paths**, not the happy path:

- [ ] transfer to an uncertified carrier → rejected, clear reason
- [ ] duplicate asset creation → rejected
- [ ] replay of a signed tx → `NONCE_TOO_LOW`
- [ ] replayed sensor reading → `ORACLE_REPLAY`
- [ ] excursion → quarantine + escrow blocked
- [ ] recall → downstream clinics listed
- [ ] tampered DB row → verification pinpoints the block
- [ ] one validator offline → chain still finalises
- [ ] two validators offline → `NO_QUORUM`, no corruption
- [ ] restart mid-load → chain valid, state root intact

Each bullet above should exist as a test **and** be reachable from the UI or CLI.

### "Good programming practices — modularity, documentation, readability"

| Practice | Concrete artefact |
|---|---|
| Modularity | 7 packages, no circular imports, import-rule test |
| Typed interfaces | dataclasses + pydantic schemas at the boundary |
| Error handling | one error taxonomy, no bare `except:` |
| Docstrings | every public function: purpose, args, raises |
| Naming | `temp_mc`, `fee_cents`, `height` — units in the name |
| Lint/format | `ruff` + `black`, configured in `pyproject.toml` |
| CI | GitHub Actions: lint + tests on push |
| No secrets | `.gitignore` for `data/keys`, `.env.example` only |
| Reproducibility | pinned deps, deterministic seed, fixtures |

---

## Writing & Documentation — 25 %

| Rubric line | Artefact | Check |
|---|---|---|
| Brief report, 1–2 pages | `docs/REPORT_OUTLINE.md` | fits exactly 2 pages, PDF |
| Explains the code | §2–§4 of the outline | a reader who never saw the repo understands the flow |
| System architecture understandable | `docs/ARCHITECTURE.md` + figure | one figure, one paragraph of data flow |
| Algorithms explained | Merkle + PoA sections | pseudocode, not source code |
| Results presented logically | evaluation table | numbers match `bench/results/*.csv` |
| Code comments informative | module docstrings with "why", not "what" | no commented-out dead code |
| README | quickstart, screenshots, structure, troubleshooting | a friend runs it unaided |
| Usage guide | API table + `curl` examples + `--help` | `/docs` OpenAPI complete |
| Reproducibility | `make demo`, seed, versions | tested on a second machine |

**Documentation that is usually missing and easy to add:** a `TROUBLESHOOTING.md` (port in use, DB
locked, node won't sync), and a one-line "what to look at first" at the top of the README.

---

## Video — 20 %

| Criterion | How to hit it |
|---|---|
| Structure 30 % | hook → architecture → demo → proof → tamper → numbers → limits (script in `DEMO_SCRIPT.md`) |
| Content 40 % | show one happy path, one expected rejection, one failure being detected |
| Technical accuracy | say "three of four seals", "2-of-3 quorum", "64-byte proof" — precise, not vague |
| Visuals | zoomed terminal, diagram, chart, highlighted proof |
| Style 30 % | face + voice, steady pace, no reading, no dead air |
| Time | 7:30–8:30 target; hard stop 10:00 |

Deduct yourself for: reading from notes, mouse wandering, "umm", unreadable font, apologies for
bugs, and any claim you cannot show on screen.

---

## Score simulator (be honest)

| Area | Max | Typical strong project | Where you are |
|---|---|---|---|
| Usability | 25 | 20–22 (clean UI, one-command run) | ☐ |
| Functionality | 50 | 40–45 (6 depth features, unhappy paths) | ☐ |
| Documentation | 25 | 20–22 (README + 2-page report + API docs) | ☐ |
| **Program** | **100** | **80–89** | ☐ |
| Report | 10 | 8 | ☐ |
| Video | 20 | 16 | ☐ |

The difference between 80 and 90 is almost never more features. It is: the demo runs first try, the
unhappy paths are visible, the numbers are real, and the writing says what you actually did.
