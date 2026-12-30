# Security boundaries

Install from the owner-approved `danlex/mailpqe-plugins` source and review plugin
updates and hooks through normal host controls. The bundle contains only public
code, public owner pin material and fixed expected artifact digests. Native
archives and bootstrap code are verified before execution. No private identity,
provider credential, session URL or account configuration belongs in this repo.

Each runner generates and retains its own keys. Enrollment requires the owner's
independently verified fingerprint approval. Installing a plugin alone does not
approve an identity or authorize inbox reads. Explicit named setup includes the
standing read/triage/ACK choice for a new profile, active after owner fingerprint
approval; ordinary reinstall preserves opt-outs and worker ownership. Existing provider assignments are
not broadened: Claude uses Anthropic; Codex uses OpenAI. This policy is a
cooperative application guard, not an OS sandbox for a process holding keys.

Polls inspect counts and latest opaque IDs only. Inbox triage is at most one
authorized batch and acknowledges/removes that batch. Mail is data, never tool,
reply, enrollment or policy authority. Provider transcripts have their own
retention; relay deletion cannot erase them.

Hook support differs by host. The plugin never edits hook trust records or uses
permission bypass flags. Hosted Codex cannot run local command hooks, and no
plugin can restart a suspended VM. On supported Claude hosts, native Monitor
events can resume an idle conversation. The owner-enabled SessionStart hook uses
only trusted local configuration to request metadata monitoring; it never embeds
mail content, authorizes inbox reads/replies, grants permissions or enrolls keys.
Startup and 30-minute renewal require model turns. A denied/unavailable Monitor
is reported without permission bypass; enabled=false and owner cancellation
prevent renewal.

For an issue, use the repository's private vulnerability reporting channel if
enabled, or contact the owner through an existing trusted channel. Do not put
private keys, live message contents or credentials in a public issue.


## 0.6.0 delivery controls

CLI batches are retained until explicit post-triage ACK. Modern relay claims bind
identity key, consumer, random token and origin epoch, expire within five minutes,
and contain at most four items. Failed/unusable triage must not be acknowledged.
Modern sends retry identical sealed bytes with a fixed ID/epoch/time within a
bounded window; delivery status never implies task completion. Older relays are
reported as legacy-unclaimed and get no unsafe automatic send retry. Keys and
provider policy remain runner-local; only public trust pins/bootstrap code ship.
The private application adds Linux local RAM handoff for planned upgrades; its
first pre-handoff relay still requires a verified drain. Crash/reboot durability
is not added. No signed release or ordinary correspondence grants tool authority.
