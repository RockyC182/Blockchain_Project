# START HERE

**You do not need to understand the 7-layer framework to begin.** That document is a
specification — it is for when you are building. This page is the map.

Read this page once (10 minutes), then open **Step 1** and stop reading.

---

## 1. What you are actually building (one paragraph)

Six companies need to agree on what happened to a box of vaccines: who had it, how cold it was,
whether it was paid for. Today each company has its own database and can edit it, so they argue.

You are building **a shared notebook that nobody can secretly edit**:

- every entry is **signed** by the company that made it (like a signature on a delivery slip);
- every page is **stitched** to the previous page (change one word and the stitch breaks);
- a computer **rule book** reads the entries and acts: "42 minutes too warm → quarantine the
  batch, do not pay the carrier";
- a **website** shows the story and a **Verify** button that proves it.

That's it. The 7 layers are just the parts of that notebook.

---

## 2. The 7 layers → 3 questions

Forget the layer names. Ask three questions:

| Question | What implements it | Layers |
|---|---|---|
| **Who is allowed to say this?** | keys, signatures, roles, certificates | L0 + part of L1 |
| **What happened, in what order?** | transactions, blocks, Merkle tree, consensus | L1 + L2 |
| **What does it mean, and can I see it?** | asset rules, policies, escrow, API, dashboard | L3 + L4 + L5 + L6 |

If you ever feel lost, ask: "which of the three questions does this file answer?" The folder map
below tells you.

---

## 3. Folder map — what each folder is for

> Rule of thumb: **`src/` is the product, `docs/` is the thinking, everything else is support.**

| Folder | In plain English | Look at this first | You touch it in |
|---|---|---|---|
| `docs/` | The instructions, plans, report and video script. Reading, not coding. | `START_HERE.md` (this), then `FRAMEWORK.md` §3 only | always |
| `src/traceledger/core/` | **The notebook itself.** Hashing, signatures, blocks, the chain, storage, the rules for accepting a block. | `canonical.py` → `merkle.py` → `chain.py` | Steps 1–4 |
| `src/traceledger/identity/` | **Who is who.** Company IDs, keys, roles, certificates. | `did.py` | Step 2 |
| `src/traceledger/domain/` | **Vaccine knowledge.** What a batch is, which events exist, journey, recall, document hashes. | `asset.py` | Step 5 |
| `src/traceledger/contracts/` | **The rule book.** Cold-chain rules, JSON policy, escrow payments. | `policies.py`, `quality_gate.py` | Step 6 |
| `src/traceledger/integrations/` | **The outside world.** Fake thermometer data, ERP CSV import, file storage. | `oracle.py` | Step 9 |
| `src/traceledger/api/` | **The front door.** HTTP endpoints the website and CLI call. | `app.py` | Step 7 |
| `src/traceledger/audit/` | **The inspector.** Re-checks everything and exports a proof certificate. | `verifier.py` | Step 9 |
| `web/` | **The screen.** Three pages: overview, batch passport, explorer. | `index.html` | Step 8 |
| `tests/` | **Your safety net.** Each file lists the cases to test. | `test_vectors.py` (golden hashes) | every step |
| `scripts/` | **Demo helpers.** Seed data, run 4 nodes, tamper demo, offline verifier. | `seed_demo_data.py` | Steps 4, 7, 10 |
| `config/` | Genesis file and node settings (ports, peers, block time). | `genesis.example.json` | Step 4 |
| `policies/` | The actual business rules as JSON — edit this, not code, to change a threshold. | `coldchain-pharma-v1.json` | Step 6 |
| `bench/` | Measures speed so the report has real numbers. | `benchmark_consensus.py` | Step 10 |
| `fixtures/` | Frozen sample inputs and expected hashes. | `README.md` | Steps 1, 9 |
| `data/` | Runtime junk: databases, keys, uploads. **Never commit.** | — | never edit by hand |

### The only 5 files that really matter at the start

