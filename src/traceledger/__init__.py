"""
TraceLedger
===========
Element: package root (see docs/FRAMEWORK.md §3)

A permissioned blockchain for cold-chain pharmaceutical provenance.

LAYER RULES (enforced by tests/test_architecture.py)
---------------------------------------------------
    api/ , cli.py          orchestration only, no business rules
      |
    services (core/node)   use-cases: submit, produce, query, verify
      |
    domain/ , contracts/   supply-chain semantics and rules
      |
    core/                  ledger primitives; knows nothing about vaccines

core/ must never import domain/, contracts/ or api/.
Only core/node.py may write to the database.

MODULE MAP
----------
    core/canonical.py    deterministic JSON + hashing (start here)
    core/crypto.py       Ed25519 keys, signatures, DIDs
    core/merkle.py       Merkle tree + inclusion proofs
    core/transaction.py  tx model + stateless validation
    core/block.py        header/body, block hash
    core/state.py        world state, apply(), state root
    core/mempool.py      ordering, nonce queues, limits
    core/chain.py        validate -> execute -> commit pipeline
    core/consensus.py    PoA engine (+ PoW baseline)
    core/storage.py      SQLite repository
    core/node.py         the orchestrator used by the API

QUICKSTART FOR THE IMPLEMENTER
------------------------------
Implement in this order, running the golden-vector test after each step:
    1. canonical.py   -> 2. crypto.py  -> 3. merkle.py
    4. transaction.py -> 5. block.py   -> 6. state.py
    7. storage.py     -> 8. chain.py   -> 9. consensus.py
   10. domain/        -> 11. contracts/ -> 12. api/ -> 13. web/

Do not build the UI before step 8; a pretty screen over a broken chain is worse
than a plain screen over a correct one.
"""
