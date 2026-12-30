# Native client auto-updates

The native updater dates from 0.5.0; stable adapters and setup defaults are in 0.6.6. Publication and live enablement are separate steps.
The installer checks for a v2 relay before replacing any existing native client.
Publishing does not start a suspended VM or switch the host-loaded plugin.
Enabled running clients check the signed release channel automatically.

From native 0.6.6, explicit cloud enrollment/setup enables stable updates when
no previous update choice exists. Reinstall preserves disabled updates. Existing
opted-in clients adopt the signed release automatically; they do not need a new
plugin installation for each native release.

For an older approved profile that has never opted in, enable once:

```sh
mailpqe update enable
mailpqe update status
```

In cloud runners use the existing assigned helper, for example
`~/.local/share/mailpqe-cloud/bin/mailpqe-bm77 update enable`. It selects the
existing profile and trusted public owner pin; no identity regeneration or new
approval is required. Claude's packaged `/mailpqe:update enable` skill performs
the same action. Codex can use the packaged update skill with its assigned helper.

Client activity and the existing metadata watcher's timer launch a bounded
updater subprocess when due, at most hourly. No model invocation, extra daemon,
bridge or inbox read is used. Configuration and update state survive restart.
After a restart the existing hooks/monitor must be running as before; stopped or
suspended VMs cannot check. A terminal-only client that is never invoked and has
no live watcher checks on its next invocation, rather than while fully stopped.
Network failures leave the installed executable intact and retry next hour.
`status` reports the last check and error. The background checker never loads
identity private keys.

```sh
mailpqe update check   # verify availability; do not install
mailpqe update now     # immediate verified client update
mailpqe update disable
```

`disable` stops future automatic checks; a commit already in progress may finish.
`now` is an explicit manual request and also works with automatic checks disabled.
Stable excludes prereleases. Testing preview needs explicit
`mailpqe update enable --channel preview` on a fresh dedicated candidate install;
changing an established installation's owner/source/channel requires explicit
migration rather than resetting its persisted update trust or rollback state.

# What gets updated

The selected native client executable inside the user's home is replaced.
From 0.6.6, known managed cloud launchers are migrated to a stable ABI after
an enabled updater verifies the running release. The compiled adapters carry
hook/recovery behavior inside the owner-signed executable. Migration requires
the exact known helper, existing profile/provider binding, private paths and
an installation lock. Customized scripts, symlinks and conflicting bindings are
preserved. The launcher contains only the assigned helper path and an ABI action;
future native versions reuse it unchanged.

Keys, provider policies, reading consent, monitoring enablement, hook settings,
provider plugin caches and project files are preserved. Normal host permission
or hook review still applies; this mechanism does not create host trust records. A private
lock serializes updates across profiles sharing the executable. A staged binary
is hash-verified and probed for exact version before atomic replacement. There
are no downloaded shell hooks in the update path. A filesystem error after
rename can leave the verified new binary installed with an error status; inspect
`--version` before recovery. No automatic downgrade is attempted.

An idle metadata-only watcher re-execs the verified replacement
on its next metadata tick, preserving PID, arguments and supervisor stdout. A
watcher started with `--hook-session` retains its existing process until normal
session restart. An in-flight reader completes before adoption. Its original
stdin must not be replayed. A 0.6.6+ owned Rust supervisor receives an idle
update-ready exit and re-execs the verified replacement before starting one
new watcher. Cancellation/disabled settings still stop recovery. During the
initial upgrade an older supervisor may remain until normal task renewal. Other commands
finish normally and subsequent invocations use the new binary.

`mailpqe adapter contract` reports ABI 1 and the native behavior version.
`adapter run check|monitor|startup` executes only compiled allowlisted scripts;
there is no remote shell string or downloaded script in this update path.
`update enable --if-missing` is the idempotent setup operation.

For routine releases, packaging leaves the stable provider plugin unchanged.
A bootstrap/ABI change alone uses `prepare-candidate.py --refresh-plugin` and
requires its own review. Plugin package versions and activation remain controlled by Claude/Codex's plugin manager and trusted setup workflow.
The binary updater never modifies provider-managed plugin caches. An older
candidate plugin/native installer checks version compatibility and preserves an
already newer client. Existing published v0.4.x installers cannot be retrofitted.

Do not enable on an executable shared with a production relay. Relay commands
never launch updates or restart services. A protocol mismatch leaves the client
unchanged. This update profile admits protocol 2 only; changing protocol requires
a manually coordinated client/relay upgrade and drained maintenance window.
Native update support is
Linux x86_64 and macOS ARM64, matching the release packages.

# Distribution and verification