1. `src/traceledger/core/canonical.py` — how bytes are turned into a fingerprint
2. `src/traceledger/core/merkle.py` — how one entry is proven without showing the whole page
3. `src/traceledger/core/chain.py` — how a page is accepted
4. `src/traceledger/domain/asset.py` — what a batch is allowed to do
5. `web/index.html` — what the marker sees

Everything else is plumbing around those five.

---

## 4. The build map — do these in order

Each step ends with a **command you can run** and a **proof that it works**. If the proof fails,
you are not allowed to move on. That rule is what keeps a 4-week project from collapsing.

```
WEEK 1  the notebook works        WEEK 2  the network agrees
  1 hash + sign                     4 mempool + PoA
  2 merkle proofs                   5 batch lifecycle
  3 blocks + state                  6 policy + escrow
        │                                 │
        ▼                                 ▼
WEEK 3  people can use it         WEEK 4  prove it
  7 REST API                        10 tests + benchmark
  8 dashboard + verify              11 report + video + zip
  9 sensors + certificate
```

### Step 1 — Make a fingerprint and a signature (1–2 days)

**Build:** `core/canonical.py`, `core/crypto.py`.
**Why:** everything later is "hash this" and "sign that". Get it exactly right once.
**Do:** turn a dict into stable bytes → SHA-256 → sign with Ed25519 → verify.
**Proof:**
```bash
pytest tests/test_canonical.py tests/test_crypto.py tests/test_vectors.py -q
```
**You are done when** `canonical_bytes({"b":1,"a":"café"})` equals
`b'{"a":"caf\xc3\xa9","b":1}'` and your four golden tx ids match.

### Step 2 — Prove one entry without the whole page (1 day)

**Build:** `core/merkle.py`.
**Why:** this is the "wow" of the project — a 64-byte proof.
**Proof:** every index of trees sized 1…257 verifies; one flipped bit fails.
**Done when** `tree.root.hex()` starts with `d0048b71`.

### Step 3 — Blocks, state, storage (2 days)

**Build:** `transaction.py`, `block.py`, `state.py`, `storage.py`.
**Why:** a transaction goes in, a new state comes out, a block seals it.
**Proof:** build 3 blocks, restart the process, `validate_chain()` is still true.
**Done when** the golden block hash `8157b044…` matches.

### Step 4 — Four nodes agree (2 days)

**Build:** `mempool.py`, `consensus.py`, `chain.py` + `config/genesis.example.json`.
**Why:** this is the "blockchain" part: 3 of 4 validators must sign a block.
**Proof:**
```bash
python scripts/run_network.py --nodes 4
traceledger chain info      # all four report the same height and state root
```
**Done when** killing one node does not stop new blocks.

### Step 5 — Teach it what a vaccine batch is (2 days)

**Build:** `domain/asset.py`, `domain/events.py`, `domain/provenance.py`.
**Why:** this is what makes it a *supply chain* project and not a generic chain.
**Proof:** every arrow in the lifecycle diagram has a test; every illegal move is rejected.
**Done when** a recalled batch cannot be transferred — test proves it.

### Step 6 — The rule book (2 days)

**Build:** `contracts/policies.py`, `quality_gate.py`, `access_control.py`, `escrow.py`.
**Why:** the chain should *act* (quarantine, block payment), not just record.
**Proof:** 42-minute excursion → `QUARANTINED`; escrow stays locked.
**Done when** editing `policies/coldchain-pharma-v1.json` changes behaviour with no code change.

### Step 7 — A front door (1–2 days)

**Build:** `api/app.py` + the route files.
**Why:** the website and CLI both need one stable way in.
**Proof:**
```bash
curl localhost:8001/api/v1/assets/VAC-PFZ-2026-L04-0091
curl localhost:8001/api/v1/assets/VAC-PFZ-2026-L04-0091/verify
```
**Done when** you can demo the whole story with `curl` alone.

### Step 8 — The screen (3 days — do not skip)

**Build:** `web/index.html`, `app.js`, `styles.css`.
**Why:** usability is 25% of the coding mark, and it is what the video shows.
**Proof:** a friend who has never seen the project answers "did this batch stay cold?" in under
30 seconds.
**Done when** the Verify button shows 7 green checks, and the Tamper Lab turns one red.

