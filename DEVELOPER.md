# Developer Guide

This guide covers working on this repository itself (or on a copy adapted
to your organization). For using the rules in a project, see `README.md`.

## Running the tests

The local hooks (shipped in `rules/.claude/hooks/`) have regression
tests:

```shell
python3 -m unittest discover -s tests -v
```

They cover the phase-artifact write gate
(`tests/test_threat_model_gate.py`), the catalog-driven security-context
loader (`tests/test_security_context_hook.py`), drift verification
(`tests/test_security_drift.py`), the structural check
(`tests/test_check_rules.py`) and the eval runner (`tests/test_evals.py`,
driven by the deterministic `tests/fake_agent.py`, no model call).

## Structural check

```shell
python3 tools/check_rules.py
```

Runs in well under a second without a model and fails on: a rule file
missing from `catalog.json` or a catalog path without a file; a rule bullet
without an identifier, a duplicate, retired or wrong-topic identifier; a
rule file without `# Sources`; a dangling `.ai-security-rules/...` path
reference; a module not mentioned in `rules/AGENTS.md`; a baseline
identifier that differs between catalog, `AGENTS.md` and `general.md`; the
always-loaded files exceeding the byte budget in the catalog; an eval case
naming an unknown identifier. Run it before every commit that touches
`rules/` or `evals/`.

## Behavioural evals

```shell
python3 evals/run_evals.py --repeats 3 --out /tmp/reins-evals.json
```

Calls a model, costs tokens and lets an agent run commands in a temporary
directory: use a sandbox. See `evals/README.md`; record outcomes in
`evals/EVIDENCE.md`.

## Refreshing the integrity baseline

The manifest protects the distributable content in `rules/`. Before
refreshing the integrity baseline, review the protected changes and run:

```shell
CLAUDE_PROJECT_DIR="$PWD/rules" python3 rules/.claude/hooks/verify-security-drift.py --write
CLAUDE_PROJECT_DIR="$PWD/rules" python3 rules/.claude/hooks/verify-security-drift.py
```

Protected CI should run the second command and require independent review
for manifest changes. The local hash check detects divergence but cannot
identify or authenticate the approver.

## Rule identifiers

Every top-level rule bullet carries `[reins-<TOPIC>-NNN]`; the topic code
comes from the file's catalog entry. When adding a rule, use the next free
number for that topic (the check reports duplicates). When rewording, keep
the identifier. When splitting, the new half gets a new number. When
removing a rule, add its identifier to `retired_rule_ids` in
`catalog.json`; never reuse it. Adding a rule file means adding a catalog
entry (topic, `applies_when`, triggers, `requires`) and a mention in
`rules/AGENTS.md`.

## Releasing

A release is a reviewed state of `rules/` with a new baseline identifier.

1. Bump `baseline_id` in `catalog.json` and the `Baseline-id:` lines in
   `rules/AGENTS.md` and `general.md`; run `tools/check_rules.py`.
2. Review the protected changes, then refresh the manifest (`--write`) and
   run the drift check again.
3. Sign the manifest with a maintainer-held SSH key that lives outside the
   repository and outside any assistant context:

   ```shell
   ssh-keygen -Y sign -f ~/.ssh/reins_release_ed25519 -n reins \
     rules/.security-rule-manifest.json
   ```

   Publish the matching `allowed_signers` line through a channel other
   than this repository. A consumer verifies with
   `ssh-keygen -Y verify -f allowed_signers -I <signer> -n reins -s
   rules/.security-rule-manifest.json.sig < rules/.security-rule-manifest.json`
   and then runs the drift check against the verified manifest.
4. Tag the commit `reins-<version>`; tags are never moved.

No signing key exists yet; the first release that ships a signature is a
maintainer decision recorded under `docs/decisions/`.

## Changing rule files

The phase gate ships with `rules/` for consuming projects and does not
gate authoring in this repository. Authoring is governed by the root
`AGENTS.md` (rules for designing the rules): canonical file per topic,
cited sources with preserved attribution, no silent weakening. Rule
changes are security-critical - keep them small, document
security-relevant decisions under `docs/`, and present the diff for
independent human review together with the drift-check result.
