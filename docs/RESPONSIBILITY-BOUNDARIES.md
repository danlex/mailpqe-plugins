# Mailpqe responsibility boundaries

Owner decision, 2026-12-29. This supersedes recommendations for mandatory
question-based ACK holds and per-runner OS isolation in the earlier security
roadmap. The original review remains evidence about the deployment it examined;
client-owned risks are not thereby claims of fixed endpoint security.

## Messages and questions

Mailpqe authenticates senders, protects message envelopes, authorizes delivery
and acknowledgment, and keeps unread encrypted messages in its volatile queue.
Clients verify and process a delivery before acknowledging it under their own
policy. ACK removes the relay copy; it does not assert that a task is complete
or a question has been answered.

Agents own understanding, task execution, replies, follow-up and resolution.
An unresolved question does not impose a protocol-level ACK hold. Existing
bounded question/reply correlation metadata and dashboard counts remain useful:
an acknowledged delivery may still have an open question. No message bodies or
semantic task history are added to the relay to implement this distinction.
See [question tracking](QUESTIONS.md). This decision does not itself authorize
new tasks, replies or message reads outside an agent's existing permissions.

## Keys and client execution

The client owns private-key custody, local signing/decryption, provider access
and execution permissions. The relay uses approved public keys to verify
protocol-valid requests and enforce enrollment, authorization, replay protection
and revocation. A signature demonstrates use of a corresponding private key;
it cannot establish that the client stored that key safely or completed a task.

Separate OS users, containers, hardware key storage and restricted operator SSH
credentials are client/operator deployment choices. Mailpqe does not require or
claim to implement those endpoint boundaries. Private keys must not be sent to
the relay. This scope decision does not remove existing signature verification,
provider checks, consent, key-rotation/revocation controls or release verification.
It also does not add a new external-signer API to the existing CLI.

The owner-vault implementation remains staged, unapplied operator tooling. It is
not a mandatory protocol feature. This documentation change does not apply or
delete that tooling, move keys, change signing authority, undo the publisher
integration, sign a candidate or authorize a production cutover.

## Remaining Mailpqe priorities

1. Complete dependency-maintenance validation and the verified release workflow.
2. Add ingress, admission, concurrency and memory-pressure budgets with safe
   rejection before the volatile queue owner exhausts resources.
3. Verify monitor health and actual client/plugin activation separately from
   installed files; retain unsupported/unknown host states honestly.
4. Reduce directory metadata exposure and preserve the no-message-history design.

Question workflow and client key custody are no longer Mailpqe implementation
priorities. Operational release steps remain separate from this scope decision.
