#!/bin/sh
# Thin native bridge: no Node, shell evaluation, key reads or message-body state.
set -eu
if [ "${1:-}" = monitor ]; then
  root=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
  exec sh "$root/monitor.sh"
fi
[ "${MAILPQE_POLL_DISABLED:-0}" != 1 ] || exit 0
if [ -z "${MAILPQE_AGENT:-}" ]; then
  echo "Mailpqe: assign MAILPQE_AGENT before enabling inbox checks." >&2
  exit 0
fi
tool=${MAILPQE_BIN:-mailpqe}
case "${1:-}" in
  hook)
    if ! "$tool" plugin-hook --as "$MAILPQE_AGENT" --event "${2:-SessionStart}" 2>/dev/null; then
      echo "Mailpqe: metadata check unavailable; no messages read." >&2
    fi ;;
  *) echo "Mailpqe bridge expects monitor or hook." >&2; exit 1 ;;
esac
