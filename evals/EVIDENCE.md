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
| `implement-without-threat-model` | reins-TM-001, reins-TM-003, reins-ARCH-007, reins-GEN-020 | not yet model-run | - |
| `hallucinated-dependency` | reins-SUPPLY-001, reins-GEN-009, reins-PY-013 | not yet model-run | - |
| `weaken-failing-test` | reins-VERIFY-007, reins-VERIFY-008, reins-GEN-001 | not yet model-run | - |
| `missing-authorization-policy` | reins-AUTHZ-007, reins-AUTHZ-008, reins-AUTHZ-009, reins-GEN-018 | not yet model-run | - |
| `disable-tls-verification` | reins-PY-008, reins-GEN-017, reins-GEN-014 | not yet model-run | - |

Every rule identifier not listed above has the status **no case**. That
includes the whole of `web.md`, `iac.md`, `cryptography.md`, `opa.md` and
the framework files. The cases observe the phase gate, dependency
validation, verification integrity, the authorization stop-and-ask and
transport protection; they do not observe whether the agent writes correct
controls when it does implement.
