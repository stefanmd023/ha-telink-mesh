# Test plan

## Offline baseline

From clean checkout on Python 3.13:

```sh
python -m pip install cryptography pytest voluptuous
python -m pytest -v tests
```

This matches existing CI. Current tests validate pair/session vectors, command packets (AwoX), random sequence, notification decryption/checksum, and EGLO status parsing. No HA or real BLE tests in baseline. Record SHA, test count, results and dependency versions. Add mocked HA tests for new paths; no live hardware in CI.

## Gate 1: physical transport

1. Back up HA and record Core version and Bluetooth proxy software/backend; do not change production setup unnecessarily.
2. Close Briloner and nRF Connect; power controller normally. Verify it appears in HA with connectable flag, signal and adapter/proxy source.
3. Explicitly select target MAC locally. Run diagnostic-only connection through HA, record selected backend (distinguish from advertisement source), discovered GATT UUIDs/properties/descriptors, optional standard Device Information. Do not write to any characteristic or subscribe.
4. Verify disconnection on success, failure and timeout, no new persistent entry or occupied slot, no light changes. Redact MAC, source addresses, names and credential/session data before sharing.
5. If connectable path unavailable, report error and backend details; do not substitute a different gateway silently.

## Later gates

- Validate vendor byte order via independently derived deterministic vectors; existing 0x0160 vectors remain exact. Test max packet size, input lengths, corrupt/truncated replies, invalid checksum, unknown destination, cancellation and stale reconnect callbacks.
- Explicit single authentication attempt using user-supplied credentials; record success/failure only, not reply material. No reset or provisioning.
- Confirm directed mesh address before writes, and validate status response layout and notification integrity. Compare on-device state with HA. No broadcast power or color commands.
- Test on/off, then brightness and RGB/white modes individually with owner present. Record expected vs actual and any differences. If state feedback unavailable, expose limitations honestly; no fake confirmation.
- Validate restart/unload/reconnect and recovery after power-cycle, connection slot release and coexistence with other devices. Preserve existing AwoX unit test behavior.
- Rollback: remove test integration/config entry using HA UI as appropriate, restore previous files/backup, restart HA and verify existing integrations. Never reset controller as a rollback step.

## Marketplace revision testing

Install or update to the reviewed Git revision using Marketplace (formerly HACS). A release tag or manifest version bump is not required for revision-based testing. Record the exact commit installed alongside the test results. Use the known-good previous revision for rollback, subject to config-entry compatibility, then restart Core. See [installation and rollback instructions](../README.md#installation).

## Final build

Use the [pre-release checklist](PRE_RELEASE.md) and [migration guide](MIGRATION.md). Offline packaging, discovery, legacy duplicate, config-flow stubs and lifecycle tests supplement protocol vectors. They do not execute HA Core or real BLE. Confirm the final package installs under telink_mesh and only one connection is opened per controller. AwoX hardware regressions remain pending if no device is available.

PR #10 head `5bb9812a4419482718580e4335df6bbb2b2119f5` passed 111 offline tests and compileall; the PR workflow succeeded. On 2026-12-18 the owner reported the final Briloner build working on HA after migration. See [pre-release checklist](PRE_RELEASE.md) for the distinction between owner-reported validation and hardware coverage still unconfirmed.
