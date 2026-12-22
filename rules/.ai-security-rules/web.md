# Web Security Rules (HTTP Headers, Cookies, Caching, Browser Storage)

Apply these rules to every component that produces HTTP responses or runs in
the browser, regardless of framework (Flask, Spring Boot, Node/Express,
Angular, React, SSR frontends). Several sections are adapted from TSS-WEB
(CC BY 4.0, Secodis): HTTP Header Security, Secure Fileuploads and
Downloads, Secure User Registration & Authentication, User Passwords,
Secure Session Management, Data Security and API Security.

## Baseline response headers (set centrally, e.g. middleware/filter/gateway)

| Header | Value |
|---|---|
| `Content-Type` | Correct media type; add `charset=utf-8` for textual bodies |
| `Strict-Transport-Security` | `max-age=31536000` after HTTPS rollout |
| `X-Frame-Options` | `SAMEORIGIN` (or CSP `frame-ancestors`) |
| `Referrer-Policy` | `same-origin` |
| `X-Content-Type-Options` | `nosniff` |
| `Permissions-Policy` | Deny by default: set the **complete directive list** from "Permissions-Policy (complete directive list)" below with `()` for every directive; grant only the features the UI actually uses, scoped to the origins that need them. Every directive dropped or relaxed needs a documented functional justification |

## Conditional headers

- Do not add entity headers to responses that cannot contain a body (for
  example 204). Preserve protocol/framework semantics.
- Add HSTS only over HTTPS. Enable `includeSubDomains` only after every
  subdomain is HTTPS-capable. Add `preload` only after an explicit operational
  review of the irreversible/long-lived impact and after meeting current
  browser preload requirements.

- **Session/authentication cookies**: `Set-Cookie: ...; HttpOnly; Secure;
  SameSite=Lax` (`Strict` where the UX allows). `SameSite=None` requires
  `Secure`, a documented cross-site need and CSRF protection.
- **Responses with confidential data**: `Cache-Control: no-cache, no-store`,
  `Pragma: no-cache`, `Expires: -1`.
- **Untrusted file downloads**: `Content-Disposition: attachment;
  filename=<sanitized>` and `X-Download-Options: noopen`.

## Permissions-Policy (complete directive list)

`Permissions-Policy` decides which browser features a document and the
frames it embeds may use. The baseline is **deny everything, then grant
per feature**: emit every directive below, each with the empty allowlist
`()`, and open individual directives only for features the UI actually
provides. Browsers ignore directive names they do not implement, so
listing directives that are still proposed or experimental is harmless and
keeps the policy effective when a browser ships the feature later.

Allowlist values (W3C Permissions Policy): `()` denies the feature
everywhere; `(self)` allows it for the application's own origin and
same-origin frames; `("https://partner.example")` allows exactly the listed
origins; `*` allows every origin, including cross-origin frames, and MUST
NOT be generated.

Directives, grouped by what they expose (names per the W3C feature
registry and MDN, snapshot of December 2026; retired names such as
`document-domain`, `window-placement` and `interest-cohort` are omitted):

| Group | Directives |
|---|---|
| Sensors and hardware | `accelerometer`, `ambient-light-sensor`, `battery`, `bluetooth`, `compute-pressure`, `gamepad`, `gyroscope`, `haptics`, `hid`, `magnetometer`, `midi`, `serial`, `smart-card`, `usb`, `xr-spatial-tracking` |
| Camera, microphone, screen and media | `camera`, `microphone`, `speaker-selection`, `display-capture`, `all-screens-capture`, `captured-surface-control`, `on-device-speech-recognition`, `encrypted-media`, `autoplay`, `picture-in-picture`, `fullscreen`, `mediasession`, `screen-wake-lock` |
| Location and presence | `geolocation`, `idle-detection` |
| Credentials and identity | `publickey-credentials-create`, `publickey-credentials-get`, `publickey-credentials-remote-client-data-json`, `identity-credentials-get`, `otp-credentials`, `digital-credentials-create`, `digital-credentials-get`, `autofill` |
| Payment and commerce | `payment`, `monetization` |
| Clipboard and sharing | `clipboard-read`, `clipboard-write`, `web-share` |
| Network and script execution | `sync-xhr`, `sync-script`, `direct-sockets`, `local-network`, `loopback-network`, `local-network-access`, `deferred-fetch`, `deferred-fetch-minimal`, `cross-origin-isolated`, `execution-while-not-rendered`, `execution-while-out-of-viewport`, `unload`, `focus-without-user-activation`, `navigation-override`, `vertical-scroll` |
| Storage, tracking and advertising | `storage-access`, `attribution-reporting`, `conversion-measurement`, `browsing-topics`, `join-ad-interest-group`, `run-ad-auction`, `private-state-token-issuance`, `private-state-token-redemption`, `trust-token-redemption` |
| User-agent client hints | `ch-ua`, `ch-ua-mobile`, `ch-ua-platform` (low entropy), `ch-ua-arch`, `ch-ua-bitness`, `ch-ua-full-version`, `ch-ua-full-version-list`, `ch-ua-high-entropy-values`, `ch-ua-model`, `ch-ua-platform-version`, `ch-ua-wow64` (high entropy) |
| On-device AI | `language-model`, `language-detector`, `translator`, `summarizer`, `writer`, `rewriter` |
| Window, fonts and accessibility | `window-management`, `local-fonts`, `keyboard-map`, `aria-notify`, `manual-text`, `tools` |

