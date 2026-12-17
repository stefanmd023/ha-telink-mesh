# First implementation task (after baseline PR review)

Read AGENTS.md and all docs. Static baseline audit is recorded in docs/BASELINE.md. Verify the current main SHA and recheck relevant sources; run existing tests and record results. Use a new feature branch from reviewed main.

Implement Gate 1 only: explicit diagnostic-only path using HA Bluetooth to resolve a selected connectable device and enumerate GATT service/characteristic UUIDs, properties and descriptors. Allow target 0x0211 or manually entered MAC for diagnostics, without enabling automatic setup/control of Lidl. Avoid exposing raw credentials or actual addresses in repository artifacts. Read standard Device Information only if useful. No pairing, notification setup, status requests, control commands, OTA, persistent connections, or automatic reconnect for diagnostic flow. Ensure disconnect in finally including timeout/cancellation. Do not call existing async_probe or _connect as-is, since those pair and send status requests.

Preserve AwoX behavior and current domain. Add mock tests showing no writes/subscriptions, correct cleanup and clear errors for unavailable/nonconnectable device and timeout. Verify no real hardware or secrets in CI. Document owner instructions to test this path in HA and collect redacted results. Do not claim Echo support until physical test.

Deliver a PR with scope, files changed, tests run and outcomes, remaining risks, and manual acceptance checklist. No merge or release. Stop before Gate 2.
