"""
scripts/seed_demo_data
======================
Element: L6.4 - deterministic demo data

WHY
---
The video and the report must show the same numbers every time. One seeded
script produces: 6 actors, 12 batches, 36 custody transfers, 3 legs each, one
recall, and exactly the excursion documented in docs/EXAMPLES.md.

USAGE
-----
    python scripts/seed_demo_data.py --seed 42 --assets 12 --url localhost:8001
    python scripts/seed_demo_data.py --reset          # wipe the demo DB first

WHAT IT CREATES
---------------
    actors      biogen.hk, coldmove.hk, hkchub.hk, customs.hk, qmc.hk, aia.hk
    batches     VAC-PFZ-2026-L04-0001..0012 (three with excursions)
    transfers   producer -> carrier -> warehouse -> clinic
    readings    288 per leg, 30 s cadence, three witnesses each
    escrows     1 250 000 cents each
    recall      batch 0091 -> 2 clinics, 1 200 units

IMPLEMENTATION STEPS
--------------------
1. random.Random(seed); never the global random module.
2. Idempotency: if VAC-PFZ-2026-L04-0001 exists, print "already seeded" and
   exit 0 unless --reset.
3. Create keys under data/keys/<did>.json if absent; reuse them so re-runs
   produce identical tx ids.
4. Submit through the HTTP API (not by writing the DB) so the seed exercises the
   real path; fall back to in-process Node if --offline.
5. Print a summary table at the end: assets, events, blocks, elapsed, and the
   three asset ids to use in the demo.
6. --reset deletes data/node*/ chain.db and data/keys, then reseeds.

PITFALLS
--------
* Do not use time.time() for timestamps; derive them from the genesis time plus
  a fixed offset per event, or the tx ids change every run.
* Submitting 10 000 events sequentially over HTTP is slow; batch 50 per request
  or use the in-process path for the bulk readings.
* If a run fails halfway, --reset must work; test it.
"""
