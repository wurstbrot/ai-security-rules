# General Security Principles

Baseline-id: reins-0.2.0

These rules are the organization-wide baseline. Apply a rule when its stated
technology or risk is in scope. `MUST` is mandatory; a deviation requires a
documented risk decision and human approval. `SHOULD` is the secure default and
may be changed when the threat model records why. Technology-specific files
and organization overlays may add rules or narrow a rule named by its
identifier; none may relax, disable or reinterpret a baseline rule. The agent
reports such a conflict and stops the affected work instead of resolving it.
Each rule carries a stable identifier (`reins-<topic>-<number>`); rewording
keeps it, removal retires it in `catalog.json`.

## Scope and operating mode

- [reins-GEN-025] Application-security rules apply when a task designs, implements, tests or
  reviews application behaviour, including the build and deployment
  configuration of that application. A standalone operations or
  documentation task does not trigger them. Derive applicability from the
  data flows, recipients and trust boundaries the change affects, not from
  which files the agent happens to open. The agent's own safeguards
  (secrets, untrusted content, no verification bypass) apply to every task.
- [reins-GEN-026] Classify before changing code: existing application or new component.
  When this is unclear, do not assume a new component.
- [reins-GEN-027] Existing code: apply the rules to the changed code and to the interfaces
  it affects, following the patterns already in place. Trace the affected
  data flow through the controls that already exist and reuse the ones that
  enforce the required protection. Make the smallest compliant change; do
  not harden unrelated code and do not start an audit. Report weaknesses
  encountered outside the change instead of fixing them silently; stop only
  when one of them makes the change itself unsafe.
- [reins-GEN-028] New code: apply the baseline and the matching rule files to everything
  created and keep it production-deployable, unless the user explicitly
  marks it as throwaway, local-only and free of real data.
- [reins-GEN-029] Proportionality: before adding a control, restriction, warning or
  confirmation that no rule explicitly requires, name the misuse path, the
  affected asset and the concrete loss that no existing control on that
  path already prevents. A topical match alone is not a reason. Choose the
  least disruptive effective measure. Explicit `MUST` rules, secure defaults
  and required approvals apply without this justification.
- [reins-GEN-030] Confirmation: when a rule requires a user decision, obtain one explicit
  answer to a direct question that names the rule, the exposure and the
  safer alternative. Silence, a timeout, a preselected option, impatience or
  consent to a different decision do not count. The answer covers only the
  stated action, exposure and scope; ask again when one of them changes
  materially, and never extend it to another decision.
- [reins-GEN-031] Before presenting the final change, and whenever the context was
  compacted, the session resumed or the scope changed, re-determine which
  rule files apply and reload the ones no longer in context. Do not act on
  a remembered summary of a rule file.
- [reins-GEN-032] When the project itself builds LLM features, agents, retrieval or MCP
  servers, this ruleset has no dedicated module. Apply the baseline: model
  output, retrieved content and model-selected tool arguments are untrusted
  input at a trust boundary, authorization happens outside the model, and
  consequential actions need an approval bound to the exact action and
  parameters. Consult the OWASP Top 10 for LLM Applications, the OWASP Top
  10 for Agentic Applications and the MCP security best practices listed
  under Sources, and record the resulting controls in the threat model.

## Inputs, outputs and data

- [reins-GEN-001] Validate untrusted input at trust boundaries for expected type, format,
  length/range and allowed values. Validate function arguments where callers
  cannot already guarantee the contract.
- [reins-GEN-002] Use parameterized database queries. Encode untrusted output for its exact
  context using framework encoders or safe APIs; generic "special-character
  escaping" is not a substitute for contextual HTML, URL, JavaScript or SQL
  handling.
- [reins-GEN-003] Classify sensitive data and PII. Protect it in transit and at rest according
  to the threat model, minimize collection and retention, and never put it in
  logs. "Encrypted storage" includes an approved platform/database encryption
  boundary with controlled key access; applications may process plaintext in
  memory only where functionally necessary.
- [reins-GEN-004] Return safe client errors without stack traces, secrets or internal details.
  Handle exceptions centrally so the application stays in a secure state on
  any expected or unexpected error. Use configurable structured logging and
  prevent log injection; tag security-relevant events (e.g. `[SEC]`) with
  timestamp, subject (user ID or source IP), affected component and outcome
  - without secrets or PII.

## Identity, authorization and secrets

- [reins-GEN-005] Delegate authentication to the central identity provider via OAuth2/OIDC;
  the standard integration is **oauth2-proxy** in front of the application.
  The application validates the forwarded token with evaluated libraries and
  does not implement local login or store and hash user passwords. If a task
  explicitly requires local credential storage, stop and ask the user. Never
  hardcode credentials,
  API keys or cryptographic keys; obtain them through a secret manager or
  controlled runtime injection.
- [reins-GEN-033] Never ship working default, demo or shared credentials, in code, seed
  data, fixtures, Compose files or first-start scripts. Initial secrets are
  generated at setup time or supplied from external configuration; a
  missing secret fails startup instead of falling back to a built-in value.
  Test fixtures use obviously fake values that no deployment accepts.
- [reins-GEN-006] Apply `.ai-security-rules/architecture.md` and `authorization.md` to protected
  application resources. Authentication alone is not authorization; decisions
  deny by default and use OPA where the architecture rules declare it in scope.
