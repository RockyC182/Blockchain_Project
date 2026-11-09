# Demo Video Script — 8 minutes (hard limit 10)

Requirements from the guide: **5–10 min**, 1024×768+, `.mp4`, **your own voice**, **your own face
shown**. Structure 30 % · content 40 % · delivery 30 %.

Record in **one take per section**, not one take total. Edit the sections together — it removes the
"oops" moments that make a demo feel unstable, and it is not cheating: the demo must be of the real
system, but you may cut dead time.

---

## Pre-flight checklist (30 min before recording)

- [ ] Fresh clone, `make install && make demo`, database reset to seed
- [ ] Four nodes running, `/health` all green, height advancing
- [ ] Dashboard open at 1440×900, browser zoom 125 %, no bookmark bar
- [ ] Fixtures staged: excursion batch, recall batch, clean batch
- [ ] Terminal font ≥ 16 pt, dark theme, no personal paths visible
- [ ] Notifications off, phone silent, screen recording at 1080p/30
- [ ] Backup clip already recorded of the full happy path (in case of live failure)
- [ ] One page of notes with the 5 numbers you will say out loud

**The five numbers to memorise:** blocks sealed, TPS, finality, proof size, tamper detection time.

---

## Timeline

| Time | Section | Screen | Purpose |
|---|---|---|---|
| 0:00–0:40 | Hook & problem | you + title slide | why this matters |
| 0:40–1:30 | What I built | architecture diagram | scope in one picture |
| 1:30–2:30 | Create & sign | CLI + JSON | identity + tx |
| 2:30–3:40 | Block & consensus | explorer, 4 nodes | PoA sealing |
| 3:40–5:00 | Cold-chain failure | dashboard | the domain story |
| 5:00–6:00 | Prove it | verify + Merkle proof | the blockchain payoff |
| 6:00–7:10 | Tamper Lab | SQLite + UI | immutability, honestly |
| 7:10–7:50 | Evaluation | table | numbers |
| 7:50–8:20 | Limits & close | you | maturity |

---

## Script

### 0:00 — Hook (face, no slides yet)

> "In 2023 a vaccine batch was recalled after a cold-chain failure. Two years later, the
> manufacturer, the carrier and the clinic still disagreed about what the temperature was. Not
> because anyone lied — because each of them kept their own database, and the owner of a database
> can edit it.
>
> I built TraceLedger: a four-node blockchain where every custody handover, every sensor reading and
> every customs clearance is signed by the party that caused it, and any outsider can verify a single
> shipment in forty milliseconds — without trusting any of them."

**On screen:** you, then cut to the dashboard with the quarantined batch visible.

> "This is the dashboard. One batch is red. By the end of this video you will know exactly why, and
> how you could prove it yourself."

### 0:40 — Architecture (diagram, full screen, cursor)

> "Seven layers, bottom-up.
> **L0** identity — every actor is a DID with an Ed25519 key, and a role with expiring certifications.
> **L1** the ledger — canonical JSON, hashed transactions, blocks, a Merkle tree, world state in SQLite.
> **L2** consensus — a mempool, and Proof of Authority: four validators, three of four seals to finalise.
> **L3** contracts — a deterministic rule engine over a JSON policy language. No EVM, deliberately.
> **L4** the domain — a batch lifecycle state machine, a typed event catalogue, provenance.
> **L5** integration — a 2-of-3 IoT oracle, and ERP import.
> **L6** the application — this dashboard, the REST API, and an offline certificate verifier.
>
> The arrow that matters is this one: a signed event goes in at the top, and a Merkle root comes out
> at the bottom, sealed by three validators."

**Tip:** point at the diagram, do not read it. Say the *why* for two layers only (L3 and L5), skip
the rest — the figure carries them.

### 1:30 — Create and sign (terminal + JSON on screen)

> "A batch is created by the manufacturer. The transaction body is canonical JSON — sorted keys, no
> floats, integers in milli-degrees — and it hashes to this transaction id: `414fe069…`. The
> signature is over the body, not over the id, which is what lets a key rotate later without
> invalidating history."

Show:
```bash
traceledger tx submit fixtures/asset_create.json
# tx_id sha256:414fe069…  status pending
```

> "Note what is *not* here: no password, no session, no server deciding who I am. The signature is
> the authorisation. The node checks the signature against the DID document at the current height,
> checks the nonce, checks the sender's role, and only then puts it in the mempool."

Cut to a rejection (this is important — show a failure that is *supposed* to happen):

```bash
traceledger tx submit fixtures/carrier_creates_asset.json
# error PERMISSION_DENIED: CARRIER may not ASSET_CREATE
```

> "A carrier cannot mint a batch. That is a rule, not a convention."

### 2:30 — Block and consensus (explorer + four terminals)

> "Every three seconds a proposer builds a block. It executes the transactions on a scratch copy of
> the state, computes the Merkle root of the transaction ids and the state root of the result, and
> sends the header to the other three validators. They re-execute — they do not trust the proposer —
> compare roots, and sign the block hash. Three of four seals and the block is final."

Show block 1284, scroll the header, highlight `merkle_root`, `state_root`, `seals: 3/4`.

> "Here is the part I want you to remember: the proposer cannot lie about the result, because the
> other validators recompute it. If the state root differs, the block is rejected and the proposer
> loses reputation."

Show one validator's log line `rejected reason=STATE_ROOT_MISMATCH`, then the healthy chain.

### 3:40 — The cold-chain failure (dashboard, main story)

> "Now the interesting part. Batch L04 leaves the manufacturer at four degrees. It is handed to
> ColdMove, and a container sensor reports every thirty seconds."

