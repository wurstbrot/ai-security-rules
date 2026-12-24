# Secure Coding Agent Harness

Guiding AI coding agents (Claude Code, Cursor, GitHub Copilot, Codex,
...) on how to work while they build software: in which order, with which
recorded human approvals, and with which existing security requirements
applied at which step. The ruleset implements selected *Guidance* and
*Verification* activities of the
[DSOMM Agentic AI dimension](https://github.com/devsecopsmaturitymodel/DevSecOps-MaturityModel/blob/a87320ebc358ffc12e9bbde88ff31356f460747f/src/assets/YAML/default/model.yaml).

A coding agent runs inside a harness: the tooling
around the model that gives it files, commands and hooks. This project does not
replace that harness. It guides the agent working in it. Nor does it
define new security requirements, because established sources already
exist. It selects them, condenses them per technology and sequences them
for the agent, so that an assistant generating code in your project

- follows an organization-wide secure-coding baseline,
- works in a fixed order - specification with acceptance criteria, threat
  model, implementation plan, then implementation - and does not start
  implementing before the first three carry a recorded human approval,
- loads the rules for the current step and stack on demand instead of one
  large static prompt, and
- leaves an auditable record: the approval metadata on each artifact states
  what was approved, by whom and when.

The ruleset has three parts:

- **Selected requirements**: a baseline (`general.md`) plus topic, language
  and framework files (web, authorization, cryptography, supply chain, IaC,
  Python, Java, JavaScript, Spring Boot, Flask, React, Angular, Docker,
  Terraform, ...). Each file condenses established, openly licensed
  sources (OWASP Cheat Sheets, OWASP ASVS, DSOMM, TSS-WEB, OpenSSF) and
  keeps their attribution. The files are loaded step by step through `AGENTS.md`,
  so not everything sits in the model context at once.
- **Workflow and approval gates**: the agent is instructed not to implement
  before an approved specification, threat model and plan cover the target.
  Optional reference hooks for Claude Code add the matching phase and stack
  rules to the context, block writes to implementation files until the
  approved artifacts cover them, and check the rule files for tampering.
  They are a local convenience, not a security boundary; authoritative
  enforcement belongs in protected branches and CODEOWNERS.
- **Verification expectations**: the agent must run the project's existing
  checks (tests, linters, type checkers, SAST) without weakening or
  bypassing them, write negative security tests, and hand its changes over
  for independent human review.

## Scope

In scope is preventive guidance on how an agent works while it creates or
changes software, in a form that leaves an auditable record. These topics
are out of scope and belong to other projects, which the rules reference
instead of duplicating:

- **Reviewing, testing or auditing the resulting software** - agent-driven
  code review, security audits and finding templates: OWASP Secure Agent
  Playbook. The guidance here applies before and during implementation;
  the Playbook's plays apply after it.
- **Threat modeling technique** - how to analyse threats: OWASP Secure
  Agent Playbook and OWASP AI Exchange. This ruleset requires an approved
  threat model as input and defines what the artifact contains and who
  approves it (`threat-modeling.md`).
- **Securing AI systems themselves** - threats and controls for LLMs,
  agents and MCP servers, prompt-injection testing: OWASP AI Exchange and
  the Secure Agent Playbook.
- **Maturity activities and their definitions**: OWASP DSOMM. This ruleset
  implements selected Agentic AI activities (see below).
- **Vulnerability taxonomies and requirement catalogues** (Top 10 lists,
  ASVS): the owning OWASP projects. They are mapping targets and sources,
  not restated here.
- **SBOM, artifact signing, secret scanning, SAST tooling**: dedicated
  tools and projects. The rules tell the agent to use and respect them,
  but do not define them.

The guidance is not a guarantee of secure output; see the disclaimer
below.

## Usage in a project

The distributable ruleset lives in the `rules/` folder. Copy the contents
of `rules/` (`AGENTS.md`, `CLAUDE.md`, `.ai-security-rules/`, `.claude/`,
`.security-rule-manifest.json`) into the project root (or add this
repository as a git submodule and reference `rules/` from the project's
instruction file). Tools that read `CLAUDE.md`/`AGENTS.md` pick up the
baseline automatically; the framework-specific and phase-specific rules are
loaded on demand via the "Step Depending Security Rules" mapping, so the
session context stays small.

The repository root outside `rules/` is the authoring workspace: its own
`AGENTS.md` contains the rules for designing the rules, and the phase gate
does not apply there - it is meant for real source-code generation in
consuming projects.

Other assistants: many agents (GitHub Copilot coding agent, Codex, Cursor)
read `AGENTS.md` natively; for the rest, reference it from the tool's
instruction file (e.g. `.github/copilot-instructions.md`,
`.cursor/rules/security.mdc`).

Defense in depth: `rules/.claude/settings.json` ships three local controls
for Claude:

- A `UserPromptSubmit` hook loads fixed phase rules and stack rules recognized
  in the prompt into the model context. Unknown phases add no context; the
  normal `AGENTS.md` mapping remains the fallback.
- A `PreToolUse` hook permits implementation targets only when structurally
  complete, approved specification, threat model and plan artifacts all contain
  a matching repository-relative `Applies-to` pattern.
- A `SessionStart` hook verifies the security-rule SHA-256 manifest and reports
  missing, modified or unexpected protected files.

The `.claude/` directory and `.security-rule-manifest.json` inside
`rules/` activate these controls when copied along with the rest of the
folder.

The local hook is deliberately **not described as a security boundary**. A
developer controls the workstation and can write through tools the hook does
not observe. Authoritative enforcement belongs in protected CI/branch rules;
changes to hooks, security instructions and CI configuration require independent
human review. The marker is syntactic and cannot prove the approver's identity;
CODEOWNERS/branch protection must enforce that identity.

Optional container runtime: `harness/docker/` starts Claude Code in a
rootless Podman container (`claude-pod`) with per-project Claude state, a
one-time login and the files above mounted read-only, so the agent cannot
change its own hooks or rules during a session. It is not part of `rules/`
and is not copied into projects; see `harness/docker/README.md`.

The hook rejects write-tool targets outside the canonical project root. This is
an intentional fail-closed choice: use project-local scratch space or a
separately controlled temporary-file mechanism instead of granting the hook a
broad outside-root exemption.

Each phase artifact declares its phase with a `Type:` marker
(`specification`, `threat-model` or `plan`); specifications require
`## Acceptance criteria`, plans require `## Implementation steps`, and threat
models require the sections documented in `threat-modeling.md`. The artifact
*location* is not fixed: the gate scans the configured search roots (default
`docs/`, override with the `SECURITY_PHASE_SEARCH_ROOTS` environment variable,
separated by the OS path separator) recursively, so layouts such as BMAD's work
without renaming folders. For backward compatibility an artifact that carries no
`Type:` marker is still classified by the legacy subdirectory it lives under
(`specifications/`, `threat-models/`, `plans/`); an explicit marker always wins.
All three use this machine-readable header:

```markdown
Type: specification
Status: approved
Approved-by: reviewer@example.org
Approved-at: 2026-08-21

Applies-to:
- `src/payments/**`
- `policy/payments/**`
```

The metadata preamble must also contain non-empty `Approved-by:` and
`Approved-at:` fields. The status represents a documented human decision, not
merely file creation.

## Development

Maintainer tasks - running the hook regression tests and refreshing the
security-rule integrity baseline - are documented in `DEVELOPER.md`.

## DSOMM activities covered

### Agentic AI dimension

- **Static load of security rules** (Guidance, level 1) - baseline in `AGENTS.md`, auto-loaded via `CLAUDE.md`
- **Instructed load of security rules** (Guidance, level 2) - step-to-artifact mapping in `AGENTS.md`
- **Language and framework specific security rules** (Guidance, level 2) - per-framework files in `.ai-security-rules/`
- **Threat modeling rule** (Guidance, level 2) - `threat-modeling.md`, supported by a local defense-in-depth hook
- **Spec-driven development and human phase review** - approved specification,
  threat model and plan artifacts are required by the local write gate
- **Dynamic load of security rules** (Guidance, level 4) - phase- and
  stack-dependent context injection via `UserPromptSubmit`
- **Verification activities** - `verification.md` (self-verification,
  dependency validation, no verification bypass, human review)
- **Drift detection for agent instructions and guardrails** (Verification,
  level 5) - versioned manifest plus session-start verification

### Other dimensions

The rule content also supports DSOMM activities outside the Agentic AI
dimension. The rules make the AI assistant perform or demand these
practices; they support the activity but do not by themselves implement
the organization-wide process DSOMM describes:

- **Use correct OAuth2/OIDC authorization flows** (Identity and Access
  Management) - `web.md`, authentication flows
- **Infrastructure as Code** - `iac.md`, `frameworks/terraform.md`
- **Least-privilege access baseline** - `iac.md`
- **Containers are running as non-root** - `frameworks/docker.md`
- **Logging of security events** - named security events in
  `threat-modeling.md`, logging rules in `architecture.md`/`general.md`
- **Determining the protection requirement** - step-0 classification in
  `threat-modeling.md`

Partially supported through rule content (no dedicated activity
implementation): SBOM generation, pinning and signing of artifacts,
secret scanning, SAST usage and network segmentation
(NetworkPolicy/mTLS). As stated above for compliance in general: coverage
claims require verification in the concrete project, not rule files
alone.

## Related rule collections

For extending coverage to further languages/frameworks, orient on these
ready-made collections (referenced by DSOMM):

- Secure Code Warrior AI Security Rules (backend/frontend/mobile + per-language): https://github.com/SecureCodeWarrior/ai-security-rules
- TikiTribe Claude Secure Coding Rules (100+ rule sets, Do/Don't/Why/Refs structure, incl. AI/ML, RAG, IaC, containers, CI/CD): https://github.com/TikiTribe/claude-secure-coding-rules
- Wiz Secure Rules Files (reference collection only; its CC BY-NC-ND 4.0
  license does not permit distributing adaptations): https://github.com/wiz-sec-public/secure-rules-files

## AI assistance

This repository was created with the assistance of AI (Claude Code). The
content is based on the sources cited below and in each rule file and is
subject to human review.

## Sources

- DSOMM Agentic AI dimension: https://github.com/devsecopsmaturitymodel/DevSecOps-MaturityModel/blob/a87320ebc358ffc12e9bbde88ff31356f460747f/src/assets/YAML/default/model.yaml
- OpenSSF Security-Focused Guide for AI Code Assistant Instructions: https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions.html
- Per-file sources are listed in each rule file's `Sources` section, including
  the license and modification note for adapted third-party material.

## Disclaimer

This is an open-source project provided "as is", without warranty of any
kind. The rules are guidance for AI coding assistants, not a guarantee of
secure output: assistants may ignore, misinterpret or incompletely apply
them. The authors and contributors are not liable for any damage arising
from the use of this ruleset, including security vulnerabilities
introduced into code that was generated or reviewed with these rules in
place. Using this ruleset does not replace your own security reviews,
testing and human judgment.

## License

This repository is licensed under [Creative Commons Attribution 4.0
International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) -
see `LICENSE`. You may copy, adapt and redistribute the rules, including
commercially, as long as you give appropriate credit and indicate changes.
Adapted third-party material keeps its own attribution, noted in the
affected rule files' `Sources` sections (e.g. TSS-WEB, CC BY 4.0).
