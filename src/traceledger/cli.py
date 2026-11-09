"""
traceledger.cli
===============
Element: L6.4 - command line interface

WHY
---
The CLI is the reproducibility story: every demo step is one command, and the
marker can follow along without clicking. If a step only exists in the UI, it is
not reproducible.

COMMAND TREE
------------
    traceledger init --config config/node.toml
    traceledger node start --config ... [--port N]
    traceledger wallet new --did did:sc:biogen.hk
    traceledger tx submit --file fixtures/asset_create.json
    traceledger asset show VAC-PFZ-2026-L04-0091
    traceledger asset verify VAC-PFZ-2026-L04-0091
    traceledger chain info
    traceledger chain verify [--deep]
    traceledger demo seed --scenario pharma --seed 42
    traceledger demo tamper --asset VAC-... [--restore]
    traceledger certificate export --asset ... --out cert.json
    traceledger erp import --file batches.csv --owner did:...

IMPLEMENTATION STEPS
--------------------
1. Use argparse (stdlib) or typer (nicer help). Typer is one small dependency;
   argparse keeps the install minimal. Choose argparse if in doubt.
2. Every command prints human-readable output by default and `--json` for
   scripting. Never mix logs into stdout when --json is set (logs to stderr).
3. Exit codes: 0 ok, 1 validation/business error, 2 usage/config error,
   3 verification failure. Scripts and CI depend on these.
4. `demo seed` must be idempotent: if the DB already has assets, ask for
   --force or skip with a message.
5. `demo tamper` backs up the DB first and always offers --restore; never leave
   the demo database broken.
6. Colours only when stdout.isatty(); respect NO_COLOR.

EXAMPLE
-------
    $ traceledger tx submit --file fixtures/asset_create.json
    tx_id sha256:414fe069...  status pending  block ~1285
    $ traceledger asset verify VAC-PFZ-2026-L04-0091
    ✓ hash_chain  ✓ signatures (41)  ✓ custody  ✓ documents  ✓ merkle
    authentic: yes   quality: QUARANTINED

PITFALLS
--------
* Do not import api.app from the CLI (it starts a server).
* Do not print tracebacks for expected business errors; print the code, the
  message, and the exit code.
* Reading a key file silently from CWD is a footgun; require --keystore.
"""
