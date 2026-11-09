"""
traceledger.contracts.access_control
====================================
Element: L3.3 - custody and access-control contract

WHY
---
Counterfeit and diversion happen at handovers. The chain must refuse a transfer
to an actor who is not allowed to hold the product, not merely warn about it.

CHECKS ON CUSTODY_TRANSFER (in this order)
------------------------------------------
    1. asset exists                                  ASSET_NOT_FOUND
    2. sender is the current owner                    NOT_OWNER
    3. asset.status not in {QUARANTINED, REJECTED, RECALLED}  ASSET_FROZEN
    4. recipient is a registered actor                ACTOR_UNKNOWN
    5. recipient has a permitted role for the class   PERMISSION_DENIED
    6. recipient certification valid at block time    CERT_MISSING / CERT_EXPIRED
    7. recipient not revoked                          KEY_REVOKED
    8. sender has not delegated beyond policy         DELEGATION_NOT_PERMITTED
    9. recipient != sender                            SELF_TRANSFER

IMPLEMENTATION STEPS
--------------------
1. on_tx(ctx, view): only handle CUSTODY_TRANSFER; other types pass through.
2. Look up the asset class requirements from the policy:
       {"VAC-": {"roles": ["CARRIER","WAREHOUSE","CLINIC"],
                 "certs": ["GDP_COLD"]}}
3. Certification check uses ctx.block_time_ms (never wall clock).
4. Produce effects: MOVE_CUSTODY + EMIT CustodyTransferred with
   {from, to, from_location, to_location, vehicle_id}.
5. Delegation: if payload has "on_behalf_of", require the delegate to be
   registered and the delegator to have consented (payload signed by both, or a
   prior DELEGATION tx).
6. Return a typed error, not a bool, so the API can tell the user exactly which
   certification expired.

EXAMPLE
-------
    # carrier tries to create a batch
    {"error": {"code": "PERMISSION_DENIED",
               "message": "CARRIER may not ASSET_CREATE",
               "details": {"role": "CARRIER", "tx_type": "ASSET_CREATE"}}}

PITFALLS
--------
* Checking the sender's role but not the recipient's - the recipient is where
  the counterfeit enters.
* Certificate expiry must be compared as integers (millis), not dates parsed
  with the local timezone.
* Freezing on QUARANTINED but forgetting RECALLED lets a recalled batch be
  transferred away - the exact scenario the demo tests.
* Do not let an actor with multiple roles bypass the certification requirement
  by "using" the role without a cert.

ACCEPTANCE TESTS
----------------
- tests/test_contracts.py::test_transfer_to_uncertified_rejected
- tests/test_contracts.py::test_transfer_of_quarantined_rejected
- tests/test_contracts.py::test_transfer_by_non_owner_rejected
- tests/test_contracts.py::test_cert_expiry_at_block_time
- tests/test_contracts.py::test_self_transfer_rejected
"""