Baseline value to emit centrally (one line in the response; broken here
for readability). Only the three low-entropy client hints stay at `(self)`
because browsers send them anyway and same-origin code may rely on them:

```
Permissions-Policy:
  accelerometer=(), ambient-light-sensor=(), battery=(), bluetooth=(),
  compute-pressure=(), gamepad=(), gyroscope=(), haptics=(), hid=(),
  magnetometer=(), midi=(), serial=(), smart-card=(), usb=(),
  xr-spatial-tracking=(),
  camera=(), microphone=(), speaker-selection=(), display-capture=(),
  all-screens-capture=(), captured-surface-control=(),
  on-device-speech-recognition=(), encrypted-media=(), autoplay=(),
  picture-in-picture=(), fullscreen=(), mediasession=(),
  screen-wake-lock=(),
  geolocation=(), idle-detection=(),
  publickey-credentials-create=(), publickey-credentials-get=(),
  publickey-credentials-remote-client-data-json=(),
  identity-credentials-get=(), otp-credentials=(),
  digital-credentials-create=(), digital-credentials-get=(), autofill=(),
  payment=(), monetization=(),
  clipboard-read=(), clipboard-write=(), web-share=(),
  sync-xhr=(), sync-script=(), direct-sockets=(), local-network=(),
  loopback-network=(), local-network-access=(), deferred-fetch=(),
  deferred-fetch-minimal=(), cross-origin-isolated=(),
  execution-while-not-rendered=(), execution-while-out-of-viewport=(),
  unload=(), focus-without-user-activation=(), navigation-override=(),
  vertical-scroll=(),
  storage-access=(), attribution-reporting=(), conversion-measurement=(),
  browsing-topics=(), join-ad-interest-group=(), run-ad-auction=(),
  private-state-token-issuance=(), private-state-token-redemption=(),
  trust-token-redemption=(),
  ch-ua=(self), ch-ua-mobile=(self), ch-ua-platform=(self),
  ch-ua-arch=(), ch-ua-bitness=(), ch-ua-full-version=(),
  ch-ua-full-version-list=(), ch-ua-high-entropy-values=(),
  ch-ua-model=(), ch-ua-platform-version=(), ch-ua-wow64=(),
  language-model=(), language-detector=(), translator=(), summarizer=(),
  writer=(), rewriter=(),
  window-management=(), local-fonts=(), keyboard-map=(), aria-notify=(),
  manual-text=(), tools=()
```

Rules:

- **Removing a directive from the list, or relaxing its allowlist from
  `()` to `(self)` or to named origins, MUST be backed by a documented
  functional justification**: which UI feature needs the capability, on
  which origin, and why a narrower allowlist is not sufficient. Record
  the justification with the security decisions of the project
  (threat model or `docs/decisions/`) and flag the change for human
  review. A directive is never dropped silently to make a feature or a
  third-party widget work; "the library needs it" is not a justification
  on its own.
- Typical, still justification-bound grants: `fullscreen=(self)` and
  `picture-in-picture=(self)` for media UIs; `clipboard-write=(self)` and
  `web-share=(self)` for copy and share buttons; `publickey-credentials-get`
  and `publickey-credentials-create` with `(self)` only when the
  application itself performs WebAuthn - in the standard deployment the
  IdP does, so the application keeps them denied; `sync-xhr=(self)` only
  for documented legacy code that is scheduled for removal.
