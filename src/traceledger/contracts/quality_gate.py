"""
traceledger.contracts.quality_gate
==================================
Element: L3.4 - cold-chain quality gate

WHY
---
This is the domain core: turn raw signed readings into a verdict, and act on it
without a human. It is also where "the blockchain does something a database
cannot" becomes concrete, because the verdict and the money and the recall are
all triggered by the same signed evidence.

LOGIC
-----
    on_tx(TEMPERATURE_REPORT)  -> accumulate reading, update rolling stats
    on_tx(SHIPMENT_ARRIVE)     -> summarise the leg; if EXCURSION ->
                                  SET_ASSET_FLAG EXCURSION, EMIT alert
    on_block_end               -> for assets with a closed leg:
                                  excursion > 30 min  -> QUARANTINED
                                  10-30 min           -> REVIEW_REQUIRED
                                  data_gaps > 0       -> DATA_GAP
                                  else                -> CLEAN

IMPLEMENTATION STEPS
--------------------
1. Keep per-leg accumulators in contract storage (not in the asset record) so a
   long voyage does not grow every event.
2. Use domain/metrics.summarise for the arithmetic; this contract only decides.
3. Thresholds from the policy params: {"excursion_quarantine_min": 30,
   "excursion_review_min": 10, "low_mc": 2000, "high_mc": 8000,
   "max_gap_ms": 90000}. Never hard-code them.
4. Emit QUALITY_SUMMARY as an event payload so the passport can display it
   without recomputation, and store the summary hash on the asset.
5. Escrow coupling: write a flag the escrow contract reads
   (asset.quality_verdict) rather than calling escrow directly - contracts must
   not depend on each other's internals.
6. Recompute on demand for verification: quality_gate.recompute(asset_id) must
   produce the identical summary from the raw events (this is check "h" in
   provenance.verify_asset).

EXAMPLE
-------
    {"asset_id": "VAC-PFZ-2026-L04-0091", "leg": "HKG→SZX", "readings": 288,
     "temp_max_mc": 9400, "excursion_minutes": 42,
     "verdict": "QUARANTINED", "rule_id": "excursion-flag"}

PITFALLS
--------
* Treating a missing reading as a normal reading hides data gaps; count gaps.
* Using the event timestamp instead of the reading timestamp; the sensor's
  timestamp is signed, the event time is when it reached the chain.
* Recomputing with different rounding than the original execution changes the
  verdict and breaks verification - share one function.
* Quarantine must be idempotent; arriving twice must not emit two orders.

ACCEPTANCE TESTS
----------------
- tests/test_contracts.py::test_nine_minute_excursion_no_quarantine
- tests/test_contracts.py::test_42_minute_excursion_quarantine
- tests/test_contracts.py::test_data_gap_blocks_release
- tests/test_contracts.py::test_recompute_matches_stored_summary
- tests/test_contracts.py::test_threshold_change_alters_verdict
"""
