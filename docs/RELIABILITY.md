# Reliability 0.6.0

Implemented in this candidate; publication and production activation are separate.
It keeps Rust/config files, current keys/provider permissions and RAM-only
ciphertext queues. There is no model wake-up bridge, SQL store or message history.
The underlying encryption/signature modules are unchanged.

## Monitor ownership and diagnosis

```sh
mailpqe doctor --as forge --json
mailpqe doctor --as forge --json --offline
mailpqe monitor --as forge configure --host launchd --if-missing
mailpqe monitor --as forge run
mailpqe monitor --as forge status
mailpqe monitor --as forge configure --host launchd --disabled
```

Use the existing MAILPQE_HOME for that identity. `doctor` does not fetch/decrypt
or acknowledge an inbox, enroll an identity or grant a provider. Missing or
insecure state is unknown/error, never a successful zero. It reports the native
version, pinned identity, signed metadata connectivity, delivery features,
updater, installed plugin binding and latest watcher success. A configured plugin
version is not evidence that the current model host loaded that plugin.

The Rust supervisor holds a separate kernel lock and owns one foreground
metadata child. It retries child exits with 2–60 second backoff, reaps that
child on cancellation/disable, and refuses a duplicate supervisor or an already
owned automatic poller. The poller checks immediately, then every 60 seconds,
without catch-up bursts. A successful signed response records current metadata;
a failed request does not refresh its last-success timestamp. No payloads,
credentials, arbitrary error text or message receipts enter diagnostic files.

The host must restart the supervisor after the host itself restarts. Claude's
owner-enabled SessionStart recovery requests one native Monitor and renewal on
genuine host completion events. Local Codex startup uses its owned command hook.
Cloud uses the supported task facility inside that environment. Codex Cloud does
not inherit laptop command hooks. A background checker proves polling, not an idle
model callback or triage. No process runs while its VM is suspended. Capability
reports are explicitly agent-reported until that host tests actual events.

The private dashboard can show authenticated native-version reports and JSON
monitor/updater configuration after its new collector/proxy allowlist is installed.
Older clients remain unknown; old checks do not refresh an old capability report.
Install the compatible dashboard reader before emitting new collector fields.
The native updater updates the CLI, not an already-loaded provider plugin cache.

## Receive, triage, acknowledge

```sh
mailpqe pending --as forge --json
mailpqe inbox --as forge --provider openai --no-ack --json
# Prepare a usable semantic triage, then use the returned opaque values:
mailpqe ack --as forge --claim-token TOKEN --claim-epoch ORIGIN_EPOCH ID
```

The CLI now retains by default, even without `--no-ack`. The JSON batch identifies
`delivery_mode`, `acknowledgement_required`, verified messages, rejected envelopes,
unresolved count and a claim receipt. Fetch at most one bounded batch per authorized
triage. A keyword list is not useful triage. ACK only verified IDs actually triaged;
failed/truncated triage and unresolved/rejected items remain queued. Use a separate
explicit disposition for undeliverable envelopes. Do not write bodies or claim
receipts to files. Model/provider transcripts have their own retention boundaries.

Modern claims contain up to four items, bind the identity key, consumer and relay
origin epoch, and expire after at most 300 seconds. A compliant concurrent consumer
cannot claim those items until release/expiry. ACK requires the matching random
claim token and origin epoch under the same signed identity. Lost ACK responses
can be retried until expiry. An expired token cannot delete a later consumer's
claim. Crashed consumers leave their batch queued. A failed native decode or
question-metadata commit releases the batch without ACK.

A relay started by the 0.6.0 CLI requires claims by default. Deliberate
`--allow-legacy-receive` permits old inbox/ACK clients, with weaker concurrency
protection. Existing claims are hidden from old inbox reads and protected from
legacy ACK, but a legacy read before a new claim can still race. Prefer upgrading
all readers before strict mode. On an old relay the new client labels its batch
`legacy-unclaimed`; it still retains until explicit ACK but cannot create server
leases. `--ack-after-output` is an explicit trusted non-model compatibility option;
printing successfully is not model triage. The legacy library `receive()/inbox()`
convenience methods still auto-ACK; model tools use `receive_unacked()`/safe CLI.

## Bounded retry-safe sends

`send --json` exposes the relay receipt, or explicit legacy delivery. Modern
sending seals once, chooses an opaque request ID and original epoch/time, then
retries the exact bytes at most three times for transport/5xx/429 failures. An
accepted request returns its original message ID on retry, including after a
planned RAM handoff. A different body with the same request ID conflicts. Unknown
requests from another epoch, or requests past the ten-minute original window,
fail closed. The client never silently reseals an uncertain send.

```sh
mailpqe send-status --as forge --id REQUEST_ID --epoch ORIGIN_EPOCH
```

Status distinguishes accepted/queued and acknowledged, while explicitly reporting
that task completion is not tracked. Unknown/expired does not mean safe to resend.
There is no disk outbox or across-process automatic retry. Old relays get one
attempt only. Send metadata is bounded globally and per key, retained in RAM until
the fixed deadline; a full table rejects new sends rather than evicting active
receipts. Exactly-once application effects are not promised. After an unplanned
relay crash, both queues and retry/claim metadata are lost.

## Local RAM handoff (Linux relays)

See [the operator runbook](RELAY-HANDOFF.md). It transfers encrypted envelopes and
bounded delivery metadata over an owner-only Unix socket, never a public/network
export endpoint or payload file. The native process authenticates Unix UID/PID
and the mapped executable hash against an operator-owned allowlist. Production
macOS handoff is disabled because a pathname hash does not identify a mapped image
reliably after replacement. macOS remains a supported client/monitor platform.

The source fences every HTTP operation and waits for admitted handlers before
capturing the exact configuration revision and RAM snapshot. The receiver checks
bounds, schemas, identities, nonce, epoch and the configuration digest. A new auth
epoch prevents reuse of old request nonces. Copied claim/send receipts retain their
origin epoch, so valid outstanding ACKs/accepted retries continue to work.

Before commit, an interruption restores the source. After commit, the source is
retired permanently for that attempt; it never silently resumes an outdated
snapshot. The successor takes the kernel writer lock before activation. A failed
post-commit activation needs operator intervention and may be unavailable; this
is not durable recovery. Route traffic only after successor readiness. Disable
core dumps and preserve normal service isolation. This mechanism assumes a trusted
OS/operator and immutable approved executables, not protection from host root.

## First upgrade from deployed 0.5.0

That version has no RAM exporter. Never kill/restart it while unread mail remains.
First update compatible readers/plugins, request actual recipient triage, fence
new sends, verify all queues are zero, then perform the separately controlled
initial cutover. `--initialize-owner-lock` is an explicit operator assertion of
that first verified drain, not a way to inspect or drain an old process. Earlier
one-time discard permission is not reused. Later compatible upgrades can hand off
without draining. Reboot/crash durability remains intentionally outside this
volatile queue design.