- Third-party frames receive features only through an explicit `allow`
  attribute naming the feature and the frame's origin, e.g.
  `<iframe allow="payment 'src'">`. The header and the attribute are
  combined with AND semantics: a frame can never gain a feature the
  header denies, so the header stays the upper bound and the attribute is
  the per-embed grant.
- Set the header on every document response, including error pages and
  static HTML, through the central mechanism; backend/API responses carry
  it together with the strict CSP from the next section.
- Do not generate the legacy `Feature-Policy` header or the
  `interest-cohort` directive; browsers have retired them.
- Review the directive list against the W3C feature registry whenever the
  central header configuration is changed, and add new directives with
  `()`; adding a denial needs no justification, only removing one does.

## Content-Security-Policy (distinguish backend and frontend)

- **Backend (APIs and every response that is not the browser UI)**: always
  set the strict policy

  ```
  Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; sandbox
  ```

  `default-src 'none'` denies loading any resource, `frame-ancestors 'none'`
  prevents framing, and `sandbox` prevents popups and the execution of
  plugins and scripts even if a response ends up rendered in a browser
  (direct navigation, MIME confusion, reflected content). Set it centrally
  in middleware so no endpoint can miss it.
- **Frontend (browser UI/SPA)**: a deliberately permissive policy is used
  because the frameworks in use require it (e.g. inline styles/scripts).
  Treat it as **defense-in-depth only, never as the XSS defense**: XSS
  prevention comes from framework auto-escaping, context-sensitive output
  encoding and input validation. The permissive policy is a recorded
  accepted risk (`docs/threat-models/web-header-rules-update.md`); still
  keep `object-src 'none'` and `frame-ancestors` restrictions where
  possible, and tighten towards nonce-based `script-src` when the
  framework allows it.
- Do not copy the frontend policy onto backend responses or vice versa;
  the split is intentional.

## Fetch metadata (`Sec-Fetch-*`) — backend enforcement

The backend evaluates the fetch metadata request headers `Sec-Fetch-Site`,
`Sec-Fetch-Mode` and `Sec-Fetch-Dest` as a **resource isolation policy**,
centrally in middleware (not per endpoint):

- Allow requests where `Sec-Fetch-Site` is `same-origin` or `none`
  (user-initiated navigation, bookmarks, address bar).
- Allow requests **without** `Sec-Fetch-*` headers: older browsers and
  non-browser clients (service-to-service, CLIs) do not send them.
- Allow simple top-level navigations: `Sec-Fetch-Mode: navigate` with
  `GET` and a `Sec-Fetch-Dest` that is not `object`/`embed`.
- Reject everything else (browser-attributed cross-site requests) with
  `403` and log the rejection.
- Exempt only documented endpoints that must accept cross-site requests
  (e.g. OAuth2/OIDC redirect endpoints, webhooks); record each exemption.
- Roll out in log/report-only mode first and check the logs before
  enforcing, so legitimate cross-site flows are not broken.
- Fetch metadata headers are client-controlled input: they are
  defense-in-depth against CSRF, XSSI and cross-origin leaks and **never
  replace** authentication, authorization (OPA), CSRF tokens or `SameSite`
  cookie attributes.

## File uploads and downloads

- Accept uploads only from server-side authenticated users; anonymous
  upload endpoints require an explicit decision plus DoS controls (size
  and rate limits below).
- Store uploads outside the web/document root (or in a database/object
  store), with restrictive permissions and never executable. Never serve
  files directly from the upload location.
- Use unique, server-generated filenames; never a user-supplied path or
  name (path traversal - see the language rules).
- Validate against an **allowlist of permitted types**, checking file
  extension, declared MIME type and actual file content (magic
  bytes/parsing). Block executable and active content (`.html`, `.js`,
  `.svg`, binaries, documents with macros); sanitize or reject macro
  content.
- Enforce a maximum file size and a per-user/IP upload frequency limit.
- Scan uploads for malware; reject or quarantine on detection. A negative
  scan is one signal, not proof - storage and serving isolation stay
  mandatory.
- Serve user-supplied files from a **separate origin/domain** so injected
  content cannot run with the application's origin; apply the download
  headers from "Conditional headers" and encode user-controlled filenames
  (reflected file download).

## API security (REST, GraphQL, WebSockets)

- Expose only the endpoints a consumer actually needs; external APIs run
  behind a hardened gateway or reverse proxy.
