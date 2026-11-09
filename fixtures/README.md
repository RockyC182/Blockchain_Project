# fixtures/

Deterministic inputs used by tests and the demo. Commit **inputs and expected
outputs**, never keys or databases.

| File | Produced by | Used by |
|---|---|---|
| `asset_create.json` | `scripts/make_fixtures.py` | `test_transaction`, demo step 1 |
| `custody_transfer.json` | `scripts/make_fixtures.py` | demo step 3 |
| `carrier_creates_asset.json` | `scripts/make_fixtures.py` | permission-denied demo |
| `iot_coldchain_trace.csv` | `iot_simulator --seed 42` | `test_oracle`, demo step 4 |
| `cert_golden.json` | `certificate export` | `test_certificate` |

Rules:

1. Every fixture is reproducible from a seed; the generator is committed.
2. Timestamps are fixed constants, not `now()`.
3. Signatures are produced with the deterministic test key
   (`seed = b"\x01" * 32`), which is **public by design** and must never be used
   outside tests. Add a comment in the fixture noting this.
4. If you change a fixture, regenerate the golden hashes in
   `docs/EXAMPLES.md` and `tests/test_vectors.py` in the same commit.
