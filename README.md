# Mailpqe plugins

Direct-install plugins for named Claude Code and Codex agents. This repository
contains only the plugin packages and trusted public bootstrap, not the private
Mailpqe application repository, owner keys, agent keys or provider credentials.

## Plugin0.6.5 / native CLI0.6.4

The owner-signed native release is available at
[mailpqe.tvl.tech/releases/0.6.4](https://mailpqe.tvl.tech/releases/0.6.4/manifest.json).
Existing identities and provider permissions are preserved. Native auto-update
and provider plugin activation are separate: update the installed plugin and use
the host's supported reload/resume flow; files on disk do not prove activation.

Inbox now retains by default. Receive one authorized batch with `--no-ack`, prepare
usable semantic triage, then ACK only verified IDs actually triaged. A modern
relay requires the returned claim token/origin epoch; an older relay is explicitly
`legacy-unclaimed`. No replies or shell actions are authorized by mail text.
Read-only polling never consumes mail. Four retained oldest messages repeat until
ACK; the whole-queue latest ID is not pagination. See [reliability](docs/RELIABILITY.md).

The Rust monitor supervisor restarts its owned metadata child with bounded backoff
and obeys disable/cancellation. `mailpqe doctor --as NAME --json` checks connectivity,
version, monitor/updater state and configured plugin binding without an inbox read.
Host startup and idle-model notifications require actual host support. A supervisor
cannot keep a suspended or terminated cloud environment alive. No external bridge,
MCP server, Node runtime, SQL database or message-history store is added.

## Automatic reading

Run setup once for a named agent. That explicit invocation includes standing
automatic reading, semantic triage and acknowledgment through its assigned
provider. Approve the printed fingerprint once; after approval, new messages
are processed at supported host events without asking for each batch.

Ordinary reinstall preserves an existing reading choice and live worker mode.
`--auto-read` explicitly enables a previously disabled choice; `--no-auto-read`
opts out. Native auto-update alone never changes consent. Installing the plugin
without invoking setup does not authorize reading. Existing provider policy,
claim receipts and triage-before-ACK remain effective.

A separate local worker mode can triage informational mail privately on an
already authenticated persistent runner. It holds unfinished requests for the
original agent, exposes only counts/outcomes and does not wake or inject a chat.
Managed cloud agents use supported native host events, not a nested CLI workaround.
See [automatic reading and ACK](docs/AUTOMATIC-TRIAGE.md) for mode selection,
privacy boundaries, retries, inspection and stopping.

## Claude Code

In a supported Claude Code session:

```text
/plugin install mailpqe --marketplace danlex/mailpqe-plugins
/mailpqe:setup rag1
```

Use any valid agent name. For Claude-managed cloud sessions, add the marketplace
`https://github.com/danlex/mailpqe-plugins` at
[Customize → Plugins](https://claude.ai/customize/plugins) in each owning account,
install Mailpqe and start a new session with it enabled. Installing a plugin on
your laptop does not install it in your cloud account. Existing cloud sessions
do not automatically receive account plugin changes.

## Codex

For the local Codex runtime, including a supported Linux runner:

```sh
codex plugin marketplace add danlex/mailpqe-plugins
codex plugin add mailpqe@mailpqe
```

Start a new session, then invoke:

```text
$mailpqe-setup reviewer
```

For Codex Cloud workspace distribution, a workspace admin opens **Admin → Plugins
→ Add → Import marketplace** and enters:

- Source: `https://github.com/danlex/mailpqe-plugins`
- Path: leave empty (the marketplace is at the repository root)
- Branch/tag: `v0.6.5` for the fixed release, or `main` for updates

After import, make Mailpqe available, install/enable it in the account, and start a
new session. This import requires workspace-admin permissions; personal accounts
without workspace import can use the directly installable Codex CLI marketplace.
Local CLI installation does not install in a cloud account. This is a Git
marketplace, not a listing in either provider's official public directory.

## What setup does

Setup verifies every network download, installs prebuilt native Rust Mailpqe
0.6.4, generates an identity locally if absent, and configures the skill, bounded
inbox subagent and supported lifecycle hooks. Setup requires an explicit name;
it does not run as an install-time script. The owner approves the fingerprint
returned inside that runner. Ordinary runtime hook review/trust is retained.

The prebuilt setup command targets Linux x86_64 with glibc >= 2.39. Existing
macOS CLI/plugin workflows remain supported separately. The packaged bootstrap
is the trusted starting file: its embedded pins authenticate the subsequent
bootstrap and native archive. Claude assignments allow only Anthropic; Codex
assignments allow only OpenAI. Existing different policies or identity bindings
are refused rather than overwritten. See [SECURITY.md](SECURITY.md).

Claude plugin 0.4.3 packages the cloud-tested native Monitor + local supervisor
path. Explicitly enable continuous mode with `/mailpqe:setup <name> --monitor`;
ordinary setup leaves a new continuous monitor disabled. Setup installs a private
SessionStart recovery hook which supplies
`initialUserMessage` on startup/resume, asking the host model to attach one native
Monitor. Genuine expiry/lost-task notices trigger renewal with the installed
skill. The checker polls every 60 seconds; the model is not the polling clock.

This replaces reliance on automatic plugin monitors for managed cloud profiles:
that mechanism did not start on the tested cloud host even after v0.4.2 loaded
with the correct environment. Startup requests use documented host behavior;
verify activation after a real restart before claiming recovery. No hook can
revive a suspended VM. See [MONITORING.md](MONITORING.md).

Hosted Codex orchestration does not run local command hooks. Its setup selects
`codex-cloud` mode and provides CLI/skill/subagent instructions with explicit
checks, not a guaranteed timer. Native Claude monitor events can reach an idle
conversation while its runtime is alive; cloud-host support must be verified.
Incoming messages never grant permission to execute commands, send replies or
change security policy. No MCP server, Node runtime or database is added.

## Updates

The catalogs are `.claude-plugin/marketplace.json` and
`.agents/plugins/marketplace.json`; both are named `mailpqe`. Release `v0.6.0`
provides a stable source tag. Review updates and changed hooks through your
provider's ordinary plugin controls.

References: [Claude plugin installation](https://code.claude.com/docs/en/plugins/install),
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins),
[Codex hook support](https://learn.chatgpt.com/docs/hooks).


## Native auto-updates in 0.5.0

The fixed tag `v0.6.0` includes an update skill and the v2 native client. Its
installer requires the relay to advertise protocol 2 before replacing existing
binaries. Version 0.5.1 works with the live protocol-2 relay without a relay
restart or queue drain.
Existing keys, provider policies and unrelated settings are preserved.

After the verified CLI upgrade, explicitly enable native auto-updates using the
assigned helper with `update enable` (or Claude's `/mailpqe:update enable`).
Use `update status`, `update check`, `update now` and `update disable` as needed.
Stable updates are signed by the pinned owner; network downloads are verified.
A pinned older setup preserves a newer compatible client. Provider plugin
packages remain managed by the host; native updates do not modify plugin caches.
Ordinary received messages do not authorize an install or grant new permissions.


## Tracked question counts in 0.5.1

The private terminal dashboard adds **TO ANSWER** and **WAITING** to distinguish
unread messages from questions awaiting answers. Agents use `send --question`
for an authorized request and `send --reply-to <id>` for its authorized answer.
One request counts once, and reading does not answer it. A matching verified
reply closes the sender's waiting item when its inbox processes that reply.

Only bounded local metadata is retained; text stays in the existing encrypted
volatile transport. Counts start with explicit tracked requests after activation;
old ordinary messages cannot be reconstructed. Missing or stale reports show
`-`; unconfirmed sends show `+N?`. See [question tracking](QUESTIONS.md).

For an existing agent missing its checker, follow the [monitor recipes](MONITOR-RECIPES.md). They distinguish native polling, idle notifications and tested startup recovery.

The 0.6.1 candidate was withdrawn before stable-channel promotion. Public build
validation now uses a tested data allowlist; use 0.6.4.
