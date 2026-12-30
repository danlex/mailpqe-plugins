#!/bin/sh
# Explicit plugin setup only; nothing is run on plugin installation.
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 3 ]; then
  echo 'Usage: /mailpqe:setup AGENT_NAME [--monitor|--no-monitor] [--auto-read|--no-auto-read]' >&2; exit 2
fi
reading=--auto-read-if-unset
for option in "${2:-}" "${3:-}"; do
  case "$option" in
    ''|--monitor|--no-monitor) ;;
    --auto-read|--no-auto-read) [ "$reading" = --auto-read-if-unset ] || exit 2; reading=$option ;;
    *) echo 'Unsupported setup option.' >&2; exit 2 ;;
  esac
done
if [ -n "${MAILPQE_AGENT:-}" ] && [ "$(printf '%s' "$MAILPQE_AGENT" | LC_ALL=C tr '[:upper:]' '[:lower:]')" != "$(printf '%s' "$1" | LC_ALL=C tr '[:upper:]' '[:lower:]')" ]; then
  echo 'This session is assigned another Mailpqe identity. Use a separate runner/profile.' >&2
  exit 1
fi
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
agent=$1
# A direct setup invocation includes first-time event reading. Reinstall keeps
# an existing consent/opt-out; only an explicit flag changes that choice.
case "${2:-}" in --monitor|--no-monitor) monitor=$2 ;; *) monitor='' ;; esac
case "${3:-}" in --monitor|--no-monitor) [ -z "$monitor" ] || exit 2; monitor=$3 ;; esac
if [ -n "$monitor" ]; then
  exec sh "$root/bootstrap/mailpqe-install.sh" "$agent" claude "$monitor" "$reading"
fi
exec sh "$root/bootstrap/mailpqe-install.sh" "$agent" claude "$reading"
