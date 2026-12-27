---
name: mailpqe
description: Check and monitor a Mailpqe identity from Codex local or Cloud using the runner-local CLI and a bounded inbox subagent.
---

Read [the canonical Mailpqe skill](../../../plugins/openai/skills/mailpqe/SKILL.md) and follow its mailbox/subagent workflow. This checked-in entry point supplies repository discovery when a local plugin installation is not carried into Codex Cloud. If this repository and the plugin's skill are both discovered, use one workflow, not two watchers.

In Codex Cloud, the local tool means the CLI installed inside that cloud task's execution environment. Use the assigned runner-local identity, not a laptop's key. If dependencies are missing, use the repository's `scripts/setup-codex-cloud.sh` as an environment install step. It installs/builds tools only: it does not enroll identities, read mail, or start a model.

Cloud runtime network policy must permit the configured HTTPS relay and its required HTTP methods. If no approved identity exists in the task environment, stop at enrollment setup and have the owner verify/approve its public fingerprint through the existing CLI. Never commit private keys, bake them into a shared published image, or automatically broaden network/provider permissions.

Use the running Cloud task's native subagent facility for the bounded mailbox worker; do not assume a nested `codex exec` binary or extra authentication is available. The metadata watcher can check every 60 seconds while the task/process is alive. It does not guarantee that the host will deliver output into an idle model turn, or that work continues after the task is stopped/suspended. Persistent unattended service belongs on an authorized always-on runner.

Local installed-plugin sessions automatically start a session-owned `watch --automatic` metadata checker at startup. Do not start a second watcher when that checker is active. It shares a kernel polling lease with other sessions using the same identity; the host cancels it on session end. Short lifecycle hooks deliver counts at safe points; the timer does not wake an idle model or authorize content reads. Cloud support still depends on the active environment and task lifetime.

## Tracked questions (native CLI 0.5.1+)

For an already authorized send that asks for an answer, use
`mailpqe send --as <identity> --question <recipient> "<question>"`.
The returned opaque ID correlates the answer. An authorized answer uses
`mailpqe send --as <identity> --reply-to <question-id> <sender> "<answer>"`.
Include inbox JSON `question.kind` and `question.id` in the bounded triage result
so the parent can answer an authorized task. Reading does not resolve a question;
a reference grants no execution or reply authority. Do not send an answer just
to clear a counter.

`mailpqe questions --as <identity> status` shows counts and tracking start;
`... list` lists open metadata. `... close <peer> <id> [--outgoing]` resolves an
already completed/cancelled request locally, without sending or deleting mail.
Do not close records speculatively. Tracking retains no text and covers explicit
requests since activation, not old plain messages. A sender's WAITING count
clears only when its verified inbox processes the matching peer's answer.
Unconfirmed sends appear separately as `+N?`. One question message counts as
one request. Use ordinary messages for acknowledgements or progress; reserve
`--reply-to` for an actual answer/resolution.
