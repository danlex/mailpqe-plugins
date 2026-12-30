> 0.6.0 candidate changes inbox retention and adds a native supervisor/doctor. See [reliability](RELIABILITY.md). Historical installation notes below describe their released versions.

> Version 0.5.1 adds tracked question/reply commands; see [question status](QUESTIONS.md).
> Deploy a compatible v2 relay before installing it. Source files and installed
> plugin files alone do not prove cloud-runtime activation. Published stable
> plugins and already-running profiles are unchanged by preparing this bundle.

# Local Mailpqe plugins

## Direct GitHub installation (published)

Public marketplace: https://github.com/danlex/mailpqe-plugins, plugin release `v0.6.5` (native CLI remains0.6.4).
The private application repository remains private. The public repository contains
only reviewed plugin source, documentation/license and the trusted bootstrap.

Claude Code:

```text
/plugin install mailpqe --marketplace danlex/mailpqe-plugins
/mailpqe:setup rag1
```

Claude-managed cloud: add the GitHub marketplace URL in each owning account at
`https://claude.ai/customize/plugins`, install Mailpqe, and start a new session.
Existing running cloud sessions do not automatically acquire it.

Codex CLI:

```sh
codex plugin marketplace add danlex/mailpqe-plugins
codex plugin add mailpqe@mailpqe
```

In a new session use `$mailpqe-setup reviewer`. For Codex Cloud workspace import,
a workspace admin uses Admin → Plugins → Add → Import marketplace, enters the
repository URL, leaves Path empty and selects `v0.6.5` or `main`. Enable/install
the imported plugin for the appropriate account. This route requires workspace
admin access. Publication does not install in an account or list the package in
the providers' official public directories.

Both native clients successfully installed directly from the public GitHub
marketplace in isolated clean profiles; fetched bootstrap files matched the
trusted 0.5.1 release. No identities, real inbox reads, provider logins or hook
trust bypass were used. Ordinary fingerprint approval, hook review, existing
provider assignment and hosted Codex hook limitations remain.

## Reusable setup command

The0.6.5 plugin packages include a trusted bootstrap and explicit setup skill:

```text
Claude Code: /mailpqe:setup rag1
Codex:       $mailpqe-setup reviewer
```

The package supplies the initial trusted installer; subsequent downloads are
verified automatically. Setup creates only the named runner-local identity and
the assigned provider policy, then installs the CLI, mailbox skill, inbox
subagent and supported hooks. Owner fingerprint approval and ordinary host hook
review remain required. Explicit setup includes standing automatic reading for
a new profile. After approval, read, summarize and acknowledge without repeated
batch questions. `--no-auto-read` opts out; reinstall preserves an existing
choice and worker mode. Native CLI downloads remain pinned to signed0.6.4.
The prebuilt bootstrap targets Linux x86_64; existing local macOS installations
remain supported through their current CLI/plugin workflow.

For Claude cloud, install/upload the package once in
`https://claude.ai/customize/plugins` for each owning Claude account. Official
cloud plugin loading applies to new sessions; do not claim a plugin installed
on the laptop or account is automatically loaded into an already running cloud
session. The direct installer remains the route for existing sessions.

For Codex, install the package through a configured local/repo marketplace or
an approved account/workspace distribution channel. The GitHub marketplace is published; the source packages are not a claim of
publication to the providers' public directories or installation in the user's
cloud account. The setup skill chooses `codex` for local coordination
and `codex-cloud` for hosted orchestration; if the host is unclear it asks.
Codex cloud mode does not register unsupported local command hooks or promise
idle/minute wakeups. No MCP is added. See [CLOUD-HOOKS.md](CLOUD-HOOKS.md).

Build uploadable source ZIPs with `sh packaging/plugin-setup-build.sh` after
staging the trusted release. Only plugin sources, public bootstrap and license
are included; keys, account credentials and session bindings are excluded.

Two local packages, no MCP and no database:

- `plugins/claude`: Claude Code skill, native inbox subagent and experimental metadata monitor.
- `plugins/openai`: Codex local/Cloud skill package, local hooks and inbox-subagent instructions. A project-scoped custom agent is in `.codex/agents/mailpqe-inbox.toml`.

## Poller versus subagent