Click into the asset passport. Temperature chart with the 2–8 °C band.

> "At 14:22 the container reaches 9.4 degrees. The reading is signed by three independent sensors;
> two of three must agree within half a degree, so one faulty probe cannot poison the ledger. Each
> reading also carries a sequence number, so a replayed message is rejected."

Point at the shaded excursion region.

> "Forty-two minutes above eight degrees. The policy engine evaluates the cold-chain rules — and
> this is data, not code: the threshold lives in a JSON policy, so a customer can change it without
> a chain upgrade."

Show the rule trace panel:
```
excursion-flag        MATCH   temp_mc 9400 > 8000
auto-quarantine       MATCH   excursion 42 > 30
pay-on-clean-delivery NO MATCH
```

> "So on arrival the batch is quarantined, custody moves to the warehouse, and — look at the escrow —
> one point two five million cents stay locked. The money follows the data, automatically. That is
> the whole point of putting rules on the chain."

### 5:00 — Prove it (verify panel + certificate)

> "Anyone can verify this. Not 'trust the dashboard' — verify. I press this button and seven checks
> run: hash chain, signatures, custody continuity, sequence gaps, documents, Merkle inclusion, and a
> recomputation of the quality verdict."

Show the checks turning green, then `ok: true` and, next to it, `verdict: QUARANTINED`.

> "Be careful with these two words. *Authentic* means the record was not altered. It does **not**
> mean the batch is good — it is quarantined. A blockchain proves provenance, not quality. Confusing
> those two is the most common mistake in this space."

Open the Merkle proof panel for the 9.4 °C event.

> "Two hashes. Sixty-four bytes. This proves that *this* reading is inside a block that three
> validators signed, and the customs officer's laptop can check it with no node, no database, no
> network — the verifier is a hundred and twenty lines of Python."

Run it with the node stopped:
```bash
python scripts/verify_certificate.py cert.json
# VALID — 41 events, 41 proofs, 3 seals at height 1284
```

### 6:00 — Tamper Lab (best 30 seconds — do not rush)

> "Now the claim every blockchain project makes: it is immutable. Let me try to break it."

Show `scripts/tamper_demo.py` printing the SQL update.

> "I am going to edit the database directly — the way an insider with admin access would. I change
> 9.4 degrees to 4.2, to hide the excursion."

Run verify.

> "Detected. Not 'somewhere in the database' — at height 1284, on this transaction. Because the
> transaction id is the hash of the body, changing the body changes the leaf, and the Merkle root no
> longer matches the header."

Show the block explorer highlighting the mismatch, then the restore.

> "And if I instead submit the forged event as a *new* transaction, the other three nodes reject it —
> their state root after execution will not match the proposer's. One dishonest node cannot rewrite
> history; it needs a majority, and a majority of known, identifiable organisations is exactly what a
> consortium is designed to prevent."

### 7:10 — Evaluation (table on screen)

> "Numbers, not adjectives. On one laptop, four validators: about six hundred transactions per
> second, nine hundred milliseconds to finality. A Proof-of-Work baseline at difficulty four manages
> twelve per second and about twenty-four seconds to finality — roughly fifty times slower. That is
> why this design is permissioned: the members are known, so we pay in trust instead of in hash power.
>
> A Merkle proof for a thousand-transaction block is four hundred and sixteen bytes and verifies in
> under a millisecond. Tamper detection is under a second. Two hundred and six tests pass, eighty-one
> percent coverage on the core. And in an informal usability test, five out of five participants
> answered 'did this batch stay cold?' in under thirty seconds."

**Say the numbers slowly.** This is the section markers replay.

### 7:50 — Limits and close (face)

> "Three honest limitations. First, the oracle problem: a valid signature proves who said it, not
> that it is true; a corrupted sensor with a valid key still lies, which is why I use three sensors
> and independent audits. Second, privacy: this is selective disclosure and redaction, not zero
> knowledge — a real deployment needs range proofs. Third, governance: admitting a validator is a
> human vote; the chain makes the decision visible and expensive to reverse, not automatic.
>
> The code, tests and a one-command demo are on GitHub. Thank you."

---

## Delivery notes

**Voice.** Slightly slower than feels natural, especially on numbers and error messages. Pause for
one beat after each number so it lands.

**Face.** Camera on for the hook, the tamper result, and the close. Picture-in-picture elsewhere,
or full-screen face at transitions. Look at the lens, not the screen.

**Hands.** Do not type live except for the two `traceledger` commands. Pre-open files, use history
(↑), never debug on camera.

**If something breaks live.** Say "let me show you the recorded run" and cut to the backup clip.
Never spend 30 seconds apologising; the rubric scores structure and content, not perfection.

**Editing.** Hard cuts between sections, 200 ms crossfade at topic changes, no music under speech,
captions on the five numbers. Export H.264 `.mp4`, 1080p, under 500 MB.

---

## Section-to-rubric map

| Section | Earns |
|---|---|
| Hook + problem | Structure 30 % — "introduction sets context and objectives" |
| Architecture | Content 40 % — "design, methodology" |
| Create/sign + rejection | Content — identity, authorisation, signature |
| Block + consensus | Content — "technical depth", consensus mechanism |
| Cold chain + escrow | Content — domain insight, completeness |
| Verify + Merkle | Content — the blockchain concept, clearly explained |
| Tamper Lab | Content — originality, honest demonstration |
| Numbers | Content — outcomes; also report consistency |
| Limits | Style/delivery — maturity, confidence |
