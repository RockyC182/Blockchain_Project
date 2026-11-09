"""
tests/test_e2e_supplychain
==========================
The single test that proves the project is a system, not seven libraries.

SCENARIO (mirrors docs/EXAMPLES.md and the video)
-------------------------------------------------
    1. seed 6 actors and 4 validators
    2. PRODUCER creates batch VAC-PFZ-2026-L04-0091, locks escrow 1 250 000c
    3. CUSTODY_TRANSFER to CARRIER
    4. replay 288 temperature readings for leg HKG->SZX, incl. 42 min excursion
    5. SHIPMENT_ARRIVE at warehouse -> auto-quarantine
    6. DELIVERY_CONFIRM by clinic -> escrow NOT released
    7. DISPUTE_OPEN + ESCROW_SPLIT 40/60 -> balances exact
    8. RECALL_ORDER -> forward trace lists 2 clinics, 1 200 units
    9. verify_asset -> authentic=true, quality=QUARANTINED
   10. certificate -> offline verify passes
   11. tamper the DB -> verify fails at the right height
   12. restore -> verify passes again

ASSERTIONS THAT MATTER
----------------------
* final balances: producer 750 000, carrier 500 000, escrow 0
* no duplicate events after any step
* every block valid, chain.validate_chain().ok
* the whole scenario runs in < 10 s so it can be in CI

RUN
---
    pytest tests/test_e2e_supplychain.py -v
"""
