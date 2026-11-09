"""
traceledger.integrations.iot_simulator
======================================
Element: L5.1 support - deterministic sensor trace replay

WHY
---
Live sensors make a demo unrepeatable and a test flaky. A CSV trace gives you
the same excursion, at the same simulated time, on every machine - and it lets
the marker reproduce your exact numbers.

TRACE FORMAT (fixtures/iot_coldchain_trace.csv)
-----------------------------------------------
    ts_offset_s,device_id,seq,temp_mc,lat,lon,humidity_pct
    0,iot:c42-a,1001,4200,22.3193,114.1694,45
    30,iot:c42-a,1002,4210,22.3210,114.1701,45
    ...
    5400,iot:c42-a,1181,9400,22.5432,114.0812,47   <- excursion begins
    7920,iot:c42-a,1301,4250,22.5400,114.0800,46   <- ends, 42 minutes later

IMPLEMENTATION STEPS
--------------------
1. load_trace(path) -> list[Reading]; validate monotonic per device, 3 devices
   per container, seq contiguous.
2. make_trace(asset_id, days=2, excursion_minutes=42, seed=42): generate a
   realistic trace around a target mean of 4.5 C with gaussian noise (seeded!),
   insert the excursion window, and add one data gap for the DATA_GAP case.
3. replay(trace, speed=100): yield readings at simulated intervals; the caller
   signs them with each device key and posts to the API.
4. Emit exactly three witnesses per tick so the quorum logic is exercised.
5. Provide --start/--end so the demo can jump to the excursion moment instead of
   waiting 45 simulated minutes.
6. Write the generated trace to fixtures/ so the demo is reproducible even if
   the generator changes.

EXAMPLE
-------
    python -m traceledger.integrations.iot_simulator \
        --trace fixtures/iot_coldchain_trace.csv --speed 200 --url localhost:8001

PITFALLS
--------
* random without a fixed seed makes the excursion minute count drift, and the
  report's "42 minutes" becomes false.
* Do not "helpfully" smooth the excursion; the point is to trigger the rule.
* Replaying faster than the block time floods the mempool; pace it or batch.
* Sequence numbers must not reset between runs, or the replay guard rejects the
  second demo - start each run from the last seq.

ACCEPTANCE TESTS
----------------
- tests/test_simulator.py::test_trace_is_deterministic_for_seed
- tests/test_simulator.py::test_excursion_duration_matches_request
- tests/test_simulator.py::test_three_witnesses_per_tick
"""
