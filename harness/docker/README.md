# claude-pod: Claude Code in a rootless Podman container

Optional runtime for the ruleset: starts Claude Code for the current
directory in a container, with per-project Claude state, a one-time login and
the ruleset's harness files (hooks, settings, rules, manifest) mounted
read-only. Design rationale: `docs/specifications/agent-container-runtime.md`.

| File | Purpose |
| --- | --- |
| `Containerfile` | Image: Node base, Claude Code, git, python3 (for the hooks), mise |
| `entrypoint.sh` | Runs `mise install` for the project's declared toolchains, then the command |
| `claude-pod` | Start script (mounts, hardening flags, secret) |
| `claude-pod-gc` | Lists/deletes state of projects that no longer exist |

## Setup

Requires rootless Podman >= 4.5.

```shell
# 1. Build the image (tag = pinned Claude Code version, used by claude-pod)
podman build -t localhost/claude-pod:2.1.358 -f harness/docker/Containerfile harness/docker

# 2. Put the scripts on your PATH
ln -s "$PWD/harness/docker/claude-pod" "$PWD/harness/docker/claude-pod-gc" ~/.local/bin/

# 3. Aliases (~/.bashrc or ~/.zshrc)
alias cc='claude-pod'
alias ccy='claude-pod --dangerously-skip-permissions'
```

### Log in once

```shell
claude-pod --shell        # in any project; or run `claude` on the host
claude setup-token        # prints a long-lived OAuth token; copy it, then exit
podman secret create claude_oauth_token -   # paste the token, then Ctrl-D
```

Every container receives it as `CLAUDE_CODE_OAUTH_TOKEN`. Console/API users
create the secret from their API key and change the target in `claude-pod`
to `ANTHROPIC_API_KEY`. Without the secret, `claude-pod` warns and you log in
per project with `/login` (the credentials then persist in that project's
state).

The default Podman secret driver stores secrets unencrypted under
`~/.local/share/containers/storage/secrets`; use the `pass` driver if that is
not acceptable.

## Usage

```shell
cd ~/git/my-service
cc                         # Claude Code, project mounted at /workdir/home/<you>/git/my-service
ccy                        # same, without permission prompts (the container is the boundary)
claude-pod -p "explain"    # any claude arguments are passed through
claude-pod --shell         # bash in the same setup, for debugging
claude-pod-gc              # list state of deleted projects; --delete removes it
```

`claude-pod` refuses to run in `$HOME` or `/`.

## Toolchains

The image contains only base tools. Declare what the project needs in a
`.tool-versions` or `mise.toml`; the entrypoint installs it on start:

```
java temurin-21.0.5+11.0.LTS
maven 3.9.9
node 24.11.0
python 3.13.1
```

Toolchains are cached in the shared volume `claude-pod-mise` (downloaded once
for all projects). Maven and npm caches are per project, so one project cannot
poison dependencies used by another.

## State layout

```
~/.local/share/claude-pod/
├── shared/settings.json, shared/CLAUDE.md   # optional, for all projects, mounted read-only
└── projects/<path-with-dashes>-<sha256:8>/
    ├── origin            # host path of the project (used by claude-pod-gc)
    ├── claude/           # the project's ~/.claude (sessions, memory, history)
    └── cache/m2, cache/npm
```

## Security properties and limits

- Rootless, `--cap-drop=ALL`, `no-new-privileges`, non-root user, PID and
  memory limits; no `sudo` in the image.
- Mounted: the project, its state directory, `~/.gitconfig` (read-only).
  Not mounted: `~/.ssh`, SSH agent, `gh`/cloud credentials, container
  sockets, other projects. Pushing and deploying stay outside.
- Read-only inside the project: `.claude/`, `AGENTS.md`, `CLAUDE.md`,
  `.ai-security-rules/`, `.security-rule-manifest.json`. The agent can
  neither edit nor delete its hooks or rules during the session. The
  ruleset's hooks still fire with `--dangerously-skip-permissions`.
  Consequence: "always allow" answers cannot be saved to
  `.claude/settings.local.json`; put them into `shared/settings.json`.
- **Not yet restricted: network egress.** A prompt-injected agent can send
  the mounted code or its token anywhere. Set `CLAUDE_POD_NETWORK` to an
  internal Podman network with an allowlisting proxy (stage 2 of the
  design proposal; not part of this folder yet).
- This complements, not replaces, protected branches and CODEOWNERS.
- On SELinux hosts add `:z` to the project mount in `claude-pod` (never `:Z`
  on a directory under `$HOME`).

## Updating

Bump `CLAUDE_CODE_VERSION`, `MISE_VERSION` and both `MISE_SHA256_*` values
(from the release's `SHASUMS256.txt`) and the base image tag in the
`Containerfile`, plus the default image tag in `claude-pod`, then rebuild.
The auto-updater is disabled in the image on purpose. Changes to this folder
are security-critical; run `python3 -m unittest tests.test_claude_pod`.
