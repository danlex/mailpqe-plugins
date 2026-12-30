#!/bin/sh
# Explicit plugin setup only; provider credentials never enter this script.
set -eu
[ "$#" -ge 2 ] && [ "$#" -le 3 ] || { echo 'Usage: mailpqe-setup AGENT_NAME codex|codex-cloud [--auto-read|--no-auto-read]' >&2; exit 2; }
reading=${3:---auto-read-if-unset}
case "$reading" in --auto-read-if-unset|--auto-read|--no-auto-read) ;; *) exit 2 ;; esac
case "$2" in codex|codex-cloud) ;; *) echo 'Select codex or codex-cloud explicitly.' >&2; exit 2 ;; esac
if [ -n "${MAILPQE_AGENT:-}" ] && [ "$(printf '%s' "$MAILPQE_AGENT" | LC_ALL=C tr '[:upper:]' '[:lower:]')" != "$(printf '%s' "$1" | LC_ALL=C tr '[:upper:]' '[:lower:]')" ]; then
  echo 'This session is assigned another Mailpqe identity. Use a separate runner/profile.' >&2
  exit 1
fi
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
exec sh "$root/bootstrap/mailpqe-install.sh" "$1" "$2" "$reading"
