"""
traceledger.identity
====================
Element: L0 - trust and identity

    did.py       DID syntax, DID documents, key rotation/revocation
    registry.py  actors, roles, certifications, permission matrix
    auth.py      signature challenge -> short-lived API token

Rule of thumb: if a check answers "who is this?", it lives here. If it answers
"may they do this?", it lives in registry.py (called by contracts/).
"""
