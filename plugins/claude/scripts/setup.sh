#!/bin/sh
# Explicit plugin setup only; nothing is run on plugin installation.
set -eu
[ "$#" -eq 1 ] || { echo 'Usage: /mailpqe:setup AGENT_NAME' >&2; exit 2; }
if [ -n "${MAILPQE_AGENT:-}" ] && [ "$MAILPQE_AGENT" != "$1" ]; then
  echo 'This session is assigned another Mailpqe identity. Use a separate runner/profile.' >&2
  exit 1
fi
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
exec sh "$root/bootstrap/mailpqe-install.sh" "$1" claude
