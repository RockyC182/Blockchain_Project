"""
traceledger.core
================
Element: L1 (ledger primitives)

Generic blockchain machinery. Nothing in this package may mention vaccines,
carriers, temperature or customs - if it does, it belongs in domain/ instead.

Public surface (fill in as you implement):
    canonical.canonical_bytes, canonical.hash_object
    crypto.PrivateKey, crypto.PublicKey, crypto.verify
    merkle.MerkleTree, merkle.verify_proof
    transaction.Transaction, transaction.validate_stateless
    block.Block, block.BlockHeader
    state.State, state.apply, state.state_root
    mempool.Mempool
    chain.Chain
    consensus.PoAEngine, consensus.PoWEngine
    storage.Repository
    node.Node
"""
