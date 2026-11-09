# data/

Runtime state. Gitignored except this file and `.gitkeep`.

| Path | Contents |
|---|---|
| `data/node1/chain.db` | SQLite ledger for node 1 (WAL files alongside) |
| `data/keys/<did>.json` | Ed25519 keystores, mode 0600 — **never commit** |
| `data/docs/<sha256>` | content-addressed off-chain documents |
| `data/readings/` | raw IoT readings kept for audit |
| `data/backup/` | Tamper Lab backups |

Rebuild everything with `make demo`. To start clean: `make reset`.
