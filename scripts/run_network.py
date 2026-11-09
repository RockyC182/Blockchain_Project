"""
scripts/run_network
===================
Start a local four-node network for the demo.

USAGE
-----
    python scripts/run_network.py --nodes 4 [--base-port 8001] [--fresh]
    # then open http://127.0.0.1:8000  (dashboard is served by node 1)

WHAT IT DOES
------------
1. Creates data/node1..N, each with its own SQLite file and keystore.
2. Writes config/node1..N.toml from config/node.toml.example, substituting the
   port, data_dir, did and peer list.
3. Starts each node as a subprocess (uvicorn) and waits for /health.
4. Prints a table: node, did, url, height, quorum.
5. Streams logs to data/logs/nodeN.log (not stdout - four interleaved logs are
   unreadable on video).
6. Ctrl-C stops all children; --fresh deletes data/node* first.

IMPLEMENTATION STEPS
--------------------
1. Use subprocess.Popen with start_new_session=True so Ctrl-C reaches the group,
   and a finally block that terminates children.
2. Health polling: 30 attempts * 200 ms; fail with the last log lines on timeout.
3. Refuse to start if the ports are in use (socket bind check) and say which.
4. --fresh must ask for confirmation unless --yes.

PITFALLS
--------
* Orphaned uvicorn processes on port 8001 are the most common demo failure.
  Print the PIDs at startup and kill the group on exit.
* Four nodes each running a background block timer on one CPU will starve each
  other; keep block_time_ms >= 300 ms for the demo.
"""
