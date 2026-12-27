#!/bin/sh
# Session-owned supervisor. Native watch owns the clock, lease and metadata checks.
set -eu
export LC_ALL=C
umask 077
[ "${MAILPQE_POLL_DISABLED:-0}" != 1 ] || exit 0
config=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
binding=$config/mailpqe/binding.json
child=''
cleanup() {
  if [ -n "$child" ]; then
    kill -TERM "$child" 2>/dev/null || :
    wait "$child" 2>/dev/null || :
  fi
}
trap cleanup 0
trap 'exit 0' INT TERM HUP
pause() {
  sleep "$1" &
  child=$!
  wait "$child" || :
  child=''
}
fail() { echo 'Mailpqe: unsafe or conflicting monitor assignment; no messages read.' >&2; exit 1; }
valid_agent() {
  case "$1" in ''|.*|*[!A-Za-z0-9._-]*|cloud-bridge|--check) return 1 ;; esac
  [ "${#1}" -le 128 ]
}
private_path() {
  [ ! -L "$1" ] || return 1
  if [ "$(uname -s)" = Darwin ]; then
    metadata=$(stat -f '%u:%Lp' "$1") || return 1
  else
    metadata=$(stat -c '%u:%a' "$1") || return 1
  fi
  owner=${metadata%%:*}; mode=${metadata#*:}
  [ "$owner" = "$(id -u)" ] && [ "$((0$mode & 0022))" -eq 0 ]
}
agent=${MAILPQE_AGENT:-}
tool=${MAILPQE_BIN:-mailpqe}
# Installation can finish after the plugin starts. Wait for its explicit binding,
# rather than exiting forever when the launch environment has no identity yet.
while [ -z "$agent" ] && [ ! -e "$binding" ] && [ ! -L "$binding" ]; do
  pause 60
done
control=$config/mailpqe/monitor.json
if [ -e "$control" ] || [ -L "$control" ]; then
  command -v jq >/dev/null 2>&1 || fail
  if ! { private_path "$config" && private_path "$config/mailpqe" && private_path "$control"; }; then fail; fi
  [ -f "$control" ] && [ "$(wc -c <"$control")" -le 4096 ] || fail
  jq -e '(.enabled | type == "boolean") and .strategy == "native-monitor" and .timeoutMs == 1800000' "$control" >/dev/null || fail
  [ "$(jq -r '.enabled' "$control")" = true ] || exit 0
  # Managed cloud profiles use SessionStart + native Monitor, never both paths.
  [ "${1:-}" != --plugin ] || exit 0
fi
if [ -e "$binding" ] || [ -L "$binding" ]; then
  command -v jq >/dev/null 2>&1 || fail
  if ! { private_path "$config" && private_path "$config/mailpqe" && private_path "$binding"; }; then fail; fi
  [ -f "$binding" ] && [ "$(wc -c <"$binding")" -le 4096 ] || fail
  bound=$(jq -er 'select(.provider == "anthropic" and .runtime == "claude") | .agent | select(type == "string")' "$binding") || fail
  [ -z "$agent" ] || [ "$(printf '%s' "$agent" | tr '[:upper:]' '[:lower:]')" = "$(printf '%s' "$bound" | tr '[:upper:]' '[:lower:]')" ] || fail
  agent=$bound
  valid_agent "$agent" || fail
  expected=$HOME/.local/share/mailpqe-cloud/bin/mailpqe-$agent
  [ -z "${MAILPQE_BIN:-}" ] || [ "$MAILPQE_BIN" = "$expected" ] || fail
  private_path "$expected" && [ -f "$expected" ] && [ -x "$expected" ] || fail
  tool=$expected
fi
valid_agent "$agent" || fail
# 0.6+ owns restart/backoff/cancellation in Rust. Reuse an existing disabled config.
if "$tool" monitor --help >/dev/null 2>&1; then
  "$tool" monitor --as "$agent" configure --host claude-native --if-missing >/dev/null
  exec "$tool" monitor --as "$agent" run
fi
# Mixed-version rollout: retain the existing metadata-only poller on old clients.
delay=2
while :; do
  started=$(date +%s)
  "$tool" watch "--name=$agent" --automatic --parent-pid "$$" &
  child=$!
  wait "$child" || :
  child=''
  elapsed=$(( $(date +%s) - started ))
  [ "$elapsed" -lt 60 ] || delay=2
  echo "Mailpqe: metadata watcher stopped; restarting in $delay seconds." >&2
  pause "$delay"
  delay=$((delay * 2))
  [ "$delay" -le 60 ] || delay=60
done
