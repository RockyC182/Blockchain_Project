"""
traceledger.domain.metrics
==========================
Element: L3.4 support + L6.5 - cold-chain statistics

WHY A SEPARATE MODULE
---------------------
"Did it stay cold?" involves more than min/max: excursion duration, data gaps,
mean kinetic temperature, and a per-leg breakdown. This is pure arithmetic over
readings - no state access - so it is trivially testable and reusable by the
policy engine, the API and the certificate.

DATA CONTRACT
-------------
Reading(temp_mc: int, ts_ms: int, device_id: str, seq: int)

QualitySummary
    {"asset_id", "leg", "readings", "temp_min_mc", "temp_max_mc",
     "temp_mean_mc", "excursion_minutes", "mkt_c", "data_gaps",
     "verdict", "window_ms"}

VERDICT RULES (thresholds come from the policy, not this module)
    excursion_minutes > 30            -> QUARANTINED
    10 <= excursion_minutes <= 30     -> REVIEW_REQUIRED
    data_gaps > 0                     -> DATA_GAP
    otherwise                         -> CLEAN

IMPLEMENTATION STEPS
--------------------
1. excursion_minutes(readings, low_mc=2000, high_mc=8000, max_gap_ms=90_000):
   sort by ts, walk consecutive pairs, count the overlap of [t_i, t_i+1] with
   "outside the band". Cap a single interval at max_gap_ms so a missing sensor
   does not create a 6-hour excursion; count those as data_gaps instead.
2. mean kinetic temperature (optional bonus):
       MKT = (dH/R) / -ln( mean( exp(-dH/(R*T_k)) ) )
   with dH=83 144 J/mol, R=8.314. Temperatures in Kelvin. Report in Celsius.
   Document the approximation; do not let it become a source of disagreement -
   use floats here ONLY if the result is quantised to 1 decimal before storage.
3. gap detection: expected cadence from the policy (e.g. 30 s); a gap larger
   than 3x cadence counts.
4. per_leg(readings, leg_id): filter by the leg window; the event payload
   carries leg boundaries.
5. summarise(readings, policy) -> QualitySummary; deterministic, pure.
6. Formatting helpers for the UI: fmt_temp(9400) -> "9.400 °C".

EXAMPLE
-------
    s = summarise(readings, policy)
    assert s["excursion_minutes"] == 42
    assert s["verdict"] == "QUARANTINED"

PITFALLS
--------
* Averaging temperatures in Celsius is physically wrong for MKT; convert to
  Kelvin first.
* Float printing differs across platforms - round to 1 decimal and store that.
* An out-of-order reading must not create a negative interval; sort first.
* Do not count the time before the first reading as an excursion.

ACCEPTANCE TESTS
----------------
- tests/test_metrics.py::test_excursion_42_minutes
- tests/test_metrics.py::test_gap_counted_not_excursion
- tests/test_metrics.py::test_boundary_exactly_30_minutes
- tests/test_metrics.py::test_unsorted_readings
- tests/test_metrics.py::test_mkt_reference_value
"""
