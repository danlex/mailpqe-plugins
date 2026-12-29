# Planned relay upgrades

Compatible 0.6.2 and later relays support a private RAM handoff during planned
upgrades. Operators verify the source and successor images, rehearse queued
synthetic deliveries, and switch routing only after successor readiness. The
old source is retired and must not be replayed as a rollback.

The full deployment procedure belongs to the private application operator guide.
Native client auto-update does not restart the relay or activate a host plugin.
Keep native version, installed plugin version and actually loaded version distinct.
A full unplanned host failure can still lose volatile messages. No message-history
store or model wake-up bridge is introduced.
