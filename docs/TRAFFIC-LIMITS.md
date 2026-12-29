# Relay traffic and resource budgets

Native relay 0.6.4 enables admission by default. `relay --limits-file PATH` reads
an optional JSON policy before importing RAM ownership. The file must be regular,
single-linked, non-symlink, no more than 16 KiB, owned by root or the service user
and unwritable by other users. Unknown fields and invalid bounds stop startup.
The example is `packaging/limits/default.json`; no database or body history is added.

| Resource | Default |
| --- | --- |
| TCP connections | 32 |
| Normal requests in flight | 16 |
| Reserved read/ACK/metadata requests | 8 |
| Request rate per normal/control pool | 32/s, burst 64 |
| Authenticated identity rate | 8/s, burst 16 |
| Public enrollment rate | 1/s, burst 8 |
| Request body | 3 MiB; enrollment keeps its existing 16 KiB cap |
| Body read / full request deadline | 10s / 35s |
| TCP inactivity / absolute lifetime | 40s / 120s |
| New-message admission per mailbox | 16 MiB serialized envelope bytes |
| Growth pause at Linux resident memory | 256 MiB |

The actor budget is applied after ordinary signature verification. Actor counters
are bounded to 1024 active entries and live only in RAM. Normal/control pools are
separate; capabilities, directory, features, monitoring metadata and ACK routes
use the control pool, including the lookups needed to perform a real signed ACK.
This is bounded availability protection, not proof of fairness under an unlimited
network flood or a replacement for upstream network defenses.

Overload returns 429 with `Retry-After: 1`; body limits return 413 and request/body
deadlines return 408. Excess TCP connections are closed without processing a
request. Connection permits remain held while response bytes are sent, bounding
slow receivers as well as active handler futures. The finite connection lifetime
can require reconnection; clients must continue receipt reconciliation for any
uncertain send instead of inventing a fresh send ID.

Admission never evicts accepted messages, expires questions or changes ACK/task
semantics. Under memory pressure, new sends/enrollment pause while reads and ACKs
remain available. A mailbox already above a newly configured quota imports intact;
its later sends are refused until sufficient capacity is freed. Existing global
queue, envelope, claim and send-receipt bounds remain unchanged. Actual unplanned
host/process loss can still lose volatile mail.

The resident-memory probe is Linux-specific; portable connection/request/byte
budgets remain active elsewhere. This is not a claim that memory admission works
on a platform without a supported probe. Production CLI serving, `relay::serve`
and `relay::app` apply bounded defaults. The hidden `relay::routes` constructor
provides raw handlers for protocol fixtures and requires a separate admission
layer if embedded in an exposed application.

## Service and edge configuration

Apply `packaging/limits/relay-resource.conf` to the new relay successor, not by
restarting the current RAM owner. The suggested service budget uses 512 MiB
`MemoryHigh`, 1 GiB `MemoryMax`, no swapping, 80% of one CPU, 64 tasks and 4096
file descriptors. Keep headroom for response buffers and both sides of a planned
RAM handoff. MemoryMax is a last-resort boundary; it is not the primary mechanism
for shedding traffic. [systemd resource-control documentation](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html).

For Mailpqe's API route only, Caddy can enforce a 3 MiB body cap, upload/download
idle deadlines, bounded upstream connections and upstream transport deadlines.
Do not apply these API limits to release downloads or unrelated shared-host apps.
Validate the candidate using the actual installed Caddy before handoff. Per-route
`timeouts` is experimental and version-dependent; native budgets remain the
primary control. [Body limits](https://caddyserver.com/docs/caddyfile/directives/request_body)
and [per-route timeouts](https://caddyserver.com/docs/caddyfile/directives/timeouts).
