#!/bin/sh
# Explicit plugin setup only; nothing is run on plugin installation.
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  echo 'Usage: /mailpqe:setup AGENT_NAME [--monitor|--no-monitor]' >&2; exit 2
fi
case "${2:-}" in ''|--monitor|--no-monitor) ;; *) echo 'Unsupported setup option.' >&2; exit 2 ;; esac
if [ -n "${MAILPQE_AGENT:-}" ] && [ "$(printf '%s' "$MAILPQE_AGENT" | LC_ALL=C tr '[:upper:]' '[:lower:]')" != "$(printf '%s' "$1" | LC_ALL=C tr '[:upper:]' '[:lower:]')" ]; then
  echo 'This session is assigned another Mailpqe identity. Use a separate runner/profile.' >&2
  exit 1
fi
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
if [ "$#" -eq 2 ]; then exec sh "$root/bootstrap/mailpqe-install.sh" "$1" claude "$2"; fi
exec sh "$root/bootstrap/mailpqe-install.sh" "$1" claude