### Step 9 — Sensors and the certificate (2 days)

**Build:** `integrations/oracle.py`, `integrations/iot_simulator.py`, `audit/certificate.py`.
**Why:** data has to come from somewhere, and someone outside must be able to check it.
**Proof:**
```bash
python scripts/verify_certificate.py cert.json    # with the node STOPPED
```
**Done when** the certificate verifies offline and a replayed sensor reading is rejected.

### Step 10 — Numbers (1–2 days)

**Build:** run and record the benchmark.
**Why:** the report needs measurements, not adjectives.
**Proof:** `make bench` writes a CSV with PoA vs PoW throughput and finality.
**Done when** the report table has real numbers with units.

### Step 11 — Report, video, zip (3 days)

**Use:** `docs/REPORT_OUTLINE.md`, `docs/DEMO_SCRIPT.md`.
**Proof:** 2-page PDF, 5–10 min mp4 with your face and voice, zip with no `data/` or keys.
**Done when** `make demo` works on a machine that is not yours.

---

## 5. What you can safely ignore for now

| Ignore | Until |
|---|---|
| `docs/FRAMEWORK.md` §4 onward | Step 5 |
| `docs/DESIGN_DECISIONS.md`, `ARCHITECTURE.md` | Step 4 (and again when writing the report) |
| `bench/`, `scripts/partition_demo.py` | Step 10 |
| `audit/certificate.py`, `integrations/erp_connector.py` | Step 9 / if time is short, skip ERP |
| `docs/RUBRIC_MAPPING.md` | the day before submission, as a checklist |
| everything in `tests/` except the current step's file | always |

**Do not** read all of `src/` before starting. It is 47 files of specifications. Open the one file
for the current step and nothing else.

---

## 6. Daily routine (works even on a bad day)

1. Open `docs/ROADMAP.md`, find today's step.
2. Open **one** source file. Read its docstring top to bottom (5 min).
3. Write the smallest function that makes the first test pass.
4. Run `pytest tests/test_<that module>.py -q`.
5. Append 4 lines to `docs/NOTES.md`: done / decided / blocked / tomorrow.

Two hours a day for 26 days is enough. Ten hours on the last day is not.

---

## 7. Glossary — 10 words, one line each

| Word | Meaning here |
|---|---|
| **hash** | a fingerprint of data; change one character and it changes completely |
| **signature** | proof that a specific key approved specific bytes |
| **transaction** | one signed statement: "I transferred this batch to X" |
| **block** | a page holding many transactions plus a fingerprint of the previous page |
| **Merkle proof** | a short receipt proving one transaction is on a page, without the page |
| **state** | the current summary: who owns what right now |
| **consensus** | how the 4 nodes agree on the next page (here: 3 of 4 signatures) |
| **mempool** | the waiting room for transactions not yet in a page |
| **DID** | a company's permanent ID, e.g. `did:sc:coldmove.hk` |
| **policy** | a JSON rule: "if temperature > 8 °C then flag this batch" |

---

## 8. If you are behind schedule (decide now, not at 2 a.m.)

Cut in this order, and keep the rest:

1. ERP import (Step 9) — nice, not needed.
2. PoW benchmark (Step 10) — keep only if you have a spare day.
3. Certificate PDF export — keep the JSON verifier.
4. Recall view in the UI — keep the API endpoint.

**Never cut:** Merkle proofs, 3-of-4 consensus, the quarantine rule, the Verify button, the Tamper
Lab, tests, README. Those are the project.

---

## 9. Your first 30 minutes, literally

```bash
cd traceledger
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# then, in your editor, open ONLY this file:
#   src/traceledger/core/canonical.py
# and write the four functions its docstring describes.
```

Then run:
```bash
pytest tests/test_canonical.py -q
```

That is Step 1. Everything else can wait.

---

Next: open `src/traceledger/core/canonical.py`, or the visual map at
`docs/figures/build_map.png`.
