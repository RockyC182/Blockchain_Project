"""
scripts/tamper_demo
===================
Element: L1.6 / L6.2 - the 30-second "wow"

WHAT IT DOES
------------
1. Backs up the SQLite file (checkpoint WAL first).
2. Updates one events.payload_json row: temp_mc 9400 -> 4200.
3. Calls /assets/{id}/verify and prints the failing check, height and hashes.
4. Restores the backup and verifies again (green).

USAGE
-----
    python scripts/tamper_demo.py --db data/node1/chain.db \
        --asset VAC-PFZ-2026-L04-0091 --event-seq 3 [--no-restore]

IMPLEMENTATION STEPS
--------------------
1. sqlite3.connect(db); PRAGMA wal_checkpoint(TRUNCATE) before copying.
2. shutil.copy2 to data/backup/chain.db.bak-<ts>; record the path and print it.
3. UPDATE events SET payload_json=? WHERE asset_id=? AND event_seq=?
   Print rows affected; abort if 0.
4. Call the verifier in-process (not HTTP) so it works even if the API is down.
5. Print a diff-style comparison: expected leaf vs computed leaf.
6. Restore in a finally block unless --no-restore; verify again and print PASS.

PITFALLS
--------
* WAL: copying only the .db file loses the most recent commits. Checkpoint first.
* Do not tamper with data/node1 while the node is writing; stop it or use a copy.
* Always restore, even on exception - a broken demo DB at 2 a.m. is avoidable.
"""
