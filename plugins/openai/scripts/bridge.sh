#!/bin/sh
# Thin native bridge: no Node, shell evaluation, key reads or message-body state.
set -eu
[ "${MAILPQE_POLL_DISABLED:-0}" != 1 ] || exit 0
if [ -z "${MAILPQE_AGENT:-}" ]; then
  echo "Mailpqe: assign MAILPQE_AGENT before enabling inbox checks." >&2
  exit 0
fi
tool=${MAILPQE_BIN:-mailpqe}
case "${1:-}" in
  # Codex delivers completed hook output at safe points, not a live stream.
  # Keep the minute loop metadata-only and silent; the short lifecycle hooks
  # deliver current counts. The host owns and cancels this foreground process.
  monitor)
    if "$tool" monitor --help >/dev/null 2>&1; then
      "$tool" monitor --as "$MAILPQE_AGENT" configure --host background --if-missing >/dev/null
      exec "$tool" monitor --as "$MAILPQE_AGENT" run >/dev/null
    fi
    exec "$tool" watch --as "$MAILPQE_AGENT" --automatic --hook-session >/dev/null ;;
  hook)
    if ! "$tool" plugin-hook --as "$MAILPQE_AGENT" --event "${2:-SessionStart}" 2>/dev/null; then
      echo "Mailpqe: metadata check unavailable; no messages read." >&2
    fi ;;
  *) echo "Mailpqe bridge expects monitor or hook." >&2; exit 1 ;;
esac
