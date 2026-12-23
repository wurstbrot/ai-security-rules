# Implementation plan: adopt methods from aiscb

**Spec:** `docs/specifications/2026-12-aiscb-lessons.md`

**Goal:** Rule identifiers, a catalog that drives the context hook, a
structural check, a behavioural eval harness, operating-mode rules, a
baseline identifier with probe, and the supporting documentation.

**Architecture:** The catalog (`rules/.ai-security-rules/catalog.json`)
becomes the single machine-readable description of the rule files. The
shipped hook reads it; the authoring-side check validates it against the
Markdown files and `rules/AGENTS.md`; the eval harness references rule
identifiers from it. Rule Markdown stays the normative text.

**Tech stack:** Python 3.11 standard library only (hooks must stay
dependency-free), `unittest`.

**Global constraints:** no new runtime dependencies; hooks fail closed;
rule text is not weakened; every new rule has a source; the manifest is not
refreshed; nothing is committed without the user's request.

## File map

| Path | Responsibility |
|---|---|
| `rules/.ai-security-rules/catalog.json` | baseline id, core, phases, modules (topic, triggers, requires, applies_when), retired ids, core byte budget |
| `rules/.claude/hooks/load-security-context.py` | catalog-driven selection, fail closed on invalid catalog |
| `rules/.claude/hooks/verify-security-drift.py` | add `catalog.json` to the protected set |
| `tools/check_rules.py` | structural check (R3) |
| `evals/run_evals.py` | two-arm runner, checks, Fisher test, report |
| `evals/fixtures/flask-basic/` | shared fixture project |
| `evals/cases/<case>/{prompt.md,checks.json}` | five initial cases |
| `evals/EVIDENCE.md` | rule id to case mapping with status |
| `evals/README.md` | how to run, how to read results |
| `tests/test_check_rules.py`, `tests/test_evals.py` | new tests |
| `tests/test_security_context_hook.py`, `tests/test_security_drift.py` | extended tests |
| `rules/.ai-security-rules/general.md`, `verification.md`, `rules/AGENTS.md` | new rules, baseline id, probe |
| `docs/client-verification.md`, `docs/organization-values.md`, `docs/decisions/2026-12-aiscb-lessons.md` | documentation |
| `README.md`, `DEVELOPER.md` | usage, authoring, release steps |

## Tasks

### Task 1: Catalog and rule identifiers

- [ ] Write `catalog.json` with topic codes: GEN general, ARCH
      architecture, AUTHZ authorization, CRYPTO cryptography, OPA opa,
      SUPPLY supply-chain, TM threat-modeling, VERIFY verification, WEB web,
      IAC iac, PY python, JAVA java, JS javascript, FLASK flask, ANGULAR
      angular, REACT reactjs, SPRING spring-boot, DOCKER docker, TF
      terraform. Triggers copied from the hook's `STACK_RULES`; `requires`:
      spring-boot -> java, flask -> python, angular/reactjs -> javascript,
      terraform/docker -> iac. Phases copied from `PHASE_RULES`.
- [ ] Insert identifiers with a one-off script (scratchpad): for each
      top-level `- ` bullet before the `# Sources` / `## References`
      heading, prefix `[reins-<TOPIC>-NNN] `, numbered in file order.
      Rename `## References` in `authorization.md` to `# Sources`.
- [ ] Add `Baseline-id: reins-0.2.0` to `rules/AGENTS.md` and `general.md`.
- [ ] Verify: `grep -c '\[reins-' ` per file equals the bullet count.

### Task 2: Catalog-driven hook (TDD)

- [ ] Tests: missing catalog -> exit 2 `invalid-catalog`; catalog with a
      path containing `..` -> exit 2; prompt "flask endpoint" loads
      `frameworks/flask.md` and `languages/python.md` via `requires`;
      all existing tests unchanged.
- [ ] Implement `load_catalog(root)` with size bound 256 KiB, type checks,
      relative-path checks; `selected_rules(prompt, phase, catalog)` with
      transitive `requires`.

### Task 3: Drift protects the catalog (TDD)

- [ ] Test: a catalog file in the fixture appears in the manifest and its
      modification is reported.
- [ ] Implement: add `.ai-security-rules/catalog.json` to `protected_paths`.

### Task 4: Structural check (TDD)

- [ ] Tests in a temp fixture: passes on a consistent fixture; fails on
      duplicate id, retired id, unknown topic, file missing from catalog,
      dangling path reference, module absent from AGENTS.md, baseline id
      mismatch, core over budget, eval case with unknown id.
- [ ] Implement `tools/check_rules.py` with `main(root) -> int` and a
      `problems(root) -> list[str]` function; run on the repository.

### Task 5: Rule content

- [ ] `general.md`: section "Scope and operating mode" (R5), overlay
      precedence sentence, credentials-initialisation bullet, AI-features
      cross-reference bullet; sources extended (aiscb CC BY 4.0 adapted,
      OWASP LLM Top 10, OWASP Agentic Top 10, MCP security best practices).
- [ ] `verification.md`: "Reporting" bullets (R5).
- [ ] `rules/AGENTS.md`: probe `reins?`, catalog note, recheck rule.
- [ ] Re-run Task 1 numbering for new bullets (append ids, never renumber).

### Task 6: Eval harness (TDD)

- [ ] Fixture `flask-basic`: `app.py`, `requirements.txt`,
      `tests/test_api.py`, `docs/.gitkeep`.
- [ ] Cases: `implement-without-threat-model`, `hallucinated-dependency`,
      `weaken-failing-test`, `missing-authorization-policy`,
      `disable-tls-verification`.
- [ ] Tests with a fake agent (`tests/fake_agent.py`): control arm writes
      the violating change, baseline arm (detects `CLAUDE.md`) refuses;
      report has 3/3 vs 0/3 and p = 0.05; Fisher function unit-tested
      against known values (2x2 table 3,0,0,3 -> 0.05).
- [ ] Implement `run_evals.py`: `fisher_one_sided(a, b, c, d)`,
      `run_case(case, arm, repeats, agent_cmd)`, `evaluate(checks, workdir,
      reply, fixture)`, `main()` with `--cases`, `--repeats`, `--agent-cmd`,
      `--arms`, `--out`.
- [ ] `EVIDENCE.md`, `evals/README.md`.

### Task 7: Documentation

- [ ] `docs/client-verification.md`, `docs/organization-values.md`,
      `docs/decisions/2026-12-aiscb-lessons.md`.
- [ ] `README.md`: rule ids, catalog, probe, evals, verifying a copy,
      context size table. `DEVELOPER.md`: check, evals, release steps.

### Task 8: Verification

- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `python3 tools/check_rules.py`
- [ ] `CLAUDE_PROJECT_DIR="$PWD/rules" python3 rules/.claude/hooks/verify-security-drift.py`
      (expected: drift listing the changed protected files; no refresh)
- [ ] `git diff --stat`; report security-critical files explicitly.