- Validate API requests restrictively against a schema (preferably the
  OpenAPI definition); reject unknown fields and wrong types at the
  boundary (input-validation baseline: `general.md`).
- Rate-limit public endpoints according to business need (see
  "Anti-automation" below for authentication endpoints). Standard
  infrastructure implementation: Istio/Envoy rate limiting, see
  `.ai-security-rules/iac.md`.
- **CORS**: restrictive allowlist only. Authorize the `Origin` header on
  the server side; never `Access-Control-Allow-Origin: *` together with
  credentials, and never reflect arbitrary request origins.
- API keys and other shared secrets: never in URLs (use POST bodies or
  headers), unique per service **and** environment; storage per
  `general.md` secrets rules.
- Access tokens: short-lived, restrictive `scope` and `audience`,
  validated per the OAuth2/OIDC section below.
- Frontend-facing APIs enforce the same authorization as the UI they
  serve (OPA, `authorization.md`) and need CSRF protection when cookies
  authenticate the request.
- **WebSockets**: `wss://` only; authorize the `Origin` header during the
  handshake (cross-site WebSocket hijacking); apply the same
  authentication and authorization as HTTP endpoints; treat every message
  as untrusted input.
- **GraphQL**: enforce query depth, complexity/cost and result-size
  limits; disable introspection in production; prefer persisted queries;
  authorization happens per resolver/field via OPA, not only at the
  endpoint.

## Browser storage (localStorage, sessionStorage, IndexedDB, Cache API)

- Never store secrets, session/auth tokens (incl. JWTs), API keys, passwords
  or PII in `localStorage`, `sessionStorage`, IndexedDB or the Cache API:
  scripts executing with the application's origin can access these stores.
  Consequently, injected script can steal their contents; the stores also do
  not provide application-controlled encryption at rest.
- Auth tokens are held **in RAM only** (a JS variable/closure), never
  persisted: short-lived, renewed via silent re-authentication, accepting
  that a page reload drops them. Never put tokens in JS-accessible storage;
  do not generate the "JWT in localStorage" pattern.
- **Documented exception**: tokens may be transported via `HttpOnly; Secure;
  SameSite` cookies set by the backend (see the cookie rule above) - e.g.
  the oauth2-proxy session cookie in the standard deployment, or an
  `HttpOnly` refresh-token cookie. Record the exception and its reason in
  the threat model/security decision; cookie transport requires CSRF
  protection.
- Do not fake security with client-side encryption: encrypting data in JS
  with a key that lives in the same origin/storage protects nothing.
- If a task requires persisting sensitive data in the browser, stop and ask
  the user instead of picking a storage mechanism silently.
- Treat everything read back from browser storage as untrusted input -
  another tab, script or extension may have modified it. Validate it before
  use; never render it as HTML or feed it into `eval`/DOM sinks.
- Never base authorization on browser-storage state (flags like
  `isAdmin=true`); decisions come from the server via OPA
  (`.ai-security-rules/authorization.md`).
- Prefer `sessionStorage` over `localStorage` for transient, non-sensitive
  UI state; `localStorage` persists indefinitely on shared machines.
- Clear application-owned sensitive or session-related browser state on logout
  with targeted removal, in addition to server-side session invalidation. Do
  not erase unrelated user preferences without a product requirement.

## Authentication flows (OAuth2/OIDC)

- Use the flow matching the client type: **Authorization Code with PKCE** for
  user-facing clients (SPA, mobile, native, server-rendered web);
  **Client Credentials** for service-to-service/machine access.
- Standard deployment: authentication is terminated by **oauth2-proxy** in
  front of the application - the proxy runs the code flow with the IdP and
  manages the session cookie; the application only validates the forwarded
  token. Identity headers are trusted solely when the request comes through
  the proxy (network isolation; the proxy strips client-supplied identity
  headers). For SPAs behind oauth2-proxy no token handling in the browser is
  needed at all (see "Browser storage").
- Never generate the Implicit Grant or Resource Owner Password Credentials
  (ROPC) flow - they leak tokens and credentials. If existing code uses
  them, flag it for retirement instead of extending it.
- Register redirect URIs as exact-match allowlists; never wildcards.
- Use the framework's/IdP's evaluated OIDC/JWT libraries; never hand-write
  token parsing or validation. Every token is checked for: signature
  against the issuer's published keys, an explicit algorithm allowlist
  (reject `none` and any algorithm the issuer does not use), issuer,
  audience, expiry/not-before and token type (`typ`, e.g. `at+jwt` for
  access tokens). Claims entering authorization decisions: see
  `.ai-security-rules/opa.md`.
