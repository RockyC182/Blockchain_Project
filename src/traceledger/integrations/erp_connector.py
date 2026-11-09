"""
traceledger.integrations.erp_connector
======================================
Element: L5.2 - idempotent CSV / ERP import

WHY
---
No partner will rewrite their ERP for your demo. Importing a CSV proves the
system fits an organisation and is one of the cheapest "completeness" wins in
the rubric.

EXPECTED COLUMNS
----------------
    batch_id,gtin,lot,quantity,unit,expiry_date,origin,owner_did

IMPLEMENTATION STEPS
--------------------
1. parse_csv(path) -> rows with a strict header check (fail on unknown columns
   rather than silently ignoring them).
2. Row idempotency key = sha256(canonical_bytes(row)). Keep a table
   `erp_imports(key PRIMARY KEY, asset_id, imported_at)`; skip rows already
   present. This makes "run the import twice" safe.
3. dry_run=True: print the tx plan (counts, sample, rejections) without
   submitting.
4. Submit in batches of 50; collect per-row results; write
   `data/import_report_<ts>.csv` with columns row, status, code, message.
5. Validate before submitting: expiry in the future, quantity > 0, GTIN format,
   owner_did registered with role PRODUCER.
6. Rollback semantics: an import is a batch of transactions, not one atomic
   unit; report partial success honestly.

EXAMPLE
-------
    $ traceledger erp import --file batches.csv --owner did:sc:biogen.hk
    250 rows: 248 created, 2 rejected
      row 17: CERT_MISSING owner has no GDP certification
      row 203: SCHEMA_INVALID expiry_date 2024-01-01 is in the past
    $ traceledger erp import --file batches.csv --owner did:sc:biogen.hk
    250 rows: 0 created, 250 skipped (already imported)

PITFALLS
--------
* Without the idempotency key, a retried import doubles your asset supply and
  makes the demo numbers nonsense.
* Do not trust CSV encoding; try utf-8-sig then latin-1, and strip BOM.
* Excel turns GTINs into floats (1.23457E+12). Read everything as str.
* Report rejected rows, do not abort the whole file on row 3.

ACCEPTANCE TESTS
----------------
- tests/test_erp.py::test_import_twice_is_idempotent
- tests/test_erp.py::test_bad_row_reported_not_fatal
- tests/test_erp.py::test_bom_and_excel_gtin
- tests/test_erp.py::test_dry_run_submits_nothing
"""
