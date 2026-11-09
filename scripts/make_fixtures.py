"""
scripts/make_fixtures
=====================
Generate the deterministic JSON fixtures in fixtures/ and their golden hashes.

USAGE
-----
    python scripts/make_fixtures.py --out fixtures/

WHAT IT WRITES
--------------
    asset_create.json            signed with the test key
    custody_transfer.json
    carrier_creates_asset.json   intentionally unauthorised (demo rejection)
    temperature_reading.json
    iot_coldchain_trace.csv      288 readings, 42-minute excursion
    golden.json                  tx ids, merkle root, block hash, state root

IMPLEMENTATION STEPS
--------------------
1. TEST_KEY = b"\\x01" * 32 - public by design, tests only. Print a warning.
2. Fixed timestamps: 1795000000123 + n * 300_000. Never now().
3. Build the four transactions from docs/EXAMPLES.md §2, sign, write.
4. Compute tx ids, Merkle root, state root, block hash with the real
   implementation; write golden.json; print a diff against the constants in
   tests/test_vectors.py so drift is visible immediately.
5. --check re-generates in memory and compares with the committed files,
   exiting 1 on mismatch. Use it in CI.

PITFALLS
--------
* Do not regenerate fixtures after the report is written; the numbers in the
  report must match the committed files.
* Keys in fixtures are not secrets, but make that explicit in a comment field
  so nobody copies them into a real deployment.
"""
