"""
traceledger.integrations.ipfs_stub
==================================
Element: L4.4 support - IPFS-shaped document storage

WHY A STUB
----------
Running a real IPFS node adds an install step, a port, and a failure mode on
the marker's laptop. A stub with the same interface (`add`, `cat`, `exists`)
demonstrates the architecture and can be swapped for a real node by changing one
class - which is exactly the point to make in the report.

INTERFACE
---------
    add(data: bytes) -> cid            "local:<sha256>" or a real "bafy..."
    cat(cid) -> bytes
    exists(cid) -> bool
    pin(cid) -> None                   no-op locally; note the semantics

IMPLEMENTATION STEPS
--------------------
1. add(): sha256 the bytes; write to data/docs/<hex> with O_EXCL; return
   "local:<hex>". Identical bytes dedupe automatically.
2. cat(): validate the cid format first (no path traversal), then read.
3. Keep a `pins` set in data/docs/pins.json so the concept of pinning (keeping
   a file available) is visible in the UI.
4. If IPFS is available (env TRACELEDGER_IPFS=1), delegate to `ipfs add` - but
   never require it.
5. Document the trade-off: on-chain hash guarantees integrity, not availability.

EXAMPLE
-------
    cid = store.add(pdf_bytes)      # "local:9f2c..."
    assert store.cat(cid) == pdf_bytes
    assert store.exists("local:0000") is False

PITFALLS
--------
* Never build a filesystem path directly from an untrusted cid string.
* "local:" CIDs are not portable between machines; say so, and ship the files
  in the zip or regenerate them from the seed script.
"""
