# Decision: adopt method, measurement and distribution practices from aiscb

Date: 2026-12-23

## Context

A comparison with the AI Secure Coding Baseline
(https://github.com/appsec-foundry/aiscb, CC BY 4.0) found that this
ruleset had no stable rule identifiers, kept its loading map in three
places, measured only the hooks and not agent behaviour, had no rules for
existing code, proportionality, consent or reporting, and gave consuming
projects no way to tell which version they run. The specification is
`docs/specifications/2026-12-aiscb-lessons.md`; the plan is
`docs/plans/2026-12-aiscb-lessons-plan.md`.

## Decision

- Every top-level rule bullet carries `[reins-<TOPIC>-NNN]`. Identifiers are
  stable: rewording keeps them, removal retires them in `catalog.json`.
  342 existing rules were numbered in file order; 12 rules were added.
- `rules/.ai-security-rules/catalog.json` is the single description of the
  rule files (baseline id, core, phases, module triggers and `requires`).
  The Claude hook reads it and fails closed on a missing or malformed
  catalog. The drift manifest protects it.
- `tools/check_rules.py` checks catalog, identifiers, sources, path
  references, `AGENTS.md` coverage, baseline-id consistency, the
  always-loaded byte budget and eval-case identifiers.
- `evals/` holds a two-arm behavioural harness with five cases and an
  evidence table. No model run has been recorded yet.
- `general.md` gains "Scope and operating mode" and a credential-
  initialisation rule; `verification.md` gains "Reporting"; `AGENTS.md`
  gains the baseline id, the `reins?` probe and the re-check rule. The
  adapted aiscb rules are attributed in the `Sources` sections.
- The always-loaded budget is set to 20 KiB. The current total is about
  16.6 KB (`AGENTS.md`, `CLAUDE.md`, `general.md`). Lowering it means
  trimming `general.md`, which is a rule change for human review.

## Open decisions

- **Module for LLM features, agents and MCP servers built by the consuming
  project.** aiscb ships four such modules. This repository had
  `agent-authority.md`, deleted by the maintainer on 2026-10-10. Until a
  new decision exists, `general.md` rule `reins-GEN-032` applies the
  baseline to such features and points to the OWASP LLM Top 10, the OWASP
  Agentic Top 10 and the MCP security best practices.
- **Blueprint layer.** Organization-specific values stay in the rule text
  for now; `docs/organization-values.md` lists them with their canonical
  file as the starting point for moving them into a separately versioned
  overlay.
- **Signed releases.** The release steps in `DEVELOPER.md` describe signing
  the manifest with an SSH key. No key exists yet; creating and publishing
  it is a maintainer action.

## Security-critical changes requiring human review

- `rules/.claude/hooks/load-security-context.py` now trusts
  `catalog.json` for which files to load. The catalog is validated (size,
  schema, relative paths inside `.ai-security-rules/`) and protected by the
  manifest, but a reviewer should confirm the validation and that the
  loaded set for existing prompts is unchanged (the regression tests assert
  this).
- `rules/.claude/hooks/verify-security-drift.py`: `catalog.json` added to
  the protected set.
- New rules `reins-GEN-025` to `reins-GEN-033` and `reins-VERIFY-016` to
  `reins-VERIFY-018`. None weakens an existing rule; `reins-GEN-029`
  (proportionality) explicitly exempts `MUST` rules and required approvals.
- `.security-rule-manifest.json` was already stale before this change
  (`web.md`, `security_artifacts.py`, `threat-model-gate.py`, `AGENTS.md`
  drifted) and is not refreshed here.

## Sources

- AI Secure Coding Baseline: https://github.com/appsec-foundry/aiscb
- OpenSSF Security-Focused Guide for AI Code Assistant Instructions:
  https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions.html