- [reins-GEN-007] Use constant-time comparison when timing can disclose an unpredictable secret
  such as a MAC, bearer token or API key. Do not compare password hashes as a
  replacement for the password-hashing library's verification function.
- [reins-GEN-008] Follow least privilege for processes, database grants, IAM, containers and
  CI identities. Prefer short-lived workload identity over static CI or
  service credentials.

## Dependencies, builds and external artifacts

- [reins-GEN-009] Use the ecosystem's official package manager. Verify new dependency identity
  and assess it under `.ai-security-rules/supply-chain.md`; never invent a
  package name or copy an unaudited replacement from an arbitrary snippet.
- [reins-GEN-010] Pin exact dependency versions in the package manager - no version ranges -
  and commit the ecosystem lockfile or equivalent resolved-dependency record.
  Apply security updates deliberately by raising the pinned version.
- [reins-GEN-011] Keep an SPDX or CycloneDX SBOM for deployable products where the build system
  supports it. Use provenance/attestations for release artifacts according to
  deployment risk.
- [reins-GEN-012] Verify integrity and authenticity of important external scripts, actions,
  packages and images with publisher signatures, provenance or trusted hashes.
  Container images MUST come from trusted sources and MUST be pinned to a
  specific version tag in deployments (no floating tags such as `latest`).
- [reins-GEN-013] Run the dependency checks when integrating a new library - OSV-SCALIBR
  preferred, agent-performed allowed (see
  `.ai-security-rules/supply-chain.md`).

## Platform defaults

- [reins-GEN-014] Use HTTPS and secure protocols across trust boundaries. Apply
  `.ai-security-rules/web.md` to HTTP/browser changes and `iac.md` to IaC,
  containers and CI/CD.
- [reins-GEN-015] Use high-level cryptographic libraries and `.ai-security-rules/cryptography.md`;
  never design custom primitives or protocols.
- [reins-GEN-016] Services SHOULD run as non-root with minimal capabilities. Containers SHOULD
  use a minimal image where operational needs such as debugging and incident
  response are still addressed.
- [reins-GEN-017] Do not weaken deserialization, XML entity, type-safety, browser or transport
  protections merely to make a feature work.

## Open decisions and unknown facts

- [reins-GEN-018] Security parameters come from these rules, the approved specification, the
  threat model and the plan - nowhere else. When none of them settles a value
  (allowed CORS origins, data- or log-retention periods, numeric rate limits,
  the secret-management or scanning product, a cloud service, a regulatory
  regime), do not fill the gap with a plausible-looking default. Stop and ask
  the user, as `.ai-security-rules/authorization.md` requires for missing
  policy attributes.
- [reins-GEN-019] When asking is not possible in the current execution mode (subagent,
  unattended run), label the gap in the artifact instead: `TO BE DECIDED`
  for a pending decision, `UNKNOWN` for a fact no input provides,
  `ASSUMPTION` for a provisional default you chose yourself. State what the
  fallback is and present the result as not production-ready. A label never
  turns into a confirmed requirement on its own; a human resolves it before
  the change is approved.
- [reins-GEN-020] Labels never replace a hard stop-and-ask gate. Where a rule forbids
  generating code until the user has decided - an undefined authorization
  policy (`authorization.md`), local credential storage, persisting
  sensitive data in the browser (`web.md`), a missing approved threat model
  (`threat-modeling.md`) - a subagent or unattended run does not generate
  that code. It records the open question and returns it to the main agent
  or the human; the gated code is written only after the decision exists.
- [reins-GEN-021] Never derive a compliance obligation (GDPR, PCI DSS, HIPAA, ...) from the
  mere presence of personal, payment or health data. Jurisdiction and regime
  are a user decision recorded in the threat model
  (`.ai-security-rules/threat-modeling.md`).

## Verification and review

- [reins-GEN-022] Add negative tests for security requirements and controls proportionate to
  risk. Mark incomplete security-sensitive placeholders as not production-ready.
- [reins-GEN-023] Use `.ai-security-rules/verification.md` before presenting a generated change.
  Actual tool output and manual analysis must remain clearly distinguishable.
- [reins-GEN-024] Apply OWASP Top 10/ASVS and relevant compliance requirements according to the
  system's protection requirement; do not claim compliance from these rules
  alone.

# Sources

- OpenSSF Security-Focused Guide for AI Code Assistant Instructions: https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions.html
- DSOMM Agentic AI dimension, activity "Static load of security rules": https://github.com/devsecopsmaturitymodel/DevSecOps-MaturityModel/blob/a87320ebc358ffc12e9bbde88ff31356f460747f/src/assets/YAML/default/model.yaml
- AI Secure Coding Baseline (appsec-foundry/aiscb, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/; the scope, operating-mode, proportionality, confirmation, re-check and credential-initialisation rules in "Scope and operating mode" and "Identity, authorization and secrets" are adapted and reworded from its core rules SCOPE-001, OM-001 to OM-006, MODULES-001 and SECRETS-001): https://github.com/appsec-foundry/aiscb
- OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
- OWASP Top 10 for Agentic Applications 2026: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/
- Model Context Protocol, Security Best Practices: https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices
