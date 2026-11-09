"""
traceledger.contracts.policies
==============================
Element: L3.2 - JSON policy DSL (parse, validate, evaluate)

WHY A DSL
---------
Thresholds, roles and release conditions vary by customer, product and
jurisdiction. Encoding them as data means a new rule is a JSON file, not a
redeploy - and the rules are auditable by a non-programmer.

NEVER USE eval() OR exec() ON POLICY CONTENT. A grader may submit a malicious
policy; the interpreter must reject anything outside the grammar.

GRAMMAR
-------
policy   := {id, version, applies_to, rules[]}
applies_to := {gtin_prefix?: str, asset_class?: "COLD_CHAIN"}
rule     := {id, when: Cond, then: Effect[]}
Cond     := {all: Cond[]} | {any: Cond[]} | {not: Cond}
          | {event: str} | {field: str, op: Op, value: Scalar}
          | {asset_flag: str, equals: bool}
Op       := eq | ne | gt | gte | lt | lte | in | between | exists
Scalar   := str | int | bool

EXAMPLE POLICY
--------------
{"id": "coldchain-pharma-v1", "version": 3,
 "rules": [
   {"id": "excursion-flag",
    "when": {"all": [{"event": "TEMPERATURE_REPORT"},
                     {"field": "temp_mc", "op": "gt", "value": 8000}]},
    "then": [{"action": "SET_ASSET_FLAG", "flag": "EXCURSION"}]},
   {"id": "auto-quarantine",
    "when": {"all": [{"event": "SHIPMENT_ARRIVE"},
                     {"asset_flag": "EXCURSION", "equals": true}]},
    "then": [{"action": "SET_STATUS", "status": "QUARANTINED"}]}]}

IMPLEMENTATION STEPS
--------------------
1. parse(raw: dict) -> Policy; validate with an explicit whitelist of node
   kinds, action names, operators; max depth 8, max rules 64, max effects 16.
2. compile(policy) -> list[CompiledRule] where Cond becomes a small closure or a
   node tree; compile once at load, not per transaction.
3. evaluate(cond, ctx, view) -> bool, short-circuiting `all`/`any` (important
   for gas determinism - document the evaluation order).
4. Resolve field references against a whitelist: ctx fields (event, asset_id,
   sender, recipient) and asset fields (status, flags, temp_max_mc, ...).
   Unknown field -> PolicyError at LOAD time, not at runtime.
5. Versioning: state.contracts[id].version must be >= the policy's minimum; a
   rule set change is a governance tx effective next epoch.
6. Explain mode: evaluate(reason=True) returns the matched subtree, for the
   "why did this quarantine?" panel.

EXAMPLE
-------
    pol = parse(json.load(open("policies/coldchain-pharma-v1.json")))
    rules = compile(pol)
    assert evaluate(rules[0].when, ctx, view) is True
    assert explain(rules[0].when, ctx, view)["field"] == "temp_mc"

PITFALLS
--------
* Recursive descent on attacker-supplied nesting: enforce depth before
  evaluating, not while.
* `{"not": {"all": []}}` is vacuously true; define empty all/any explicitly and
  test it.
* Comparing str to int: coerce only at load time, after type validation.
* JSON booleans are true/false, Python is True/False - normalise on load.

ACCEPTANCE TESTS
----------------
- tests/test_policies.py::test_every_operator
- tests/test_policies.py::test_unknown_action_rejected_at_load
- tests/test_policies.py::test_depth_limit
- tests/test_policies.py::test_empty_all_and_any_semantics
- tests/test_policies.py::test_explain_matches_evaluation
- tests/test_policies.py::test_malicious_policy_never_executed
"""