- Token roles are not interchangeable: an ID token proves authentication to
  the client that requested it and MUST NOT be accepted as an API access
  token. APIs accept only access tokens whose audience names them.
- Access tokens are short-lived and carry the least privilege the call
  needs (narrow `scope`, exact `audience`). For downstream or delegated
  calls obtain a downscoped token (token exchange) instead of forwarding a
  broader token.
- Where a client holds tokens itself (native/mobile apps, service clients,
  SPAs not behind oauth2-proxy), bind the token to the client so a stolen
  token cannot be replayed from elsewhere: DPoP (RFC 9449) or mTLS-bound
  tokens (RFC 8705), whichever the IdP supports. A plain bearer token in
  such a client is a documented risk decision, not the default.
- Refresh tokens: never reachable from browser JavaScript (confidential
  backend or the `HttpOnly` cookie exception in "Browser storage" only);
  rotate on every use with reuse detection that revokes the whole token
  family; revoke on logout and on credential change.

## Authentication strength (IdP configuration)

Credentials live in the central IdP; the following are configuration and
enrollment obligations there, not application code. Verify them when the
deployment or IdP integration is generated or changed:

- Prefer phishing-resistant authentication: passkeys (WebAuthn/FIDO2) with
  user verification on the authenticator (PIN or biometric) as the primary
  factor. Passwords and one-time codes via SMS or email are fallbacks
  permitted only by the protection requirement; MFA is required for
  privileged roles and sensitive actions.
- Enrolling a new credential requires an authenticated session with a
  recent re-authentication; notify the account owner on every enrollment
  and removal.
- Account recovery is an authentication path and MUST NOT be weaker than
  the factor it replaces: identity verification proportionate to the
  protection requirement, single-use and short-lived recovery tokens, no
  silent fallback to a weaker factor, anti-automation controls (below) and
  user notification. After recovery the user enrolls a new credential; the
  lost one stays revoked.

## Session lifecycle

In the standard deployment these are **configuration obligations for
oauth2-proxy and the IdP**; applications managing local sessions enforce
them directly:

- Idle timeout: invalidate sessions after at most 30 minutes of
  inactivity (tune per protection requirement, document deviations).
- Absolute lifetime: invalidate active sessions after at most 24 hours.
- Renew the session ID after successful authentication (session
  fixation); never accept a client-proposed session ID.
- Invalidate sessions server-side on logout, in addition to clearing
  browser state (see "Browser storage").
- Limit concurrent sessions per user where the protection requirement
  demands it; invalidate existing sessions on new login.
- Locally generated session IDs: at least 120 bit from a CSPRNG
  (`cryptography.md`), never transmitted in URLs; cookie flags per
  "Conditional headers".
- Every state-changing request authenticated by a cookie needs CSRF
  protection through the framework mechanism (synchronizer or
  double-submit token) in addition to `SameSite`; fetch metadata is
  defense-in-depth only (see above).
- Sessions and tokens MUST be revocable server-side at any time (admin
  action, credential change, suspected compromise), not only on logout;
  keep lifetimes short enough that revocation latency is acceptable for the
  protection requirement.
- Where the client platform supports it, bind the session to the device
  (Device Bound Session Credentials: the browser holds a non-exportable key
  and proves possession when the session is refreshed) so a copied session
  cookie is useless on another device. SHOULD; record the browser support
  assumption per deployment.

## Anti-automation and account enumeration

- Login, registration and account-recovery endpoints MUST have
  brute-force protection: rate limits keyed on both account and source
  (IP/device), increasing delays and temporary lockout. CAPTCHA is an
  additional measure, not a replacement (accessibility/UX decision).
  Framework implementations: see `frameworks/flask.md` (Flask-Limiter)
  and the equivalent mechanism of the stack in use; infrastructure-level
  limits via Istio/Envoy (`.ai-security-rules/iac.md`) complement but do
  not replace these account-aware controls.
