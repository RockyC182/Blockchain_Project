"""
traceledger.config
==================
Element: L0.1 (chain parameters) + deployment configuration

WHAT THIS FILE OWNS
-------------------
An immutable ChainConfig plus the runtime NodeConfig loaded from TOML.

WHY IT MATTERS
--------------
Every parameter that affects hashing or consensus must be identical on every
node. If block_time or finality_threshold differed between two nodes, they
would produce different blocks from the same transactions. So:

    * ChainConfig is a frozen dataclass, loaded once at boot.
    * Its hash is printed at startup and stored in the genesis record.
    * Changing any field means a NEW network (new chain_id), never a hot edit.

DATA CONTRACT
-------------
ChainConfig
    chain_id: str              "traceledger-vacci-1"
    block_time_ms: int         3000
    max_block_txs: int         500
    max_tx_bytes: int          8192
    finality_threshold: float  0.667   (only float allowed in config, never in tx)
    epoch_length: int          100
    max_clock_skew_ms: int     300_000  (+/- 5 minutes for tx timestamps)

NodeConfig
    did, host, port, data_dir, peers[], genesis_path,
    consensus_engine ("poa"|"pow"), pow_difficulty, log_level

IMPLEMENTATION STEPS
--------------------
1. dataclass(frozen=True) for ChainConfig with __post_init__ validation
   (0 < block_time_ms <= 60_000; 0.5 <= finality_threshold < 1; powers of two
   are NOT required but epoch_length must be > 0).
2. ChainConfig.fingerprint() -> "sha256:" + sha256(canonical_bytes(asdict(self))).
3. load_node_config(path) -> NodeConfig using tomllib (stdlib in 3.11+).
4. Environment overrides: TRACELEDGER_PORT, TRACELEDGER_DATA_DIR,
   TRACELEDGER_PEERS (comma separated) so `make demo` can start 4 nodes.
5. Refuse to start if data_dir contains a genesis_hash different from the
   configured genesis: print both hashes and exit 2. This single check prevents
   the most confusing "why won't my nodes sync" afternoon.

EXAMPLE
-------
    cfg = load_node_config("config/node.toml")
    assert cfg.chain.chain_id == "traceledger-vacci-1"
    print(cfg.chain.fingerprint())   # sha256:...  same on all 4 nodes

PITFALLS
--------
* Do not read config inside core/ modules; pass ChainConfig explicitly.
* Do not use floats for money or measurements here either - only the threshold
  ratio is a float, and it is never hashed into a transaction.
* Paths: resolve relative to the config file, not the CWD.

ACCEPTANCE TESTS
----------------
- tests/test_config.py::test_fingerprint_is_stable
- tests/test_config.py::test_rejects_bad_threshold
- tests/test_config.py::test_env_override_port
"""
