#!/usr/bin/env bash
# Run a command on the Node that .nvmrc names: scripts/with-node.sh pnpm -r test
#
# A fresh non-interactive shell has not loaded nvm, so this goes through nvm's own nvm-exec,
# which uses the newest installed Node of that line. Where there is no nvm (a cloud session),
# the command runs on the Node already on PATH.
set -euo pipefail

nvm_exec="${NVM_DIR:-$HOME/.nvm}/nvm-exec"
if [[ -x "$nvm_exec" ]]; then
  # Set here, so the answer does not depend on the folder the command is run from.
  NODE_VERSION="$(<"${BASH_SOURCE[0]%/*}/../.nvmrc")"
  export NODE_VERSION
  exec "$nvm_exec" "$@"
fi
exec "$@"
