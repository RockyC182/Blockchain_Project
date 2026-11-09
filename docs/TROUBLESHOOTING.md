# Troubleshooting

The problems you will actually hit, in the order you will hit them.

## `make demo` fails: port already in use

```bash
lsof -nP -iTCP:8001 -sTCP:LISTEN
kill <pid>
```
Cause: a previous `run_network.py` left children alive. Always stop with Ctrl-C in the same
terminal, or `pkill -f uvicorn`.

## Nodes refuse to sync

Compare the genesis fingerprint printed at startup. Different hash = different network:
`config/genesis.json` changed, or `chain_id` differs in one `config/nodeN.toml`.
Never "fix" this by deleting the check — it is protecting you.

## `STATE_ROOT_MISMATCH` on a block I just built

Almost always one of:
1. a `float` reached a payload (money/temperature) — see `core/canonical.py`;
2. iteration over a `set` or unsorted dict in execution;
3. `time.time()` called inside a contract instead of `ctx.block_time_ms`;
4. a different Python version between nodes (pin 3.12).

Bisect by re-executing the block twice in one process: if the roots differ, it is nondeterminism,
not networking.

## `database is locked`

Two writers. SQLite WAL allows one writer; make sure uvicorn runs with a single worker and that
scripts open the DB through `Repository`, not with a second connection that writes.

## Merkle proof verifies for one index but not another

Check `sibling_index = i ^ 1` and that the proof uses the **original** leaf index at every level
(`i //= 2`). The duplicated-last-leaf case is the usual culprit: at that level the sibling is the
node itself.

## Signature valid in a test, invalid in the API

The API re-canonicalizes. If the client signed `json.dumps` with spaces or unsorted keys, the bytes
differ. Always sign `canonical_bytes(body)` and send the body verbatim.

## Dashboard shows stale data after a reorg

Listen for the `reorg` WebSocket message and refetch. Keying lists by height only makes deleted
blocks linger; key by hash.

## Certificate verifies locally, fails on the marker's machine

Different `canonical_bytes` implementation (float formatting, unicode normalization) or a missing
`sha256:` prefix. The offline verifier should import `core/canonical.py`, not re-implement it.

## Tests pass alone but fail together

Shared `data/` directory or a leaked Node lifespan. Every test needs its own tmp dir and must use
`with TestClient(app) as client`.
