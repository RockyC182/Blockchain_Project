"""
traceledger.contracts.escrow
============================
Element: L3.5 - payment escrow and dispute

WHY
---
A supply-chain ledger that cannot move money is a log. Escrow closes the loop:
payment is released by the same signed evidence that proves delivery, so the
incentive to falsify temperature data disappears (you would be falsifying
against your own payment).

STATE MACHINE
-------------
    (none) --ESCROW_LOCK--> LOCKED
    LOCKED --ESCROW_RELEASE--> RELEASED      clean delivery + geofence
    LOCKED --ESCROW_REFUND--> REFUNDED       deadline passed, no delivery
    LOCKED --DISPUTE_OPEN--> DISPUTED
    DISPUTED --ESCROW_SPLIT--> SETTLED       arbitrator decision
    DISPUTED --ESCROW_REFUND--> REFUNDED     arbitrator rules for payer

CONDITIONS FOR RELEASE (all must hold)
--------------------------------------
    1. DELIVERY_CONFIRM event from the recipient (CLINIC role)
    2. quality verdict == CLEAN (no excursion, no data gap)
    3. delivery location within 500 m of the agreed destination
    4. block_time_ms <= delivery_deadline_ms + grace

IMPLEMENTATION STEPS
--------------------
1. ESCROW_LOCK: debit payer balance, credit "escrow:<policy_id>"; store
   {asset_id, payer, payee, amount_cents, deadline_ms, destination, released}.
2. on delivery: evaluate the four conditions; on success release exactly once.
   Guard with the `released` boolean - the second call fails
   ESCROW_ALREADY_RELEASED, which is a test.
3. Refund: only after deadline, only by the payer, only from LOCKED.
4. Dispute: any party may open within 7 days; freezes release; arbitrator
   submits SPLIT with bps summing to 10 000 (validate!).
5. Fees: flat fee_cents per escrow operation, credited to the proposer's
   balance or burned. Pick one and state it in the report.
6. Emit one event per transition, with amount and counterparty, so the audit
   trail is complete without reading storage.

EXAMPLE
-------
    lock:    {"asset_id": "...", "amount_cents": 1250000, "to": "did:sc:biogen.hk",
              "deadline_ms": 1795600000000}
    release: {"conditions": {"delivery": true, "quality": "CLEAN",
                             "geofence_m": 37}}
    blocked: {"error": {"code": "ESCROW_BLOCKED",
                        "reason": "EXCURSION", "amount_cents": 1250000}}

PITFALLS
--------
* Releasing twice is the classic bug; every path must check `released`.
* Splits must sum to exactly 10 000 bps, and integer division must not lose
  cents: pay the remainder to the producer and assert the sum.
* An escrow must be per asset, not per payer; otherwise two shipments share a
  balance and reconciliation becomes impossible.
* Do not allow a dispute to freeze funds forever - add an arbitration deadline.

ACCEPTANCE TESTS
----------------
- tests/test_escrow.py::test_release_once
- tests/test_escrow.py::test_release_blocked_by_excursion
- tests/test_escrow.py::test_refund_after_deadline_only
- tests/test_escrow.py::test_split_sums_to_total
- tests/test_escrow.py::test_dispute_freezes_release
- tests/test_escrow.py::test_geofence_tolerance
"""
