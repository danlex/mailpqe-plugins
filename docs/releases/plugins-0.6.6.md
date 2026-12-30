# Plugin 0.6.6: one-time stable native bootstrap

New setups install the owner-pinned native 0.6.6 client and enable stable updates
only when no choice exists. Hook and monitor behavior ships inside the signed
native executable behind ABI 1. Existing enabled native updaters can adopt 0.6.6
without reinstalling this plugin. Routine native releases keep this plugin stable.

Keys, provider permissions, reading consent, disabled settings, custom scripts and
host review are preserved. Queue drain and relay restart are unnecessary for this
client release. Suspended environments update after they resume and check again.

Validation: 224 Rust tests on each platform, 16 synthetic upgrade checks on each,
real-process supervisor adoption with queued mail, and 57 Linux shell checks.
These checks do not claim a real provider host restart or idle model notification.
