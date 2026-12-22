# Decision: Permissions-Policy ships the complete directive list, deny by default

Date: 2026-12-03

## Context

The baseline header table in `rules/.ai-security-rules/web.md` described
`Permissions-Policy` only by example (`camera=(), microphone=(),
geolocation=(), payment=(), usb=()`). Generated code therefore denied a
handful of features and left every other policy-controlled feature at the
browser default, which for most features is `*` or `self`, i.e. delegated
to embedded frames or available to injected script.

## Decision

- `web.md` gets a dedicated section "Permissions-Policy (baseline
  value)" with a ready-to-emit header value that denies every directive
  from the W3C feature registry and MDN (standardized, proposed and
  experimental; retired names omitted) with `()`. The section lists the
  value and the rules only; explanatory prose was dropped on 2026-12-22
  to keep the rule file short.
- Exception in the baseline: the three low-entropy user-agent client
  hints (`ch-ua`, `ch-ua-mobile`, `ch-ua-platform`) stay at `(self)`
  because browsers send them by default and same-origin code may rely on
  them; all high-entropy hints are denied.
- Removing a directive from the list, or relaxing its allowlist, MUST be
  backed by a documented functional justification (feature, origin, why
  no narrower allowlist works), recorded with the project's security
  decisions and flagged for human review. Adding a denial needs no
  justification.
- The legacy `Feature-Policy` header and the retired `interest-cohort`
  directive are not generated.
- Third-party frames obtain features only through an explicit `allow`
  attribute; because header and attribute combine with AND semantics,
  the header remains the upper bound.

## Risk accepted

- Directive names that browsers do not implement are ignored, so the long
  list cannot break a page, but it is a snapshot (December 2026). Projects
  must re-check the registry when they touch the central header
  configuration; the rule says so.
- Denying `sync-xhr` and `local-fonts` is stricter than the OWASP Secure
  Headers Project default (`(self)`); legacy code that needs synchronous
  XHR documents a `(self)` exception.

## Sources

W3C Permissions Policy, W3C feature registry (`features.md`), MDN
Permissions-Policy reference, OWASP Secure Headers Project. URLs are in
the `Sources` section of `web.md`.
