"""
traceledger.integrations.oracle
===============================
Element: L5.1 - IoT oracle ingestion

THE ORACLE PROBLEM, IN ONE PARAGRAPH
------------------------------------
A signature proves who said it, not that it is true. A corrupted thermometer
with a valid key still lies. You cannot eliminate this; you can make it
expensive and detectable: multiple independent sensors, monotonic sequence
numbers, physical plausibility bounds, and a human audit trail when they
disagree. Say this in the report - it is the strongest "critical evaluation"
sentence you can write.

INGESTION PIPELINE
------------------
    reading (device-signed)
      -> signature valid?           SIGNATURE_INVALID
      -> device registered?         DEVICE_UNKNOWN
      -> seq > last_seq?            ORACLE_REPLAY
      -> timestamp within +/-2 min? ORACLE_STALE
      -> value in -80..60 C?        ORACLE_IMPLAUSIBLE
      -> location jump sane?        ORACLE_IMPLAUSIBLE
      -> 2-of-3 within 0.5 C?       ORACLE_DISAGREEMENT
      -> emit TEMPERATURE_REPORT with all witness signatures

DATA CONTRACT
-------------
Reading
    {"asset_id", "device_id", "seq": int, "ts_ms": int, "temp_mc": int,
     "lat": float, "lon": float, "humidity_pct": int, "sig": "base64url:..."}

Aggregate submitted on-chain
    {"device_id", "seq", "temp_mc",        # median of the agreeing witnesses
     "lat", "lon", "witnesses": [{"device_id","temp_mc","sig"}...]}

IMPLEMENTATION STEPS
--------------------
1. register_device(did, pubkey, carrier_did, container_id, ttl) - a device is
   owned by a carrier and bound to a container; rotate keys like actors.
2. verify_reading(): signature over canonical_bytes of the reading WITHOUT sig;
   device did resolves; seq strictly greater than state.oracle[device].last_seq;
   ts within +/-2 min of server time; ranges; speed = distance / dt below
   1000 km/h (haversine).
3. aggregate(witnesses): group by seq and asset; require >= 2 agreeing within
   500 mc; take the median; if none agree, reject and alert.
4. submit(): build the TEMPERATURE_REPORT tx from the MEDIAN, include all
   witness signatures, sign with the carrier key (or the gateway key).
5. Store last_seq only after the tx is accepted; otherwise a failed submission
   lets an attacker replay.
6. Rate limit per device (e.g. 10/min) and per container (1/s).
7. Keep the raw reading in data/readings/<asset>/<seq>.json for audit; only the
   aggregate goes on-chain.

EXAMPLE
-------
    readings = [{"device_id": "iot:c42-a", "seq": 1043, "temp_mc": 9400, ...},
                {"device_id": "iot:c42-b", "seq": 1043, "temp_mc": 9450, ...},
                {"device_id": "iot:c42-c", "seq": 1043, "temp_mc": 9380, ...}]
    agg = aggregate(readings)        # temp_mc = 9400 (median)
    oracle.submit(agg)               # -> TEMPERATURE_REPORT tx

PITFALLS
--------
* Replay: without a monotonic seq, an attacker re-sends yesterday's cold
  reading forever. This is the single most important check.
* Trusting client-supplied timestamps: clamp to server time and flag drift.
* Using the mean instead of the median lets one extreme value move the result.
* A device key on a public repo = anyone can forge readings. Keep keys out of
  git; the simulator must generate them at runtime.
* Do not accept readings for an asset the carrier does not currently hold.

ACCEPTANCE TESTS
----------------
- tests/test_oracle.py::test_replay_rejected
- tests/test_oracle.py::test_two_of_three_quorum
- tests/test_oracle.py::test_disagreement_rejected
- tests/test_oracle.py::test_implausible_temperature
- tests/test_oracle.py::test_unregistered_device
- tests/test_oracle.py::test_failed_submission_does_not_advance_seq
"""
