# Engineering log

Two minutes a day. This file becomes ~60 % of the report and the raw material for
the video script. Append, never rewrite.

Template:

```
## 2026-11-14
Done:        merkle.py + inclusion proofs; fixed odd-leaf duplication.
Decided:     duplicate last node (Bitcoin-style) — see ADR note below.
Blocked:     none.
Tomorrow:    transaction validation pipeline.
Numbers:     1 000-leaf tree builds in 12 ms; proof verifies in 0.3 ms.
Surprise:    boolean/int confusion in canonical.py broke a hash; fixed with a type walk.
```

---

## 2026-11-09 — scaffold

Done: framework, architecture, ADRs, roadmap, report outline, demo script, code skeletons.
Decided: permissioned PoA; JSON policy DSL instead of EVM; SQLite; scaled integers.
Next: `canonical.py` + golden vectors (`tests/test_vectors.py`).
