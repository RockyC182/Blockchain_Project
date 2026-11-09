"""
scripts/partition_demo
======================
Element: L2.3 (reorg) + L2.1 (equivocation) - the consensus stress demo

WHAT IT SHOWS
-------------
Two groups of validators are partitioned, both sides keep producing blocks, then
the partition heals and the network converges on one chain with no duplicated
or lost events. Optionally shows equivocation evidence and validator removal.

USAGE
-----
    python scripts/partition_demo.py --nodes 4 --blocks 5 [--equivocate]

IMPLEMENTATION STEPS
--------------------
1. Start 4 in-process nodes (faster and more reproducible than 4 processes).
2. Disconnect {1,2} from {3,4} by swapping their peer lists.
3. Produce 5 blocks on each side with distinct transactions.
4. Assert two distinct tips and two distinct state roots.
5. Reconnect; let fork choice run; assert both sides converge to the same tip,
   the same state root, and the same event set (order-insensitive comparison).
6. Print the orphaned heights, the reorg depth and the number of replayed txs.
7. --equivocate: one validator signs two different blocks at one height; assert
   evidence is emitted and the validator is removed at the next epoch.

PITFALLS
--------
* Do not use real sockets; in-process mailboxes make the test deterministic.
* Events from orphaned blocks must be deleted, not just hidden.
* Assert the finalized height never decreases.
"""
