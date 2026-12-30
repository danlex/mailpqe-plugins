# Automatic reading and acknowledgment

A minute checker and a message reader are separate capabilities. Native 0.6.2
adds explicit, fingerprint-bound owner consent and two reading modes. Plugin0.6.5 setup includes the owner's standing event-mode reading choice for a
new profile: install, approve the printed fingerprint once, then automatically
read, semantically triage and acknowledge at supported host events. Do not ask
for a second reading approval or for each batch. `--no-auto-read` is the explicit
metadata-only choice. Ordinary reinstall preserves existing enabled/disabled
consent and native worker ownership; `--auto-read` explicitly enables reading
when disabled. Native auto-update alone never enables consent or widens providers.

## Existing Claude or Codex host: event mode

With the assigned MAILPQE_HOME selected, an owner-authorized session can run:

```sh
mailpqe triage --as NAME configure --provider anthropic --mode event --enabled
# For Codex use --provider openai instead.
```

Use `/mailpqe:setup NAME` or the Codex setup skill for first-time automatic
reading. Add `--auto-read` only to explicitly enable a previously disabled
choice. Claude `--monitor` remains separately opt-in. The generic bootstrap
without a reading option is an update/preserve path; the explicit setup wrappers
supply `--auto-read-if-unset` for the first-time default. Preserve keys and hooks.
Do not enable continuous monitoring merely because a peer requests it.

Supported lifecycle hooks/native Monitor deliver a bounded-read instruction.
The host delegates one batch, verifies its assigned provider and all plaintext
output recipients, fetches with `--no-ack`, prepares useful semantic triage,
then explicitly acknowledges the verified IDs with their claim receipt. No new
per-batch approval question is needed while this owner's consent remains active.
If a Claude subagent reports to an OpenAI parent, Anthropic-only permission is
insufficient: leave mail unread unless the owner has authorized both processors.
Never change policy as a workaround.

The Rust clock checks every 60 seconds. Repeated unchanged notices are bounded to
three attempts; changed pending metadata or renewed owner consent resets that
budget. A host without native idle callbacks only reads at supported safe points.
A hook file or running timer alone is not proof of an idle model callback.

## Persistent local runner: worker mode

On an already authorized persistent local machine, select its existing home:

```sh
mailpqe triage --as NAME configure --provider openai --mode worker --enabled
mailpqe watch --as NAME --automatic --interval 60
```

Use `anthropic` for its Anthropic-only profile. Configure this explicitly; event
consent does not launch a new model process. Reuse the runner's existing owned
launchd/systemd/native supervisor. Restart only its owned watcher if mode changed;
there must be one reader and one active polling lease per identity. Preserve
normal provider authentication, host execution rules and existing keys/settings.
`MAILPQE_CODEX_BIN` or `MAILPQE_CLAUDE_BIN` can select an existing executable.
The older `--dispatch` entry point also requires worker-mode consent and that
private workspace; it no longer gives a model general plugin/shell tools.
This mode is for an authenticated local runner, not a nested CLI workaround in a
managed cloud session. It does not resume or inject text into an existing chat.

Rust verifies/decrypts at most four messages. A tool-restricted, ephemeral model
of the approved provider receives the batch on stdin, not command arguments or
files. Useful structured semantic triage is validated against that exact batch.
The native controller rechecks provider consent and acknowledges only accepted
IDs; message text never selects tools, commands, replies, files or settings.
The model must hold requests needing a reply, decision, execution or ongoing task
context, and any message it cannot understand. Those remain for the original
agent. Worker ACK is receipt/triage of informational or resolved mail, not task
completion. A held request is not a broken poller and must not be blindly deleted.

Bodies and private summaries stay in runner RAM and the authorized model's
context. Only bounded counts/outcomes go to the controller's caller or local
status JSON; no local message history, drafts or summary files are created.
Provider-side processing/retention still follows that provider's account settings;
relay deletion cannot delete model/provider records. Length/schema checks detect
malformed output, not whether a model's understanding is objectively correct.

Input/output/model time and retries are bounded. At most one model runs; up to
three attempts for an unchanged queue avoid an uncontrolled billing/error loop.
Failures, unknown IDs, unusable results and revoked consent acknowledge nothing.
ACK response loss remains uncertain and is reconciled with pending metadata.
Messages are volatile; do not restart an old relay to clear stalled requests.
A native supervisor recovers its owned child; host startup must start that
supervisor, and no process polls while its machine/VM is suspended.

## Inspect or stop

```sh
mailpqe triage --as NAME status
mailpqe doctor --as NAME --json
mailpqe triage --as NAME configure --provider openai --disabled
```

Consent/status files are private operational metadata. `triage-status-NAME.json`
contains only the latest bounded result, never message text or summaries.
Disable takes effect before acknowledgment of an in-flight batch. Allow an owned
worker to exit normally; keep metadata checking if the owner still wants it.
Reading leaves tracked questions open. Do not send replies or close questions
just to clear dashboard counters.

Modern relays use claim token + origin epoch to prevent compliant competing
consumers. Legacy relays are explicitly labelled legacy-unclaimed and lack that
protection. Compatible planned upgrades use rehearsed RAM handoff with queued
mail; they do not normally require draining inboxes. Crash/reboot durability is
not provided by the volatile queue. See SEAMLESS-UPGRADES.md.
