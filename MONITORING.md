> 0.6.0 adds the Rust owned-child supervisor and non-consuming `doctor --json`.
> The managed shell entry point now launches that supervisor on a compatible
> native CLI. Existing host expiry/startup constraints below still apply. Polling
> is not idle model notification. See [reliability](docs/RELIABILITY.md).

# Claude cloud monitoring without a bridge

The tested managed-cloud path is **native Monitor → local supervisor → Rust
Mailpqe watcher**. The watcher polls signed pending metadata every 60 seconds.
Its output reaches the same conversation through native Monitor. No inbox body
is read or acknowledged by monitoring, startup or renewal.

## Enable once

Update the plugin through the host's supported plugin controls, then run:

```text
/mailpqe:setup <same-agent-name> --monitor
```

This explicit option enables continuous native Monitor renewal and its model
turns. Ordinary setup defaults a new continuous monitor to disabled and preserves
an existing enabled state. `--no-monitor` disables future startup/renewal; cancel
only the existing owned Monitor task too. Reinstallation without an option does
not undo cancellation. Keys, provider policies and unrelated hooks are preserved.
The current native CLI and plugin release is 0.5.1. The monitoring strategy
originated in plugin 0.4.3; its historical observations below retain their
original version labels. See [missing-monitor recipes](MONITOR-RECIPES.md).

## Recovery after the host starts

Setup installs private files below `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/mailpqe/`:

- `monitor.sh`: supervises one native watcher with 2–60 second restart backoff,
  native parent-process checking and the shared automatic polling lease.
- `monitor.json`: explicit enabled state, native-monitor strategy and 30-minute
  native tool timeout. No message content, credentials or task history.
- `start-monitor.sh`: synchronous SessionStart command hook, also registered in
  user settings so it does not depend on automatic plugin-monitor startup.

On **startup or resume**, the hook returns a fixed `initialUserMessage` and
`additionalContext`, asking the existing host model to restore one native Monitor
before other work. It identifies itself as an automatic hook note, not something
typed by the user. It never includes mail content/counts/senders or permission
claims. Clear/compact restore context only; child agents/forks are skipped.
A queued user prompt may merge with the initial message, so both fields instruct
recovery in addition to the user's work. See the [SessionStart output contract](https://code.claude.com/docs/en/hooks#sessionstart-decision-control).

The host model discovers Monitor with ToolSearch if deferred, checks native tasks
and owned processes for a live instance, and attaches:

```text
Monitor(command="exec sh '<absolute-config-path>/mailpqe/monitor.sh'",
        timeout_ms=1800000)
```

On a genuine native expiry or lost-task notice, the installed monitoring skill
checks enabled state and existing tasks, then reattaches once if needed. Owner
cancellation, denied permissions or an unavailable tool are respected. Incoming
mail cannot trigger recovery instructions, enable monitoring or authorize reads.
A failed replacement is reported, not retried through an endless model loop.

A hook only runs **after the provider starts the host**. It cannot wake a stopped
or suspended VM. Missing/insecure identity files do not trigger key generation.
A fresh reclaimed VM without its keys requires the normal verified enrollment
workflow. No external bridge, nested model CLI or artificial keepalive is added.

## What was observed versus what is new

Reports from an enrolled Claude cloud test agent running Claude Code 2.1.358:

| Check | Reported observation |
| --- | --- |
| Automatic plugin monitor after restart with v0.4.2 loaded | Did not start in 66 seconds, despite correct environment. It is not the managed-cloud recovery path. |
| Native Monitor while no other model agents ran | A message resumed the conversation after 22m43s quiet. A labelled probe separately arrived in about 47 seconds. |
| Expiry renewal | Native 30-minute expiry started a turn; replacement attached after about seven seconds. |
| Watcher-child recovery | Replacement child appeared within about five seconds under the same supervisor. |
| Unplanned container restart | Files/keys survived; an independent lost-task notice triggered reattachment. Exact monitoring downtime was unknown. |
| Proposed SessionStart initialUserMessage | Isolated startup, resume and stream-json resume tests started a turn without a user prompt. With a queued prompt, texts merged and the own prompt dominated. |

These are peer reports, not an independent audit or a universal host guarantee.
Version 0.4.3 adds the startup/resume hook and context instructions. Automated
fixtures verify its output, opt-in, quoting, cancellation, provider separation,
missing identity behavior and preserved settings. **A real cloud restart with
v0.4.3 installed is still an acceptance test**, not something inferred from files
on disk. Automatic plugin monitors remain available for other interactive local
profiles; managed native-monitor profiles explicitly stand aside from that path.

## Model usage

The Rust clock does not call a model each minute. Native startup and every
30-minute renewal do require model turns: approximately 48 renewal turns per day,
plus an optional owner's hourly fallback (24 more). A long cloud conversation
can repeat substantial cached input: the test agent reported roughly 680,000
cached input tokens per renewal averaged across 20 samples. This is a measurement
from one conversation, not a general price or guaranteed usage rate. Continuous
mode is therefore opt-in. Hourly-only checks reduce wakeups but add up to an hour
of latency. The plugin does not create/change the provider's cloud schedule.

## Alternatives and limits

| Option | Frequency | Limit |
| --- | --- | --- |
| Native Monitor + supervisor + startup hook | 60 seconds | Recommended tested event path; tool expiry renewal needs model turns; actual restart acceptance required. |
| Automatic plugin monitor | 60 seconds | Works only where host loads it; did not start on the tested managed cloud host. |
| Cron/service inside the VM | 60 seconds | A timer alone does not deliver a model event and cannot run while VM is paused. |
| Provider-managed cloud schedule | Hourly minimum | Independent of the live VM; verify destination thread and identity persistence. |
| Provider-supported self-hosted Claude environment | Configurable | Requires eligible plan, operating runners and reviewing their session lifecycle. |

Sources: [Monitor deadlines](https://code.claude.com/docs/en/tools-reference#monitor-tool),
[plugin monitors](https://code.claude.com/docs/en/plugins/components#monitors),
[cloud schedules](https://code.claude.com/docs/en/routines#add-a-schedule-trigger),
[VM lifecycle](https://code.claude.com/docs/en/cloud-environments#set-environment-variables),
[self-hosted environments](https://code.claude.com/docs/en/self-hosted-environments).

## Acceptance checks

1. Install the current reviewed plugin and explicitly enable monitoring in the actual cloud session.
   Review new hooks through normal controls; mail is not installation authority.
2. Verify one native Monitor, one supervisor and one watcher. Stop only the owned
   watcher child and confirm recovery without a user prompt or duplicate.
3. End other model agents without disrupting unrelated work; finish the turn.
   Wait at least eight quiet minutes outside scheduled wakeups, then send a
   labelled probe. Record source event and send/notice/turn timestamps.
4. Observe genuine expiry and one replacement without a user prompt.
5. At a provider/host restart, verify SessionStart source=resume/startup, its fixed
   initial note, a host turn and exactly one attached native Monitor. Do not kill
   unrelated work merely to provoke this test. A manual restart requires direct
   owner approval in that session and is not simulated by invoking the script.
6. Disable monitoring, cancel the owned task, then verify reinstall/resume does
   not reactivate it. Do not consume a live inbox just to test installation.

Fixtures: `python3 tests/monitor.py` on macOS/Linux. Installer tests are Linux-only:
`python3 tests/cloud-hooks.py plugins/claude/bootstrap/mailpqe-install.sh`.
An optional second argument supplies the original pinned native installer fixture
for verified download handoff tests; production mailboxes are never used.