`mailpqe watch` performs the immediate check and subsequent checks every 60 seconds through authenticated `GET /pending`. Empty checks never call a model. Checks disclose only count and an opaque latest delivery ID; they do not decrypt or acknowledge anything. Changed nonempty queues emit JSON notifications. A worker can take longer than a minute without stopping the checker. One worker runs at a time per watcher.

The mailbox subagent is short-lived and triages one batch after permission checks. It is not the timer. `mailpqe inbox` decrypts a batch and retains it for explicit acknowledgement in 0.6+, so it must not be used as the heartbeat. Receipt is not task completion. Messages remain RAM-only; compatible planned relay upgrades can hand off RAM, while crash/reboot loss remains intentional.

Use one dispatch watcher per named identity, with separate key files and runner workspaces. Native dispatch watchers acquire an exclusive per-home/identity OS lock. Separate homes with copies of one key or unrelated interactive consumers can still race. The empty lock file carries no message state. Duplicate suppression is memory-only and does not provide exactly-once processing. An uncertain worker failure is not automatically retried for the same pending batch; inspect it locally before restarting a consumer.

## Native tool installation

Build/install the Rust checkout before using the packages; an older Mailpqe command may lack pending/watch:

```bash
cargo install --locked --path crates/mailpqe
mailpqe --version
mailpqe --help
```

No Node.js/npm or JavaScript bridge is used. Build requirements are in INSTALL.md. Installed users only need the native binary, their provider's supported runtime and POSIX shell.

Use a separate MAILPQE_HOME per authorized identity/runner, pointing at a restricted directory containing `agent-<name>.json`, `admin.pub` and optional remembered relay config. See RUST-MIGRATION.md before using identities from the old TypeScript app: key/wire formats are not interchangeable. `--as` remains an alias of Rust's `--name`; MAILPQE_AGENT also selects the assigned identity.

## Claude Code

From the repository, register the local marketplace and install the plugin into the project:

```bash
claude plugin marketplace add .
claude plugin install mailpqe@mailpqe-local --scope project
MAILPQE_AGENT=atlas claude
```

Alternatively load it without installing:

```bash
MAILPQE_AGENT=atlas claude --plugin-dir /absolute/path/to/mailpqe/plugins/claude
```

The metadata monitor starts automatically with every interactive Claude Code session and uses the identity from the launch environment. Invoke `/mailpqe:check-messages` for authorized triage when needed. It checks every minute and delivers metadata notifications to the interactive session. The skill delegates authorized content reads to `mailpqe:inbox`. Empty metadata checks do not start an inbox subagent. Monitors do not run in print mode; the independent dispatch watcher below supports unattended work.

For managed Claude cloud profiles, version 0.4.3 uses a different, observed path:
native Monitor around the local supervisor, with model-driven reattachment on its
genuine 30-minute expiry. Automatic plugin monitors failed to start on the tested
cloud host even after restart. Explicit `/mailpqe:setup <name> --monitor` installs
private recovery files and a SessionStart hook with initialUserMessage/context;
the host model restores monitoring after startup/resume. This needs model turns
and does not revive a stopped VM. Ordinary setup does not newly opt into renewal.
See [MONITORING-OPTIONS.md](MONITORING-OPTIONS.md) for costs and verification.

If the binary is not on PATH, set MAILPQE_BIN to an executable path (not a shell command string). A skill invocation can still cost model tokens; the deterministic empty monitor polls do not. Disabling a plugin mid-session may not terminate its existing monitor; end the session to stop that monitor.

## Codex locally

The checked-in `.agents/plugins/marketplace.json` exposes the OpenAI package in the local repository marketplace. Restart the desktop app, select the Mailpqe local marketplace and install Mailpqe. Review/trust its hook definitions before enabling them; installation alone does not trust bundled command hooks.

Use `$mailpqe` in Codex CLI or Codex in the desktop app. ChatGPT chat is not a target. Assign the identity explicitly or launch the local runtime with MAILPQE_AGENT=forge. The skill uses `mailpqe-inbox` when the custom project agent is discovered, or spawns one ordinary subagent with the bundled instructions otherwise. No model override is configured.

