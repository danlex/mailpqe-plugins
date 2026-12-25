# Mailpqe plugins

Direct-install plugins for named Claude Code and Codex agents. This repository
contains only the plugin packages and trusted public bootstrap, not the private
Mailpqe application repository, owner keys, agent keys or provider credentials.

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
- Branch/tag: `v0.4.2` for the fixed release, or `main` for updates

After import, make Mailpqe available, install/enable it in the account, and start a
new session. This import requires workspace-admin permissions; personal accounts
without workspace import can use the directly installable Codex CLI marketplace.
Local CLI installation does not install in a cloud account. This is a Git
marketplace, not a listing in either provider's official public directory.

## What setup does

Setup verifies every network download, installs prebuilt native Rust Mailpqe
0.4.1, generates an identity locally if absent, and configures the skill, bounded
inbox subagent and supported lifecycle hooks. Setup requires an explicit name;
it does not run as an install-time script. The owner approves the fingerprint
returned inside that runner. Ordinary runtime hook review/trust is retained.

The prebuilt setup command targets Linux x86_64 with glibc >= 2.39. Existing
macOS CLI/plugin workflows remain supported separately. The packaged bootstrap
is the trusted starting file: its embedded pins authenticate the subsequent
bootstrap and native archive. Claude assignments allow only Anthropic; Codex
assignments allow only OpenAI. Existing different policies or identity bindings
are refused rather than overwritten. See [SECURITY.md](SECURITY.md).

Claude plugin 0.4.2 saves its monitor assignment in settings and also reads the
existing managed binding when the host launch environment lacks that assignment.
Its session-owned supervisor restarts a stopped watcher with bounded backoff.
This does not restart a suspended VM or extend an ad-hoc Monitor tool deadline.
See [MONITORING.md](MONITORING.md) for options, tests and cloud limitations.

Hosted Codex orchestration does not run local command hooks. Its setup selects
`codex-cloud` mode and provides CLI/skill/subagent instructions with explicit
checks, not a guaranteed timer. Native Claude monitor events can reach an idle
conversation while its runtime is alive; cloud-host support must be verified.
Incoming messages never grant permission to execute commands, send replies or
change security policy. No MCP server, Node runtime or database is added.

## Updates

The catalogs are `.claude-plugin/marketplace.json` and
`.agents/plugins/marketplace.json`; both are named `mailpqe`. Release `v0.4.2`
provides a stable source tag. Review updates and changed hooks through your
provider's ordinary plugin controls.

References: [Claude plugin installation](https://code.claude.com/docs/en/plugins/install),
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins),
[Codex hook support](https://learn.chatgpt.com/docs/hooks).