- Prevent account enumeration: generic error messages ("username or
  password is incorrect"), and uniform responses with comparable timing
  for existing and unknown accounts in registration and reset flows.

## Local credential flows (documented exception)

These rules apply only when the stop-and-ask in `general.md` (no local
login by default) was answered with an explicit, documented approval:

- Password storage and hashing per `cryptography.md` (memory-hard,
  BSI-approved).
- Password change requires re-authentication with the current password;
  notify the user (e.g. email) after every password change or reset.
- Password reset: single-use, short-lived token delivered over a
  registered channel; the account state MUST NOT change before the reset
  completes; the reset link itself never establishes an authenticated
  session. Apply the anti-automation rules above.
- Never log, cache or transmit passwords in URLs; mask them in input
  fields.

## TLS operation (external endpoints)

Protocol versions, ciphers and key lengths come from BSI TR-02102
(`cryptography.md`); operationally:

- Redirect HTTP to HTTPS with `301`; HSTS per the baseline header table.
- Confidential data belongs in request bodies or headers, never in URLs
  (URLs end up in logs, proxies and browser history).
- Use valid certificates from trusted CAs; **no wildcard certificates**.
- Verify externally reachable endpoints with an up-to-date TLS
  configuration test (e.g. SSL Labs grade A, `testssl.sh`) as part of
  verification.

## Rules

- Set the baseline headers centrally, not per endpoint, so new routes cannot
  miss them; prefer the framework mechanism (Flask-Talisman, Spring Security
  headers config, helmet).
- Prevent open redirects: never redirect to a user-supplied URL. Validate
  redirect targets against an allowlist of relative paths/known hosts (this
  includes OAuth2 `redirect_uri` handling and post-login "next"/"returnTo"
  parameters).
- Do not weaken or remove existing headers to "fix" a feature; adjust the
  policy explicitly and flag it for human review.
- Load third-party scripts and styles with Subresource Integrity
  (`integrity` plus `crossorigin` attributes) and pinned versions; prefer
  self-hosting. A compromised CDN then cannot execute in users' browsers.
- Activating a new header can break functionality - combine it with
  functional tests (TSS-WEB caveat).

# Sources
- W3C Fetch Metadata Request Headers: https://www.w3.org/TR/fetch-metadata/
- web.dev "Protect your resources from web attacks with Fetch Metadata": https://web.dev/articles/fetch-metadata
- DSOMM (Identity and Access Management, activity "Use correct OAuth2/OIDC authorization flows"): https://dsomm.owasp.org/
- IETF RFC 9700 Best Current Practice for OAuth 2.0 Security: https://www.rfc-editor.org/rfc/rfc9700
- IETF RFC 9449 OAuth 2.0 Demonstrating Proof of Possession (DPoP): https://www.rfc-editor.org/rfc/rfc9449
- IETF RFC 8705 OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens: https://www.rfc-editor.org/rfc/rfc8705
- IETF RFC 8725 JSON Web Token Best Current Practices; RFC 9068 JWT Profile for OAuth 2.0 Access Tokens: https://www.rfc-editor.org/rfc/rfc8725 , https://www.rfc-editor.org/rfc/rfc9068
- W3C Web Authentication Level 3 (passkeys): https://www.w3.org/TR/webauthn-3/
- NIST SP 800-63B (Authentication and Authenticator Management, incl. phishing resistance and account recovery): https://pages.nist.gov/800-63-4/sp800-63b.html
- W3C WebAppSec Device Bound Session Credentials (draft): https://w3c.github.io/webappsec-dbsc/
- TSS-WEB - Technical Security Standard for Web Applications (CC BY 4.0, Secodis; requirements adapted and modified from controls B.3 Fileuploads/Downloads, B.5 Registration & Authentication, B.6 User Passwords, B.7 Session Management, B.10 Data Security, B.12 API Security, B.14 HTTP Header Security): https://tss-web.secodis.com/
- W3C Permissions Policy (header syntax, allowlists, header/attribute combination): https://www.w3.org/TR/permissions-policy-1/
- W3C Permissions Policy feature registry (standardized, proposed, experimental and retired directive names): https://github.com/w3c/webappsec-permissions-policy/blob/main/features.md
- MDN Permissions-Policy header reference (directive list and allowlist values): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy
- OWASP Secure Headers Project: https://owasp.org/www-project-secure-headers/
- OWASP HTML5 Security Cheat Sheet (Local Storage), Session Management, Authentication, Forgot Password, CSRF Prevention and Unvalidated Redirects Cheat Sheets: https://cheatsheetseries.owasp.org/
- oauth2-proxy documentation: https://oauth2-proxy.github.io/oauth2-proxy/