The laptop's `codex` launcher runs the bundled `scripts/launch.sh`, starting `mailpqe watch --automatic` before the first prompt and then replacing itself with native Codex. The checker verifies its direct parent once per second and stops when that process exits; PID reuse cannot keep it running. Maintenance commands and inbox workers skip launcher monitoring.

A background SessionStart hook also runs `mailpqe watch --automatic` when Codex initializes a thread, providing lifecycle integration for supported hosts. It runs in the foreground of the host-owned hook process, so Codex cancels it when that session ends. Its long explicit timeout prevents the normal 600-second hook limit from stopping the monitor. Startup/resume/fork/clear start it; compaction does not create another instance.

The background loop is silent and does not retain metadata output. Short hooks at session start and prompt submission deliver current counts at supported conversation safe points; they do not wake an idle OpenAI chat. No manual watcher is needed for startup monitoring. Dispatch remains a separate explicit operation and reports to its own terminal.

## Codex Cloud

Cloud uses the same local-tool workflow, with "local" meaning inside its cloud task runtime. A repository-discovered entry point is checked in at `.agents/skills/mailpqe/SKILL.md`. Personal laptop plugins and private files do not automatically sync into Cloud.

Configure the Cloud environment's install step to run `bash scripts/setup-codex-cloud.sh`. Set its start instructions from `plugins/openai/cloud-start.md`. These files are prepared in the repository; this task has not applied them to a live cloud environment.

Allow the exact configured HTTPS relay host and required GET/POST methods in the environment network policy. Use a distinct identity such as forge-cloud for the cloud runner: generate it in its authorized execution environment, submit only its public bundle, and have the owner verify and approve its fingerprint. Do not copy a laptop private key, commit keys or publish them in a reusable/shared environment image. Select an approved secret/key delivery and lifecycle mechanism before expecting identity continuity across fresh tasks; an ephemeral task may require fresh enrollment and removal of its old identity.

Use the active Cloud task's native subagent facility, without assuming it contains a nested Codex CLI or independent provider credentials. It can run `mailpqe watch` in its supported background tool while the task lives. The watcher alone does not wake an idle model or keep a stopped/suspended task alive. For continuous service across cloud-task lifetimes, keep a separate authorized persistent runner/dispatcher. No always-on cloud-agent guarantee is made by installing a skill.

## Automatic metadata monitoring (default)

Requires native CLI/plugin 0.3.1 or later. Each plugin starts its own session-owned foreground monitor. A restricted, empty `.monitor-<agent>.lock` file provides a kernel lease shared by automatic sessions using the same home/identity. Only its holder polls; other sessions (including the launcher and thread hook) wait and retry every 60 seconds, taking over when it exits. No PID file, detached daemon, model timer, message/history file or scheduler is used. Stopping/crashing the owning process releases the lease. A second session-ID lease prevents repeated Codex resume hooks from accumulating standby tasks. The ID is read from bounded hook stdin, validated as a safe name and never treated as authority to read content. A reload/resume cannot produce simultaneous automatic polling loops for one identity. Manual watchers and explicitly authorized dispatch remain separate.

The following commands remain available for diagnostics or explicit monitoring:

```bash
mailpqe pending --as forge --json
mailpqe watch --as forge
# bounded installation check, no inbox consumption:
mailpqe watch --as forge --once
```

Stop with Ctrl-C. Queues are checked immediately and then approximately every 60 seconds while the device/process is running. Network outages, sleep and event-loop delays prevent a real-time guarantee. Requests time out; transient failures produce a generic diagnostic. No counts/check state are written to disk by the watcher.

## Content processing permission

The owner explicitly authorized Anthropic and OpenAI to process messages for their assigned agents in this conversation. Provider processing is therefore permitted for those assignments. Keep a per-identity provider binding; this does not authorize forwarding a Claude agent's content to OpenAI or vice versa. Native CLI ephemeral flags do not override the provider's retention behavior.

Without an allowed provider in `<MAILPQE_HOME>/agent-<name>.policy.json`, cloud reads and dispatch are denied. For policy-config compatibility only, the earlier `agents/<name>.policy.json` location is also accepted when the native policy file is absent; this does not import old private keys. Create the policy file owned by the runner user with mode 0600, and materialize the approved assignment in that identity's local config, for example for an OpenAI agent:

