# Design: running Claude Code in a rootless Podman container

Status: proposed
Approved-by:
Approved-at:
Applies-to: harness/docker/*, tests/test_claude_pod.py

## Problem

The ruleset guides the agent, but the harness around it (files, commands,
hooks) is the developer's workstation. The README therefore states that the
reference hooks are "not a security boundary": the agent can run any shell
command the user can, including editing `.claude/hooks/*`, the rule files or
the manifest it is checked against, and it can read every other project and
credential in `$HOME`.

Goals:

1. Start Claude Code for the current directory in a container with one
   command (alias), mounting the directory at `/workdir$(pwd)`.
2. Give each project its own Claude state (`~/.claude`) - roughly 50 projects
   are expected - so sessions, memory and history do not leak across projects.
3. Log in once, not per project or per container start.
4. Provide the usual toolchains (Java/Maven, Node/npm, Python, ...) without
   one multi-GB image per stack.
5. Keep the shipped hooks working and make the harness itself (hooks,
   settings, rules, manifest) unchangeable from inside the session.

## Decision

### 1. Layout on the host

```
${XDG_DATA_HOME:-~/.local/share}/claude-pod/
├── shared/                      # maintained by the human, mounted read-only
│   ├── settings.json            # user-level settings for all projects
│   └── CLAUDE.md                # user-level instructions for all projects
└── projects/
    └── home-tpagel-git-ai-security-rules-3f2a91c0/
        ├── origin               # absolute host path of the project
        ├── claude/              # -> /home/node/.claude (CLAUDE_CONFIG_DIR)
        └── cache/{m2,npm}/      # per-project dependency caches
```

- The directory name is the project path with `/` replaced by `-` plus the
  first 8 hex digits of its SHA-256. The path part keeps it readable; the
  hash avoids collisions (`a-b/c` vs. `a/b-c`), which Claude Code's own
  `projects/` naming does not.
- `origin` allows a garbage-collection script to list or delete state of
  projects that no longer exist; at 50+ projects this is needed.
- The project's own `.claude/` (hooks, `settings.json`) is part of the
  mounted working tree and needs no extra location.

### 2. Login once: long-lived OAuth token as a Podman secret

```shell
claude setup-token                       # once, on the host or in a container
podman secret create claude_oauth_token - # paste the token, then Ctrl-D
```

The container receives it as `CLAUDE_CODE_OAUTH_TOKEN`
(`--secret claude_oauth_token,type=env,target=CLAUDE_CODE_OAUTH_TOKEN`).
API-key users use `ANTHROPIC_API_KEY` the same way.

Rejected alternative: bind-mounting one shared `.credentials.json` into all
containers. The interactive OAuth login rotates refresh tokens; concurrent
containers refreshing the same file race and log each other out.

Accepted risk: the agent can read its own token (`env`). It needs it to work;
the mitigation is egress restriction (section 5) and the token's limited
scope. The default Podman secret driver stores secrets unencrypted under
`~/.local/share/containers/storage/secrets`; use the `pass` driver if that is
not acceptable.

A seeded `.claude.json` with `{"hasCompletedOnboarding": true}` skips the
first-run dialog in each new project state directory.

### 3. Image: slim base plus per-project toolchains via mise

One base image, toolchains installed on demand from the project's
`.tool-versions` / `mise.toml` into a shared, named volume.
Implemented in `harness/docker/Containerfile` and
`harness/docker/entrypoint.sh` (canonical; not repeated here).

- Claude Code is pinned and the auto-updater is disabled so the image is
  reproducible; updates happen by rebuilding with a reviewed version.
- No `sudo` in the image (`frameworks/docker.md`). The upstream
  devcontainer grants `sudo` for its firewall script; this image does not.
- Toolchains (JDKs, Maven, Node, Python) are shared across projects in the
  `claude-pod-mise` volume - large, downloaded once, checksum-verified by
  mise for most backends. Dependency caches (`~/.m2`, `~/.npm`) are
  per project: a shared Maven/npm cache would let one (possibly malicious)
  project poison artifacts used by all others.
- Projects without a mise file get the base tools only. A fat variant
  (`--build-arg` with preinstalled JDK/Maven) is an option for teams that
  want no download on first start.

### 4. Start script and alias

Implemented in `harness/docker/claude-pod` (canonical; not repeated here),
usage and aliases in `harness/docker/README.md`. It mounts the project at
`/workdir$(pwd)`, the project's state directory as `~/.claude`
(`CLAUDE_CONFIG_DIR`), per-project Maven/npm caches, the shared
`claude-pod-mise` volume and the harness files read-only.

Aliases: `cc` = `claude-pod`, `ccy` = `claude-pod --dangerously-skip-permissions`.

Notes:

- `/workdir$(pwd)` keeps the host path recognisable inside the container and
  gives every project a distinct Claude project key.
- No container `--name`: several sessions in the same project are allowed.
- Not mounted on purpose: `~/.ssh`, SSH agent socket, `gh` token, cloud
  credentials, Podman/Docker socket. Pushing and deploying stay with the
  human outside the container.
- SELinux hosts (Fedora/RHEL): add `:z` to the project mount or
  `--security-opt label=disable`; never `:Z` on a directory under `$HOME`.
- `harness/docker/claude-pod-gc` iterates `projects/*/origin` and lists (or,
  with `--delete` and confirmation, removes) state of deleted projects.

### 5. Network egress (second stage)

Without egress control a prompt-injected agent can exfiltrate the mounted
code and the token. Options, from weakest to strongest:

1. None (stage 1, as above).
2. iptables allowlist in the container, as in the upstream devcontainer's
   `init-firewall.sh`. Needs `NET_ADMIN`/`NET_RAW` and a root step at start;
   the agent must not keep these capabilities afterwards.
3. Recommended: an internal Podman network (`podman network create
   --internal claude-int`) with an allowlisting proxy container as the only
   route out (`api.anthropic.com`, the organisation's artifact proxy such as
   Nexus/Artifactory, `github.com` if needed). Enforced outside the agent's
   container, and routing package downloads through the artifact proxy also
   serves `supply-chain.md`.

## Effect on the harness

- The shipped hooks run unchanged inside the container (`python3` present,
  `CLAUDE_PROJECT_DIR` resolves to `/workdir<path>`).
- Hooks still fire in `--dangerously-skip-permissions` mode, so the phase
  gate remains active when the container replaces the permission prompts.
- With the read-only mounts, the agent can no longer edit `.claude/hooks/*`,
  `settings.json`, the rule files or `.security-rule-manifest.json` during a
  session. Within the container this turns the hooks from a convenience into
  a boundary for the session. It does not replace protected branches and
  CODEOWNERS: changes made outside the container are not covered.
- Trade-off: Claude Code cannot persist "always allow" answers to
  `.claude/settings.local.json` (read-only). Put permanent allowances into
  `shared/settings.json` or the project's reviewed `settings.json`.
- Optional: bake `/etc/claude-code/managed-settings.json` into the image for
  organisation-wide settings that project or user settings cannot override.

## Existing solutions considered

| Option | Fit |
| --- | --- |
| `anthropics/claude-code` `.devcontainer` | Reference for base tools and the egress firewall; Node only, VS Code oriented, uses `sudo`. Basis for section 3/5. |
| Dev Container Features (`ghcr.io/devcontainers/features/java`, `node`, `python`) with the `devcontainer` CLI (`--docker-path podman`) | Good if VS Code devcontainers are already used; toolchain choice per `devcontainer.json` in each repo. |
| `mcr.microsoft.com/devcontainers/universal` | All toolchains preinstalled, but several GB and a broad attack surface. |
| mise / asdf / SDKMAN / devbox (Nix) | Per-project toolchains declared in the repo. mise chosen: one binary, reads `.tool-versions`, covers Java/Maven/Node/Python. |
| Claude-specific wrappers (e.g. claudebox, Docker Sandboxes) | Ready-made per-project containers with language profiles. Third-party: evaluate per `supply-chain.md` before use; check how they store credentials. |
| Claude Code built-in sandbox (`/sandbox`, bubblewrap on Linux) | OS-level isolation of the Bash tool without a container. Complementary, does not isolate `~/.claude` per project. |

## Open questions

- Fat image vs. mise download on first start (offline/air-gapped use).
- Per-project vs. shared Maven cache: isolation vs. disk and download time.
- Resolved: implemented as an optional runtime in `harness/docker/`, outside
  `rules/`, so it is not copied into consuming projects.
- Stage 2 (egress proxy on an internal network) is not implemented yet;
  `claude-pod` accepts `CLAUDE_POD_NETWORK` to plug it in.

## Sources

- Claude Code documentation (settings, `CLAUDE_CONFIG_DIR`, `setup-token`,
  managed settings, devcontainer, sandboxing): https://code.claude.com/docs
- Reference devcontainer: https://github.com/anthropics/claude-code/tree/main/.devcontainer
- Podman secrets and user namespaces: https://docs.podman.io/
- mise: https://mise.jdx.dev/
- OWASP Docker Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html
- Ruleset: `rules/.ai-security-rules/frameworks/docker.md`, `supply-chain.md`,
  `docs/decisions/2026-10-container-image-pinning.md`
