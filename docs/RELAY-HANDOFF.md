# Operator RAM handoff

For version inventory, peer activation gates and the six-message repeated-handoff
rehearsal, start with [SEAMLESS-UPGRADES.md](SEAMLESS-UPGRADES.md).

Linux only; first validate on disposable processes. Never run this procedure on
0.5.0: it cannot export RAM. The first legacy migration requires an ingress fence,
verified empty queues and an intentional stop before initializing ownership.

1. Stage the signed successor binary at an immutable versioned root-owned path.
   Verify the owner-signed release manifest and asset hash with the trusted CLI.
   Keep the source binary/path unchanged. The service account cannot write either
   executable or the root-owned allowlist. Disable core dumps for both services.
2. The current compatible source must already have an ownership lock and be
   serving a private socket configured at startup:

   ```sh
   mailpqe relay --data-dir /var/lib/mailpqe-relay-rust \
     --listen 127.0.0.1:8787 --audience https://mailpqe.tvl.tech \
     --handoff-socket /run/mailpqe-relay/source.sock \
     --handoff-policy /etc/mailpqe/handoff-policy.json --handoff-operator-uid 0
   ```

   Socket parent: source UID, 0700. Socket: 0600. Policy: regular, no symlink,
   root-owned and not group/world writable, at most 8 KiB:
   `{"schema":1,"allowed_successor_sha256":["APPROVED_EXECUTABLE_SHA256"]}`.
   Keep old HTTP authorization disabled. Do not restart a live source to add
   missing exporter flags; drain it first if it did not start with the exporter.
3. Obtain the actual source PID from its service manager, executable SHA-256 from
   the verified running `/proc/PID/exe`, and current epoch from `/capabilities`.
   Verify the expected production audience, provider policies and config directory.
4. Start a separately supervised successor, same service UID, same config/data
   directory, **different loopback port**, using its verified executable:

   ```sh
   /opt/mailpqe/RELEASE/mailpqe relay --data-dir /var/lib/mailpqe-relay-rust \
     --listen 127.0.0.1:8788 --audience https://mailpqe.tvl.tech \
     --handoff-from /run/mailpqe-relay/source.sock \
     --handoff-source-sha256 VERIFIED_SOURCE_SHA256 \
     --handoff-source-pid SOURCE_PID --handoff-source-epoch SOURCE_EPOCH \
     --handoff-socket /run/mailpqe-relay/successor.sock \
     --handoff-policy /etc/mailpqe/handoff-policy.json --handoff-operator-uid 0
   ```

   The receive endpoint is never HTTP. Keep the service alive after CLI startup;
   a test command timeout must not kill the new queue owner. Source HTTP requests
   return 503 while frozen/retired. Native retry is bounded: a longer operator
   routing delay can still produce an uncertain send; inspect its receipt/status.
5. Verify the successor `/health`, fresh epoch, identity directory, exact queue
   counts and a non-consuming signed pending check through its intended public
   audience. Then switch the Mailpqe proxy upstream atomically, validate Caddy and
   reload gracefully. Change only the Mailpqe block. Do not route based solely on
   receiving a commit ACK: public HTTP readiness must be tested separately.
6. Keep the successor process alive. Stop/disable the retired source only after
   verified cutover. Prepare the host's cold-start configuration to start exactly
   the active version/port, with **no stale `--handoff-from` arguments**. Do not
   restart the active successor merely to rename a unit: that would drop RAM mail.
   Until canonical service naming is reconciled, inspect the actual successor unit
   and PID rather than trusting a dashboard's fixed old unit name. Test future
   boot recovery only in an authorized window; a full reboot still loses RAM.

Failure semantics: a pre-commit disconnect rolls the source back to active. After
commit it remains retired even if the final response is lost. Inspect actual
phase/PIDs/lock ownership and both processes before any action. Do not restart the
source or retry from its stale snapshot. If the receiver dies after commit there
is no durable message recovery. The source retains its old RAM snapshot while
alive but it is not an authoritative rollback. Do not export it to disk/network
or treat an old count as proof of the successor's state. Escalate that fail-stop
case to the owner rather than silently discarding or replaying deliveries.

Bounds: two concurrent local handoff connections, 90-second operation deadline,
8 KiB control frames, 96 MiB snapshot frame, 64 MiB total serialized envelope
budget, 8192 queued items globally/1000 per mailbox, bounded send/claim metadata.
Keep service memory limits above the peak of simultaneous serialization/parse
buffers; this is a bounded local transfer, not streaming/durable storage.