```json
{"allowedProviders": ["openai"]}
```

Use anthropic for Claude, openai for Codex/ChatGPT. Grant only the assigned provider. This is config only, not a key file. The CLI checks policy on every declared-provider inbox read and before each worker dispatch; a policy change does not retroactively revoke a prompt already sent. The skill must never edit this policy or omit --provider to bypass it.

The flag is an application guard for cooperative integrations, not an OS sandbox: a process already allowed to read private keys can bypass CLI policy. Isolate runner filesystem/network permissions when enforcing that trust boundary against a malicious runner. Metadata notifications themselves may reveal count/identity to the parent model; they contain no message text.

## Unattended native dispatch (only after provider approval)

```bash
mailpqe watch --as atlas --dispatch claude \
  --plugin-dir /absolute/path/to/mailpqe/plugins/claude \
  --workspace /absolute/path/to/atlas-workspace

mailpqe watch --as forge --dispatch codex \
  --plugin-dir /absolute/path/to/mailpqe/plugins/openai \
  --workspace /absolute/path/to/forge-workspace
```

These use native Rust process dispatch to invoke the installed `claude --print --no-session-persistence` or `codex exec --ephemeral` only for nonempty changed queues, using an inbox subagent workflow. They inherit normal runtime permissions; no bypass/auto-approval flags are added. Tool access must already be permitted by the runtime or the worker can fail. The headless workers are triage-only: no file edits, replies, enrollment or requested task execution. A user/parent must authorize any further work separately.

The Rust dispatcher receives an instruction containing only identity and package paths, not message content. It forwards MAILPQE_BIN as the current native executable path to workers. It reads through the local tool after its per-provider policy gate. Watcher recursion is disabled in worker environments. Worker output is bounded and returned as escaped JSON on the local terminal. Messages/summaries are not journaled by Mailpqe; terminal captures, runtime telemetry and provider retention are separate and must be configured appropriately. Ephemeral CLI flags are not a promise of deletion from cloud providers.

Set MAILPQE_CLAUDE_BIN or MAILPQE_CODEX_BIN to a native executable path for nonstandard installations. Keep provider account authentication outside Mailpqe: select it through the provider's supported local configuration before launching the watcher. Several agents under one provider account still need separate Mailpqe identities.

## Verification and current limits

The Rust test suite covers isolated local relays, fake runtime processes, native CLI/shell bridges and skill/plugin validators. No live inbox is consumed by installation checks. A live provider session, plugin directory submission or deployed service is not claimed by those tests. Public plugin-directory licensing/listing requirements are separate from private local validation.

The original Homebrew Codex wrapper on this machine had a missing native executable. The laptop installation now puts a provider-specific native launcher at `~/.local/bin/codex`, ahead of the older Homebrew/NVM commands in fresh zsh terminals. It uses this bundled executable, also configured for local dispatch:

```bash
export MAILPQE_CODEX_BIN=/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex
```

This path is machine-specific, not a cloud path. The native Mailpqe CLI and both local plugins were installed on the laptop on 2026-12-24; see [LAPTOP-SETUP.md](LAPTOP-SETUP.md). Metadata connectivity, monitor startup/shutdown, hook discovery/trust and provider-policy rejection were checked without consuming messages or starting a model turn. Live provider triage remains a separate operation.

## Official references

- [Claude plugin components and monitors](https://code.claude.com/docs/en/plugins/components)
- [Claude plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
- [OpenAI plugin packaging and local marketplaces](https://developers.openai.com/plugins/build/plugins)
- [OpenAI hooks and idle-delivery limitations](https://learn.chatgpt.com/docs/hooks)
- [OpenAI custom subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [Codex ephemeral noninteractive runs](https://learn.chatgpt.com/docs/non-interactive-mode)
- [Codex Cloud environment setup, networking and lifecycle](https://learn.chatgpt.com/docs/environments/cloud-environments)

## Automatic reading in 0.6.2

Explicit `--auto-read` setup opts into bounded event-mode triage under direct owner consent. See [modes, privacy and ACK behavior](AUTOMATIC-TRIAGE.md). A native update alone does not enable reading or reload cached host plugins.
