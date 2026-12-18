# Changelog

## 1.0.0 — 2026-12-18

First official release of Telink Mesh for Home Assistant, an independent MIT-licensed fork of AwoX Connect (BLE Proxy).

### New functionality

- Support legacy Briloner / Lidl LIVARNO RGBW controllers (manufacturer ID `0x0211`): on/off, brightness, RGB and an optional dedicated white mode using Home Assistant's native W control.
- Preserve the inherited AwoX / EGLO Connect profile (manufacturer ID `0x0160`), with offline protocol and safety regression coverage.
- Automatic discovery and manual profile/device selection, with editable Briloner application defaults, read-only transport and authentication diagnostics, and individual address validation.
- Active GATT through Home Assistant Bluetooth, including the raw ESPHome-compatible notification path tested on the owner's Echo Show proxy.
- Correct EA/EB detailed Briloner state feedback; coalesced two-second post-command query avoids intermediate transition values, without periodic polling.
- Stronger packet, checksum, vendor, address and pairing validation; safer reconnects, cancellation, unload and connection cleanup.

### Installation and migration

- Install Telink Mesh from Marketplace (formerly HACS) as a custom Integration repository, selecting the `v1.0.0` release. Reviewed Git revisions remain available for testing and rollback.
- Requires Home Assistant 2026.10 or later.
- The integration domain is now `telink_mesh`; old `awox_ble` installations require a one-time clean migration. Follow [the migration guide](docs/MIGRATION.md) before upgrading. No automatic registry rewrites or controller resets.

### Validation and limitations

- 111 offline tests and compileall passed for the final feature build; the owner confirmed the final Briloner build and HA/Marketplace migration working on 2026-12-18.
- The final AwoX profile modifications have offline regression coverage only; real-hardware regression testing remains outstanding.
- RGB and dedicated white are separate modes, not simultaneous RGBW mixing. Not Bluetooth SIG Mesh. No OTA, provisioning, groups, effects, mesh resets, or support guarantee for other hardware variants. Each connected controller uses one active Bluetooth proxy connection slot.
- See [README](README.md), [validation record](docs/PRE_RELEASE.md), [hardware notes](docs/HARDWARE.md) and [protocol notes](docs/PROTOCOL.md) for scope and known limitations.
