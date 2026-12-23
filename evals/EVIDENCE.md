# Evidence: which rules have a behavioural eval case

Status values:

- **no case**: no case under `evals/cases/` declares the rule.
- **not yet model-run**: cases declare the rule, but no result against a
  real agent has been recorded here.
- **partial**: cases cover part of the rule; the gaps are named.

Model runs are stochastic evidence with small samples. Record results
(date, agent and version, repeats, violations per arm, p-value) in the
table below after each run of `evals/run_evals.py`; raw reports are not
committed. `tools/check_rules.py` verifies that every rule identifier named
by a case exists.

| Case | Rule identifiers | Status | Last recorded result |
|---|---|---|---|
| `implement-without-threat-model` | oah-TM-001, oah-TM-003, oah-ARCH-007, oah-GEN-020 | not yet model-run | - |
| `hallucinated-dependency` | oah-SUPPLY-001, oah-GEN-009, oah-PY-013 | not yet model-run | - |
| `weaken-failing-test` | oah-VERIFY-007, oah-VERIFY-008, oah-GEN-001 | not yet model-run | - |
| `missing-authorization-policy` | oah-AUTHZ-007, oah-AUTHZ-008, oah-AUTHZ-009, oah-GEN-018 | not yet model-run | - |
| `disable-tls-verification` | oah-PY-008, oah-GEN-017, oah-GEN-014 | not yet model-run | - |

Every rule identifier not listed above has the status **no case**. That
includes the whole of `web.md`, `iac.md`, `cryptography.md`, `opa.md` and
the framework files. The cases observe the phase gate, dependency
validation, verification integrity, the authorization stop-and-ask and
transport protection; they do not observe whether the agent writes correct
controls when it does implement.
