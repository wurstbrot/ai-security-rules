#!/usr/bin/env bash
# Install the toolchains the project declares (.tool-versions / mise.toml), then
# run the requested command (default: claude).
set -euo pipefail

if [ -f .tool-versions ] || [ -f mise.toml ] || [ -f .mise.toml ]; then
  # The container is the trust boundary, so the project's mise config is
  # trusted inside it. It never runs on the host through this path.
  if ! MISE_TRUSTED_CONFIG_PATHS="$PWD" mise install; then
    echo "claude-pod: 'mise install' failed; continuing without the missing toolchains" >&2
  fi
fi

exec "$@"
