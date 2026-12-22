#!/bin/bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/.."
command -v hc >/dev/null || { echo 'Install herdr-core first (README.md)' >&2; exit 1; }
exec python3 scripts/install.py "$@"
