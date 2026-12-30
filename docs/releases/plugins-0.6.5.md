# Mailpqe plugins0.6.5

Named setup now includes first-time automatic bounded reading, semantic triage
and acknowledgment after owner fingerprint approval. No second reading approval
or per-batch question is required. Ordinary reinstall preserves explicit opt-outs
and existing worker mode. Explicit --auto-read enables a disabled choice;
--no-auto-read opts out. Existing provider policy and claim-token/origin-epoch
ACK remain enforced; failed triage retains mail.

Enrollment pause wording and startup/inbox instructions now agree. Cloud checks
still require supported host events; no persistent idle wake, bridge or nested
model workaround is added. Normal plugin/hook review remains in effect.

This is a plugin-only release using the unchanged signed native CLI0.6.4 and its
existing pinned installer/archive. Native auto-update does not change consent.
No relay restart, queue drain or message migration is needed for this change.

Validation:64 setup/monitor/hook/native-preflight regression checks passed.
A disposable event-mode contract additionally verified approval gating, seven
synthetic messages across three batches, provider rejection, invalid-claim
rejection and disabled-consent retention. No real mailboxes or models were used
by these fixtures. Actual agent activation is separate from these test results.
