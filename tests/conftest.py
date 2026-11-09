"""
tests/conftest
==============
Shared fixtures. Comments only for now - implement alongside the modules.

FIXTURES TO PROVIDE
-------------------
    cfg                 ChainConfig with fast block_time (100 ms) for tests
    tmp_repo            Repository on a temp file, schema created
    genesis             dict from config/genesis.example.json
    keypair, did        deterministic test key (seed = b"\x01"*32)
    make_actor(roles, certs)      helper that registers an actor in state
    make_tx(type, **overrides)    signs a valid tx, auto-increments nonce
    state               empty State with genesis allocations
    chain               Chain wired to tmp_repo and a 4-validator PoA engine
    client              FastAPI TestClient with the app on a temp DB
    seeded              client + 12 assets + 36 transfers (session scope)
    pharma_policy       parsed coldchain-pharma-v1 policy
    readings_42min      the excursion fixture from docs/EXAMPLES.md

RULES
-----
* Every test gets a fresh temp directory; never write to data/.
* Freeze time by passing now_ms explicitly; never sleep in tests.
* Deterministic keys only; never generate random keys in a test that asserts
  a hash.
* Clean up the FastAPI lifespan (client context manager) or tests will leak
  background timers and hang at exit.

EXAMPLE
-------
    @pytest.fixture
    def make_tx(state, keypair):
        def _make(tx_type="CUSTODY_TRANSFER", **kw):
            body = {...}
            return Transaction(**body).sign(keypair)
        return _make
"""
