# ARCHITECTURE REQUIREMENTS

## Authorization: Open Policy Agent (mandatory for protected application resources)

- [reins-ARCH-001] Services that make authorization decisions for protected application
  resources externalize those decisions to **Open Policy Agent (OPA)**.
  Static sites, libraries, local tools without protected multi-user resources,
  and authentication-only public endpoints are outside this requirement.
  Document the classification in the threat model. Deviations for an in-scope
  service require an architecture decision and explicit human approval.
- [reins-ARCH-002] Application code never hardcodes authorization logic (no inline role checks
  scattered through handlers). Instead, the application builds a decision
  request (subject, action, resource, context) and asks OPA for the decision.
- [reins-ARCH-003] Policies are written in Rego, live in the repository (e.g. `policy/`), are
  reviewed like code and tested with `opa test`.
- [reins-ARCH-004] Default deny: both the Rego policies and the application integration must
  fail closed. If OPA is unreachable or returns no decision, access is denied.
- [reins-ARCH-005] The authorization model is attribute-based (ABAC) and deny by default -
  see `.ai-security-rules/authorization.md` for the binding rules.
- [reins-ARCH-006] See `.ai-security-rules/opa.md` for the OPA/Rego coding rules.

## Development workflow

- [reins-ARCH-007] Spec-driven: specify -> **threat model** (see `threat-modeling.md`) -> plan ->
  implement -> verify. Threat modeling is completed before implementation starts.
- [reins-ARCH-008] Keep phase artifacts (specification, threat model, plan) under version
  control. Record explicit human approval in each artifact before starting the
  next phase; an undocumented continuation or the artifact's existence is not
  review evidence.

## General architecture rules

- [reins-ARCH-009] Document trust boundaries. Authenticate callers and authorize protected
  actions at each applicable boundary; explicitly model intentionally anonymous
  public access and machine/system subjects.
- [reins-ARCH-010] Protect network communication against interception and tampering. In the
  standard cloud-native deployment, service-to-service traffic runs inside
  the **Istio service mesh with strict mutual TLS** (workload-bound
  identity, automatic certificate rotation, fail-closed validation - see
  `.ai-security-rules/iac.md`); workloads that cannot join the mesh need a
  documented equivalent TLS control. Traffic crossing hosts or trust
  boundaries outside the mesh uses TLS. Same-host alternatives (Unix
  sockets, loopback plus operating-system isolation) are exceptions that
  require a documented justification in the threat model.
- [reins-ARCH-011] Secrets come from a secret manager or environment injection, never from
  files committed to the repository.
- [reins-ARCH-012] Least privilege for every component: minimal database grants, minimal cloud
  IAM permissions, minimal container capabilities, non-root containers.
- [reins-ARCH-013] Centralized, structured logging of security-relevant events (authentication,
  authorization decisions, input validation failures) without secrets or PII.

# Sources
- DSOMM Agentic AI dimension (Guidance activities): https://github.com/devsecopsmaturitymodel/DevSecOps-MaturityModel/blob/a87320ebc358ffc12e9bbde88ff31356f460747f/src/assets/YAML/default/model.yaml
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OPA documentation: https://www.openpolicyagent.org/docs/latest/
