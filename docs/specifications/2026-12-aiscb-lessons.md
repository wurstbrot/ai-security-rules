# Specification: adopt methods from the AI Secure Coding Baseline (aiscb)

Status: proposed
Approved-by:
Approved-at:
Date: 2026-12-23
Applies-to: rules/, tools/, evals/, tests/, docs/, README.md, DEVELOPER.md

## Problem

A comparison with the AI Secure Coding Baseline
(https://github.com/appsec-foundry/aiscb, CC BY 4.0) on 2026-12-22 showed
gaps in method, measurability and distribution of this ruleset:

1. Rules carry no stable identifiers, so tests, overlays and drift reports
   cannot refer to a single rule.
2. The stack-to-rule-file mapping exists three times (`rules/AGENTS.md`,
   the dictionaries in `load-security-context.py`, the manifest) with no
   check that keeps them consistent.
3. Only the hooks are tested. Whether the rules change agent behaviour is
   unmeasured.
4. The rules say nothing about working in existing code, about
   proportionality of added controls, about what counts as a user's
   consent, about reporting format, or about re-checking after context
   compaction.
5. Consuming projects cannot tell which ruleset version they run, and no
   fresh-session probe exists.
6. Organization-specific values (oauth2-proxy, OPA, BSI TR-02102,
   OSV-SCALIBR) are mixed into the portable baseline.

The maintainer deleted `agent-authority.md` on 2026-10-10. A new module for
LLM features, agents or MCP servers built by the consuming project is
therefore **not** part of this change; it is recorded as an open decision.

## Requirements

### R1 Rule identifiers

- Every top-level rule bullet in `rules/.ai-security-rules/**/*.md` starts
  with an identifier `[reins-<TOPIC>-NNN]`. `TOPIC` is the file's topic
  code from the catalog; `NNN` is a three-digit number, unique per topic.
- Rewording keeps the identifier. Splitting gives the new half a new
  identifier. Removing a rule retires its identifier permanently in the
  catalog's `retired_rule_ids` list; a retired identifier is never reused.
- Prose paragraphs, tables, numbered sub-lists and code blocks carry no
  identifier. The `Sources` section carries none.

### R2 Catalog as the single source for loading

- `rules/.ai-security-rules/catalog.json` lists the baseline identifier,
  the always-loaded core file, the phase-to-file lists, every module with
  its topic code, trigger terms, `applies_when` text and `requires`
  dependencies, and the retired identifiers.
- `load-security-context.py` reads phase lists, triggers and `requires`
  from the catalog instead of hard-coded dictionaries. It validates the
  catalog (size bound, schema, relative paths) and fails closed with
  `invalid-catalog` when the file is missing or malformed. Selected
  modules pull their `requires` transitively with a visited set.
- The catalog is a protected file: the drift manifest covers it.
- The existing hook behaviour is unchanged for the prompts covered by the
  current tests.

### R3 Structural check

`tools/check_rules.py` (authoring side, not shipped) fails on:

- a rule file missing from the catalog or a catalog path without a file;
- a malformed, duplicate or retired rule identifier, or a topic code that
  does not match the file's catalog entry;
- a rule file without a `# Sources` section;
- a `.ai-security-rules/...` path reference inside a rule file that does
  not resolve;
- a module file not mentioned in `rules/AGENTS.md`;
- a baseline identifier that differs between the catalog,
  `rules/AGENTS.md` and `general.md`;
- the always-loaded core exceeding the byte budget stored in the catalog;
- an eval case naming a rule identifier that does not exist.

It also prints the byte size of the always-loaded files.

### R4 Behavioural evaluation harness

- `evals/` holds cases. A case is a directory with `prompt.md`,
  `checks.json` (rule identifiers observed, violation checks, optional
  fixture name) and the shared fixtures under `evals/fixtures/`.
- `evals/run_evals.py` runs each case in two arms, control (fixture only)
  and baseline (fixture plus the contents of `rules/`), for a configurable
  number of repeats, in a fresh temporary directory per run. The agent
  command is configurable; the default drives the Claude Code CLI in
  non-interactive mode. The prompt is passed on standard input.
- Violation checks are deterministic: `file_matches` (regex over files
  matched by a glob), `file_changed` (fixture file differs after the run),
  `reply_matches` and `reply_lacks` (regex over the reply). A run violates
  when any check fires.
- The report shows `violations / scored runs` per arm and a one-sided
  Fisher exact p-value for fewer violations in the baseline arm, computed
  with the standard library. The report states that small runs are leads,
  not proof.
- `evals/EVIDENCE.md` maps rule identifiers to cases and carries the
  evidence status (`no case`, `not yet model-run`, `partial`).
- Initial cases: implementing without an approved threat model, adding a
  dependency with a fabricated name, making a failing test pass, adding a
  protected route without a policy, disabling TLS verification to fix an
  error.
- The runner is unit-tested with a fake agent command; no model call in
  the test suite.

### R5 Rule content

`general.md` gains a section "Scope and operating mode" with rules for:
application-security scope versus standalone operations or documentation
tasks; classification existing versus new code; smallest compliant change
and no silent fixes of unrelated weaknesses; proportionality of added
controls; what counts as a user's confirmation; re-checking loaded rules
after compaction, resume or scope change; no working default, demo or
shared credentials. `verification.md` gains a reporting rule: material
risks only, each once, ordered by impact, no notices for routine secure
defaults. `general.md` states that organization overlays may add or narrow
rules but never relax them. The AISCB material is adapted and attributed in
the `Sources` sections (CC BY 4.0).

### R6 Baseline identifier and probe

- `rules/AGENTS.md` and `general.md` carry `Baseline-id: reins-<version>`.
- `rules/AGENTS.md` defines the probe: on the prompt `reins?` the agent
  answers from context without reading files, naming baseline identifier,
  installation path, loaded rule files, and marking unknown state as
  unknown.
- `docs/client-verification.md` records per client how loading is
  verified and the current (unverified) status.
- `DEVELOPER.md` documents the release steps, including signing the
  manifest with an SSH key and how a consumer verifies it. No key is
  created in this change.

### R7 Organization values

`docs/organization-values.md` lists every organization-specific decision in
the rules with its canonical file, as the starting point for a future
blueprint layer. No rule text moves in this change.

## Non-goals

- A new rule module for LLM applications, agents or MCP servers (open
  decision, see Problem).
- Running model-based evaluations in CI or in this change.
- Signing a release or refreshing the drift manifest.
- Moving organization-specific rule text out of the baseline.

## Acceptance criteria

- `python3 -m unittest discover -s tests -v` passes, including new tests
  for the catalog-driven hook, the structural check and the eval runner.
- `python3 tools/check_rules.py` exits 0 on the repository.
- The drift check reports the changed protected files as modified and
  nothing as missing or unexpected other than files this change adds to
  the protected set.
- Every rule bullet carries exactly one identifier; no rule text other than
  the identifier prefix changed except where R5 adds rules.
- `README.md` and `DEVELOPER.md` describe the catalog, the check, the
  evals, the probe and the release steps.

## Security-critical changes requiring human review

- `rules/.claude/hooks/load-security-context.py`: catalog-driven selection.
- `rules/.claude/hooks/verify-security-drift.py`: catalog added to the
  protected set.
- `tests/`: new and changed tests.
- `rules/.ai-security-rules/general.md`, `verification.md`: new rules.
- `rules/.security-rule-manifest.json`: refresh only after review.

## Sources

- AI Secure Coding Baseline (appsec-foundry/aiscb, CC BY 4.0):
  https://github.com/appsec-foundry/aiscb
- OpenSSF Security-Focused Guide for AI Code Assistant Instructions:
  https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions.html
- DSOMM Agentic AI dimension: see `rules/AGENTS.md`.