`/release-channels/stable.json` (or preview) is owner-signed metadata containing
schema, channel, monotonic sequence, version, manifest SHA-256, issue/expiry times
and required relay protocol. Its domain is `mailpqe/update-channel/v1` followed by
NUL and compact ordered serde JSON. It uses the existing required hybrid signer.
The manifest is independently owner-signed with the existing release domain.
Raw assets `mailpqe-VERSION-x86_64-linux` / `mailpqe-VERSION-arm64-darwin` have
hashes in that manifest, avoiding archive extraction in the updater.

The client pins the owner locally, requires HTTPS outside loopback, refuses
redirects, bounds metadata to 64 KiB and native bytes to 64 MiB, and uses request
and probe timeouts. Monotonic sequence/version state and expiry reject stale or
conflicting metadata. This state cannot protect against an attacker controlling
the client account/filesystem or its clock and backups. Clock rollback beyond
five minutes relative to the last verification is refused. No automatic root-key
replacement or downgrade/rollback command is provided.

Expiry is at most seven days. The publisher must refresh expiring channel
metadata even if no new binary is released. Expired metadata reports an error;
it cannot promise that a newer release is absent. Signing stays on the owner's
device; no owner private key belongs on the public server. Offline-root role
separation/threshold publication and full TUF interoperability are future work.
The [TUF specification](https://theupdateframework.github.io/specification/latest/)
informs the expiry, rollback and target-binding requirements; this small
owner-signed update profile does not claim full TUF compliance.

# Publisher workflow

1. Build/test both platforms and prepare/sign the complete release directory.
2. Verify it with the already trusted owner public pin.
3. Sign a channel descriptor on the owner device with a sequence larger than the
   last published value. For this prerelease select preview:

```sh
mailpqe update sign-channel --directory ./dist \
  --owner-home /absolute/private/owner-profile --channel preview \
  --sequence 1 --valid-hours 168 --output ./preview.json
```

4. Configure the static channel route before the site catch-all; an example is
   `packaging/update-channels.caddy.example` and uses only public metadata.
   Upload immutable release assets/manifest first under `/releases/VERSION/`.
   Verify their served hashes. Atomically replace `/release-channels/preview.json`
   last. A stable version uses stable instead. Renew the descriptor before expiry
   with a higher sequence and the same release manifest hash if unchanged.
5. Test using dedicated clients; no production inbox or identity is a fixture.

Preparation does not publish endpoints or enable existing installations. The
first RC CLI requires a v2 relay; never bootstrap it into current v1 production
by enabling updates ahead of a planned migration.


# Automatic channel freshness on the owner laptop

The production publisher uses `packaging/refresh-channel.py` through an owner
LaunchAgent once per day. It verifies the pinned native publisher and the
already owner-signed release manifest/assets before signing a fresh, seven-day
stable descriptor. The root private key stays in the existing owner profile on
the laptop; no signing key is installed on the droplet. This does not claim that
this development account is isolated from model-controlled local tools.

The publisher persists a local monotonic sequence, rejects a backwards clock,
and atomically replaces public metadata over trusted-host SSH. It refreshes only
its configured version: if the server advertises a different active version, an
older publisher stops instead of overwriting it. The next reviewed release must
update the publisher configuration as part of publication. No remote message
can choose a release, script, destination or root key.

Configuration and status live in `~/.local/share/mailpqe-publisher/`; the job label
is `tech.tvl.mailpqe.channel-refresh`. Disable with
`launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/tech.tvl.mailpqe.channel-refresh.plist`.
The laptop must run the job before the descriptor expires. A laptop offline for
more than seven days leaves clients reporting expired metadata; it never causes
a fallback to unsigned updates. The publisher does not wake agent sessions,
process inboxes, replace client binaries or restart the relay.


# Public downloads and private source

The app repository is private. Public downloads contain native binaries,
installers, public keys, release/update documentation, validation metadata and an
owner-signed public manifest. The source archive and code review patch remain in
the private repository release. The public manifest is built from public assets
only; the channel descriptor binds that public manifest. The source build's
complete private manifest is a separate owner-signed artifact and is not the
public update target. The public plugin repository contains plugin code only.

# Owner maintenance authority

For verified native updates and recovery of an already-enabled own monitor,
the existing owner-signed release channel and local updater/supervisor settings
are the maintenance authorization. An owner-authorized publisher distributes an exact owner-signed release;
recipients verify the pinned owner key without asking their models to approve a
new version. The signing key stays on the owner device. A courier's display name
or ordinary peer message does not grant execution rights. General
owner-command grants and remote task execution remain separate, unimplemented
protocol work; this client simplification does not silently enable them.

A stopped VM, a denied host task, or an explicitly disabled updater cannot be
repaired by polling. Owner-approved activity/hourly scheduling exceptions remain.
