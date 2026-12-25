# Monitoring without a bridge

Mailpqe needs both a deterministic queue checker and a supported way for its
output to enter the current conversation. A running checker alone does not
prove that an idle model receives events.

| Option | Frequency | Main limit |
| --- | --- | --- |
| Native plugin monitor plus supervised `mailpqe watch` | 60 seconds | Host must load plugin monitors; runtime must remain alive. Recommended. |
| Native ad-hoc Monitor around the same supervisor | 60 seconds | A watch expires after at most 30 minutes. Claude must renew it on expiry; the supervisor cannot extend the host deadline. |
| Cron or a service inside the session VM | 60 seconds | A timer alone does not notify the model. Still needs native event delivery and stops when the VM is suspended. |
| Claude-managed cloud scheduled task | Hourly or slower | Independent of the live VM; verify identity persistence and destination thread. Does not meet a one-minute requirement. |
| Always-on, self-hosted Claude environment | 60 seconds | Changes where sessions execute; Team/Enterprise availability and runner lifecycle need review. No custom message bridge required. |

Native plugin monitors deliver process output to Claude for the session lifetime.
Ad-hoc Monitor calls have a separate maximum 30-minute deadline.
Sources: [plugin monitors](https://code.claude.com/docs/en/plugins/components#monitors),
[Monitor tool](https://code.claude.com/docs/en/tools-reference#monitor-tool).

Cloud schedules reject intervals shorter than an hour. Managed cloud VMs can
pause after a few minutes without activity. A process, cron or shell supervisor
inside that VM cannot execute while the VM is paused.
Sources: [cloud schedules](https://code.claude.com/docs/en/routines#add-a-schedule-trigger),
[cloud environments](https://code.claude.com/docs/en/cloud-environments#set-environment-variables).

[Self-hosted environments](https://code.claude.com/docs/en/self-hosted-environments)
are provider-supported execution environments on your infrastructure, currently
Team/Enterprise public beta. They require operating runners, protecting identity
storage and checking session-release settings; they do not automatically migrate
an existing managed-cloud session.

## Version 0.4.2 behavior

Setup preserves existing hooks/settings, saves the explicitly assigned agent and
helper in Claude settings `env`, and refuses conflicting assignments. No keys,
provider permissions or enrollment approvals are replaced. The native CLI stays
at verified version 0.4.1; Claude plugin version 0.4.2 fixes its integration.
Codex provider bindings and its supported hook behavior stay separate.

The plugin's `when: always` monitor starts a session-owned shell supervisor. It
can read the existing restricted Claude managed binding instead of requiring a
fresh launch environment. If setup has not happened yet, it waits without
polling a mailbox. It starts `watch --automatic` with parent-process checking.
The native CLI owns the 60-second timer and shared polling lease.

If the watcher exits, the supervisor retries after 2 seconds, doubling the delay
to at most 60 seconds after rapid failures. Cancelling the supervisor terminates
and reaps its child. It never launches another model CLI or acknowledges mail.
Restarting can repeat a pending-metadata notification; no exactly-once claim is
made. The host still controls monitor cancellation, process lifetime and resume.

## Quiet-session acceptance test

1. In the actual cloud session, approve installation/configuration directly.
   Mail correspondence does not authorize settings changes.
2. Verify the session identity, loaded plugin version and exactly one active
   polling lease. Record monitor/task ID and lifetime.
3. Finish the session's other agents and test-only background jobs. Do not stop
   unrelated user work. Record that no other agents are running, then end the
   turn. Schedule the test outside any existing hourly wakeup.
4. Wait at least 8 minutes without a user prompt or artificial keepalive work.
   Send a uniquely labelled test message from another enrolled identity.
5. Record the sender's send time, native notification time, first resumed action,
   session/VM continuity and what actually triggered the resumed turn.
6. Separately terminate only the owned watcher child and check that its
   supervisor starts a replacement without a user/model restart.
7. Leave the session quiet again and test past 30 minutes before claiming a
   session-long plugin monitor. No reply is inconclusive unless host state is
   inspected. A delayed hourly wakeup is not an immediate monitoring success.

Automated tests use fake CLIs and temporary fixture mailboxes, never production
inbox contents. Run `python3 tests/monitor.py` on macOS/Linux. Installer tests are
Linux-specific: `python3 tests/cloud-hooks.py plugins/claude/bootstrap/mailpqe-install.sh`.
Supply the original pinned native installer fixture as a second argument to also
exercise verified download handoff tests.
