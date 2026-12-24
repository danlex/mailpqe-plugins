#!/bin/sh
# Native Codex launcher: start metadata checks before the first thread/prompt.
set -eu
runtime=${MAILPQE_CODEX_BIN:?Set MAILPQE_CODEX_BIN to the native Codex executable}
tool=${MAILPQE_BIN:-mailpqe}
interactive=1
for argument do
  case "$argument" in
    -h|--help|-V|--version|exec|e|review|login|logout|mcp|plugin|app-server|remote-control|completion|update|doctor|sandbox|debug|queue|archive|delete|migrate-rollouts|unarchive|features|exec-server)
      interactive=0 ;;
  esac
done
if [ "$interactive" = 1 ] && [ "${MAILPQE_POLL_DISABLED:-0}" != 1 ] && [ -n "${MAILPQE_AGENT:-}" ]; then
  # exec preserves this PID. Native parentage checks stop the child when Codex
  # exits, even on a crash; no PID file, trap-only cleanup or detached daemon.
  "$tool" watch --as "$MAILPQE_AGENT" --automatic --parent-pid "$$" </dev/null >/dev/null 2>&1 &
fi
exec "$runtime" "$@"
