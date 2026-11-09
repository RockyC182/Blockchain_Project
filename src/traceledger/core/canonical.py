"""
traceledger.core.canonical
==========================
Element: L1.1 - canonical serialization and hashing
Read docs/FRAMEWORK.md -> L1.1 before writing a line.

WHY THIS FILE EXISTS
--------------------
Two nodes must hash identical bytes for identical logical data. Everything that
can go wrong here goes wrong silently and only under load or on another machine:
dict ordering, float formatting, unicode normalization, NaN.

RULE: one canonical form, one hash function, used by transactions, blocks,
state, documents and certificates. No exceptions, no local json.dumps calls
anywhere else in the codebase.

DATA CONTRACT
-------------
canonical_bytes(obj) -> bytes
    json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
               allow_nan=False).encode("utf-8")

    Accepted types: None, bool, int, str, list, dict[str, ...].
    Forbidden:       float, Decimal (convert explicitly), bytes, set, tuple.

hash_object(obj) -> str
    "sha256:" + sha256(b"TL1" + canonical_bytes(obj)).hexdigest()

Domain separation (memorise these four prefixes; they prevent cross-type
second-preimage attacks):
    0x00  merkle leaf        sha256(b"\x00" + tx_id_bytes)
    0x01  merkle internal     sha256(b"\x01" + left + right)
    0x02  state leaf          sha256(b"\x02" + canonical_bytes([path, value_hash]))
    "TL1" object hash prefix

IMPLEMENTATION STEPS
--------------------
1. normalize_text(s): unicodedata.normalize("NFC", s); reject control chars
   except \n and \t. Apply recursively to every string value.
2. validate_tree(obj, depth=0): walk the structure; raise
   NonDeterministicPayload(path, type) on float/bool-as-int/bytes/set; raise
   DepthExceeded beyond depth 32; require dict keys to be str and already NFC.
3. canonical_bytes(): validate first, then json.dumps with the flags above.
   Note: sort_keys uses code-point ordering, which is locale independent - do
   NOT use locale-aware sorting.
4. hash_object(): prefix + canonical_bytes, return "sha256:<hex>".
5. sha256_hex(b) and sha256_file(path) helpers (stream in 1 MiB chunks).
6. assert_hash(value): accept "sha256:" + 64 lowercase hex, else raise.

EXAMPLE
-------
    >>> canonical_bytes({"b": 1, "a": "caf\u00e9"})
    b'{"a":"caf\\xc3\\xa9","b":1}'
    >>> hash_object({"x": 1})[:13]
    'sha256:9f2c...'

    NonDeterministicPayload is raised for {"temp": 4.2} - use temp_mc=4200.

PITFALLS
--------
* bool is a subclass of int in Python: check bool BEFORE int, or True becomes 1.
* ensure_ascii=False is required so the same string hashes identically whether
  it contains an escaped or literal non-ASCII character.
* Do not sort dicts manually then call sort_keys=True twice - harmless but slow.
* Never use Python's hash() anywhere in consensus code (randomised per process).
* JSON does not preserve integer vs float distinction for large values; keep
  money in int cents and measurements in int milli-units.

ACCEPTANCE TESTS
----------------
- tests/test_canonical.py::test_key_order_irrelevant
- tests/test_canonical.py::test_float_rejected
- tests/test_canonical.py::test_nfc_normalization
- tests/test_canonical.py::test_golden_vectors (values in docs/EXAMPLES.md §10)
- run pytest twice with PYTHONHASHSEED=0 and =random: identical hashes
"""
