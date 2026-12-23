# Infrastructure as Code, Container & Pipeline Security Rules

Apply these rules when generating Terraform/Pulumi, Kubernetes manifests,
Helm charts, Dockerfiles or CI/CD workflows.

## General IaC
- [reins-IAC-001] Least-privilege IAM: avoid wildcard actions or resources. Where an API cannot
  be scoped further, document the specific wildcard, conditions, affected
  principal and compensating monitoring. Use dedicated service accounts per
  workload.
- [reins-IAC-002] Private by default: no unrestricted ingress, public buckets/storage or public
  management ports. Internet-facing application listeners may allow
  `0.0.0.0/0` only when the threat model requires public access and network,
  TLS, authentication, rate-limit and monitoring controls are documented.
- [reins-IAC-003] Encrypt data at rest and in transit in every resource that supports it;
  prefer customer-managed keys (CMK/KMS) over provider-managed defaults for
  sensitive data.
- [reins-IAC-004] Enable audit logging on generated infrastructure (CloudTrail, Azure
  Activity Logs, GCP Audit Logs) and ship it to the central logging target.
- [reins-IAC-005] Cross-account/cross-service trust policies: explicit principals and
  actions only - never wildcards in trust relationships without strong
  conditions.
- [reins-IAC-006] Secrets come from a secret manager, never from IaC code, tfvars, state
  files or workflow YAML; mark variables `sensitive`.
- [reins-IAC-007] Terraform specifics (versions, state, provisioners, plan review): see
  `.ai-security-rules/frameworks/terraform.md`.
- [reins-IAC-008] Run the policy-as-code checks on every generated change before presenting
  it: OPA/conftest (see `.ai-security-rules/opa.md`) plus Checkov/tfsec/KICS
  where available.

## Dockerfiles
- [reins-IAC-009] Docker specifics (mandatory non-root user, image content, runtime flags):
  see `.ai-security-rules/frameworks/docker.md`.

## Kubernetes / Helm
- [reins-IAC-010] Pod security: `runAsNonRoot`, `readOnlyRootFilesystem`,
  `allowPrivilegeEscalation: false`, drop all capabilities; never
  `privileged`, `hostPath`, `hostNetwork` or `hostPID` without user
  confirmation.
- [reins-IAC-011] Set resource requests and limits on every container.
- [reins-IAC-012] Default-deny `NetworkPolicy` per namespace; open only required flows.
- [reins-IAC-013] Use a service mesh to encrypt pod-to-pod traffic with mutually authenticated
  TLS. Enforce the mesh's strict mTLS mode by default for every participating
  namespace/workload; plaintext fallback or permissive migration mode is not a
  steady-state configuration. Mesh identity must be workload-bound, certificates
  must rotate automatically, and certificate validation must fail closed.
  Explicitly cover ingress, egress and workloads that cannot join the mesh, or
  document their equivalent TLS control and approved risk decision. A mesh does
  not replace `NetworkPolicy`, application-layer authentication, or OPA
  authorization.
- [reins-IAC-014] Service-to-service access is deny by default inside the mesh as well:
  a namespace- or mesh-wide `AuthorizationPolicy` that denies everything,
  plus explicit allow rules per calling workload identity (SPIFFE ID /
  ServiceAccount). Every workload has its own identity; identities are
  never shared between workloads.
- [reins-IAC-015] No bypass of the authentication proxy or mesh: application ports are
  reachable only from the ingress gateway, oauth2-proxy and the sidecar
  (`NetworkPolicy` and mesh `AuthorizationPolicy` restricted to those
  identities). Never expose the application port directly via `NodePort`,
  `LoadBalancer`, `hostPort` or an additional unauthenticated listener.
  The application still rejects requests that lack the proxy's validated
  identity (`.ai-security-rules/web.md`, "Authentication flows") instead of
  trusting the network alone.
- [reins-IAC-016] Dedicated ServiceAccounts; `automountServiceAccountToken: false` when the
  pod does not use the API.
- [reins-IAC-017] Images MUST be referenced by a specific version tag, never a floating tag;
  separate namespaces per workload/environment.

### Rate limiting (Istio/Envoy)

The standard infrastructure implementation of the rate-limit requirements
in `.ai-security-rules/web.md` (API security, anti-automation):

- [reins-IAC-018] **Local rate limiting** (Envoy `local_ratelimit`, per-instance token
  bucket): coarse self-protection of a workload without external
  dependencies. Limits multiply with replica count - use only where that
  imprecision is acceptable.
- [reins-IAC-019] **Global rate limiting** (Envoy rate limit service, e.g. the reference
  RLS with Redis): cluster-wide limits keyed on descriptors; required
  where precise per-client or per-account budgets matter. Assess the RLS
  and its backend per `.ai-security-rules/supply-chain.md`.
- [reins-IAC-020] Enforce at the **ingress gateway** for all external traffic; add
  per-workload limits for high-value internal services.
- [reins-IAC-021] Key descriptors on **authenticated identity**: validated JWT claims
  (via `RequestAuthentication`) or the mTLS SPIFFE principal. Source-IP
  keying is weak behind NAT/CDNs, and `X-Forwarded-For` is
  client-controlled unless set by the trusted edge - never key on
  client-supplied headers.
- [reins-IAC-022] Decide and document **fail-open vs fail-closed** (`failure_mode_deny`)
  per limit class when the rate limit service is unreachable: fail closed
  for security-critical limits (authentication endpoints), otherwise a
  documented availability tradeoff. Envoy's default is fail-open.
- [reins-IAC-023] Return plain `429` responses without internal details; export and alert
  on throttled-request metrics.
- [reins-IAC-024] `EnvoyFilter` resources are version-sensitive: pin the Istio version,
  keep the filters in version control under policy-as-code checks, and
  re-run negative tests (expected `429`) after every mesh upgrade.
- [reins-IAC-025] Mesh-level limits are defense-in-depth: they **complement, never
  replace** application-level anti-automation (account-keyed lockout,
  delays, enumeration defenses - `.ai-security-rules/web.md`), which sees
  account context the mesh does not have.

## CI/CD workflows
- [reins-IAC-026] Pin actions/plugins to a full commit SHA, not tags.
- [reins-IAC-027] Minimal token permissions (top-level `permissions:` read-only; elevate per
  job only where needed).
- [reins-IAC-028] Never check out and execute untrusted fork code in a privileged context
  (`pull_request_target` + checkout of the PR head); flag any change to
  workflow trigger configuration for review.
- [reins-IAC-029] Authenticate to clouds via short-lived OIDC workload identity, not stored
  static credentials (see `.ai-security-rules/general.md`).
- [reins-IAC-030] Keep build and deploy as separate jobs/identities; deploy only verified,
  pinned artifacts.

# Sources
- Istio documentation, "Enabling Rate Limits using Envoy": https://istio.io/latest/docs/tasks/policy-enforcement/rate-limit/
- Istio documentation, Security concepts (peer authentication, authorization policy): https://istio.io/latest/docs/concepts/security/
- DSOMM (activities "Infrastructure as Code", "Least-privilege access baseline", Agentic AI Guidance/Verification): https://dsomm.owasp.org/
- OWASP Cheat Sheet Series (Docker Security, Kubernetes Security, Infrastructure as Code Security, CI/CD Security, Key Management, Logging): https://cheatsheetseries.owasp.org/
- OpenSSF Security-Focused Guide for AI Code Assistant Instructions: https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions.html
