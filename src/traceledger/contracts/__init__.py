"""
traceledger.contracts
=====================
Element: L3 - business rules

    engine.py         deterministic execution, gas metering, effect application
    policies.py       JSON policy DSL: parse, validate, evaluate
    access_control.py custody + role/certification checks
    quality_gate.py   cold-chain verdict -> QUARANTINE / RELEASE
    escrow.py         lock / release / refund / split

Design position: no EVM. Rules are DATA (JSON), executed by a small interpreter.
This is safer than eval(), auditable, and explainable in one slide. Say so in
the report and list the limitation (no arbitrary logic).
"""
