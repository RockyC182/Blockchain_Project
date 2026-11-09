"""
tests/test_architecture
=======================
Enforce the layering rules from docs/ARCHITECTURE.md §2 mechanically.

WHAT IT CHECKS
--------------
1. No module under core/ imports domain/, contracts/, api/ or identity/.
2. No module under domain/ imports api/ or contracts/ (contracts may import
   domain; domain must not import contracts - avoid the cycle).
3. api/ imports core and domain, never the reverse.
4. Only core/node.py and core/storage.py import sqlite3.
5. No module except core/canonical.py calls json.dumps for hashing; search for
   `json.dumps(` outside canonical.py and whitelist fixtures/tests.
6. No use of `eval(` or `exec(` anywhere in src/.
7. No `time.time()` in core/, contracts/, domain/ (only in api/cli).
8. Every package has __init__.py.

IMPLEMENTATION
--------------
    import ast, pathlib
    for path in pathlib.Path("src/traceledger").rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                check(path, node.module)

WHY
---
A 30-line test prevents the "core imports domain imports core" mess that makes
the codebase impossible to explain in the report.
"""
