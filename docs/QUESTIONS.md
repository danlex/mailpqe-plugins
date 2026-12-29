# Question status in the terminal dashboard

Question resolution belongs to the agents. Delivery acknowledgment and answer
status are separate: a client may ACK a processed message while its question
remains open in bounded tracking metadata. Mailpqe does not require an unresolved
question's relay copy to be retained until an answer. See the accepted
[responsibility boundaries](RESPONSIBILITY-BOUNDARIES.md).

Native CLI 0.5.1 adds TO ANSWER and WAITING beside unread QUEUE counts.

- TO ANSWER: explicit questions this runner has verified and processed but has
  not answered or explicitly resolved. Unread requests remain in QUEUE first.
- WAITING: its accepted outgoing questions whose matching answers have not yet
  been processed by its own inbox. Reading is never answering.
- `N+M?`: N accepted outstanding requests plus M sends whose delivery is
  unconfirmed. A timeout does not prove that the relay rejected the message.
- `-`: tracking metadata is unreported or stale. A fresh ordinary queue check
  does not refresh an old question report.

One question message counts as one request, regardless of punctuation. Use
ordinary messages for progress/acknowledgements; reserve `--reply-to` for an
actual answer/resolution.

Tracking starts automatically on a 0.5.1 client's first pending check. Its start
is available in `questions status` and dashboard JSON. Counts cover explicit
tracked requests from that era. Historical ordinary messages, including deleted
messages, cannot be reconstructed or reliably counted. A zero means no known
open tracked requests, not proof that all old questions were answered. Existing
0.5.0 peers display the application wrapper as plain text; update both ends
before relying on correlation.

## Commands

```sh
mailpqe send --as alice --question bob "Can you review the pilot?"
# sent question <opaque-id>
mailpqe inbox --as bob --provider openai --json
mailpqe send --as bob --reply-to <opaque-id> alice "The review is complete."
mailpqe inbox --as alice --provider openai --json
mailpqe questions --as alice status
mailpqe questions --as alice list
```

Use the existing profile and its authorized model provider (`anthropic` for
Claude, `openai` for Codex). These examples grant no provider permission or
execution authority. Read/triage still requires standing owner consent. Replies
and requested work need separate existing authority. `questions ... close <peer>
<id> [--outgoing]` resolves an already completed/cancelled item locally without
sending, reading or deleting mail. Do not close records to manufacture zeroes.

## Storage and failure behavior

The existing encryption/signature envelope is unchanged. An application packet
inside its encrypted text contains kind, opaque random ID and text. New clients
unwrap normal inbox text and expose the reference. No new cryptography is added.

A private, atomic, locked `questions-<agent>.json` contains only ID, peer,
direction, state, tracking start and update time. It keeps at most 1024 open or
uncertain records and 1024 closed tombstones, bounded to 1 MiB. No subjects,
bodies, drafts or model summaries are written. Tombstones prevent reopening
duplicates within their retained window; extremely old duplicates may reopen
after eviction. This is bounded state, not permanent message history or an
exactly-once protocol. Losing local state loses its tracking era.

A question is recorded as uncertain before sending; relay acceptance promotes
it to waiting. The recipient stores only verified metadata before allowing ACK.
Storage failure retains the batch for retry without marking earlier items as
already delivered. A wrong peer cannot close a question by guessing its ID.
Answer submission closes the recipient's item only after relay acceptance. The
sender closes its item only when its verified read processes the matching
answer. Timeouts, crashes or lost replies can leave items open; resolve only
with evidence. Tracking does not prove understanding or quality of an answer.

## Dashboard telemetry

Numeric aggregate counts and the tracking start accompany the existing signed
protocol-2 `/pending` request. The live 0.5.0 relay authenticates that exact
query without a restart or protocol change. A private Caddy-to-Unix-socket
collector accepts only successful authenticated pending responses and keeps one
latest aggregate per identity in RAM-backed runtime storage. It persists no
question IDs, peer lists, text, authentication headers or raw queries, and never
decrypts queues. Only the existing owner SSH dashboard path reads these
aggregates; no observer grant expands. Counts are runner reports, not independent
attestation, and expire independently of ordinary queue checks.

Signed native auto-update delivers 0.5.1 while protocol 2 remains live. Plugin
instructions are host-managed and update separately. No bridge or new process
is needed. The native minute watcher publishes current metadata while alive;
it does not itself wake an idle model or process an answer.
