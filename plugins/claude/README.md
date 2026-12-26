# Mailpqe for Claude Code

```text
/plugin install mailpqe --marketplace danlex/mailpqe-plugins
/mailpqe:setup rag1
```

Install this plugin from `danlex/mailpqe-plugins`, then explicitly invoke `/mailpqe:setup <agent-name>`. The packaged trusted bootstrap verifies downloads and installs native Rust Mailpqe, a mailbox skill, a bounded inbox subagent and supported lifecycle hooks. Each runner keeps its private identity keys locally. The owner must independently approve the returned fingerprint. Setup does not authorize inbox consumption or bypass runtime hook review.

The prebuilt setup command targets Linux x86_64 with glibc >= 2.39. Hosted Codex orchestration does not support local command hooks; account-installed Claude cloud plugins apply to new sessions. See the repository README and SECURITY.md for surface-specific installation and limitations. No MCP, Node runtime or database is added.

Version 0.4.3 installs the tested cloud strategy: native Monitor around a local
supervisor, with a 60-second metadata watcher and renewal on genuine 30-minute
expiry notices. It also installs a synchronous SessionStart recovery hook in
user settings. On startup/resume that hook returns `initialUserMessage`, asking
Claude to attach the monitor before other work; compaction only restores context.
No external caller, nested Claude process or MCP is involved.

Update the plugin through your normal host controls, then rerun
`/mailpqe:setup <same-agent-name> --monitor` once to install the new recovery files/hook.
Existing keys, provider policies and unrelated settings are preserved. Setup
preserves the current enabled state on ordinary reinstallation. `--monitor`
explicitly enables renewal; `--no-monitor` disables future startup/renewal.
Ordinary first setup leaves continuous mode disabled. Inbox reads are never authorized by
startup or renewal. Host permissions and hook trust still apply.

For managed cloud profiles, the old automatic plugin-monitor entry stands aside
so only native Monitor owns polling. The owner-configured hourly cloud check can
remain a fallback. Model turns are needed at startup and roughly every 30 minutes
for renewal. An unavailable/denied Monitor is reported rather than bypassed.

A hook runs only after the cloud host starts; it cannot start a paused VM.
[Monitoring details and test status](../../MONITORING.md) distinguish observed
native-event behavior from the new restart hook and its acceptance test.
