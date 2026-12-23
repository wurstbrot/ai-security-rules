# Organization-specific values in the ruleset

The rule files mix two kinds of content: portable secure-coding requirements
that any organization can adopt, and decisions a specific organization made
about products, parameters and processes. This page lists the second kind
with the canonical file that holds it, so a future overlay or blueprint
layer can move the values out of the baseline without hunting for them.
Nothing is moved yet; the rule text is authoritative.

| Decision | Canonical file and place | Also referenced in |
|---|---|---|
| Authentication is terminated by **oauth2-proxy**; no local login by default | `general.md`, "Identity, authorization and secrets" | `web.md` "Authentication flows", `frameworks/flask.md`, `frameworks/spring-boot.md`, `iac.md` |
| Authorization decisions externalized to **Open Policy Agent**, ABAC, deny by default | `architecture.md`, "Authorization" | `authorization.md`, `opa.md`, every framework file |
| Service-to-service traffic inside an **Istio** mesh with strict mutual TLS | `architecture.md`, "General architecture rules" | `iac.md` "Kubernetes / Helm" |
| Rate limiting implemented with **Envoy** local and global limits | `iac.md`, "Rate limiting (Istio/Envoy)" | `web.md` "API security" |
| Cryptographic mechanisms taken from **BSI TR-02102** | `cryptography.md`, "Authoritative reference" | language files |
| Dependency checks with **OSV-SCALIBR** (preferred), **Scorecard** threshold 3.5, **7-day release cooldown** | `supply-chain.md`, "Libraries" | language files, `verification.md` |
| Container image evaluation criteria (pagel.pro) and size thresholds | `supply-chain.md`, "Container images" | `frameworks/docker.md` |
| Session idle timeout 30 minutes, absolute lifetime 24 hours | `web.md`, "Session lifecycle" (reins-WEB-059, reins-WEB-060) | - |
| Permissions-Policy baseline value with low-entropy client hints at `(self)` | `web.md`, "Permissions-Policy (baseline value)" | `docs/decisions/2026-12-permissions-policy-full-directive-list.md` |
| Permissive frontend CSP as an accepted risk | `web.md`, "Content-Security-Policy" | - |
| Threat modeling with **tm_skills** (`ctm`, `4qpytm`, `pytm`) where installed | `threat-modeling.md` (reins-TM-002) | `rules/AGENTS.md` |
| Phase commands `/speckit.*` recognized by the context hook | `rules/.claude/hooks/load-security-context.py` | - |
| Secret scanning with **gitleaks**, SAST with Semgrep, Bandit, SpotBugs | `verification.md`, "Self-verification" | language files |

## Intended layering

Following the overlay model of the AI Secure Coding Baseline (aiscb):

- **Baseline**: portable rules with identifiers, versioned as
  `reins-<version>`.
- **Overlay**: a short always-loaded file with the organization's identity
  and the few rules that apply to every task. It may add rules or narrow a
  baseline rule by identifier; it may not relax one (`general.md`,
  introduction).
- **Blueprints**: concrete values such as the products and thresholds in
  the table above, loaded with the module that uses them.

Moving a value out of the baseline is a rule change: it needs a decision
record, a source, and human review of the diff and the manifest refresh.

## Sources

- AI Secure Coding Baseline, "Adapting in an organization":
  https://github.com/appsec-foundry/aiscb/blob/main/docs/adapting-in-an-organization.md
