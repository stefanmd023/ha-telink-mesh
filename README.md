# Telink Mesh for Home Assistant

[![Tests](https://github.com/stefanmd023/ha-telink-mesh/actions/workflows/tests.yml/badge.svg)](https://github.com/stefanmd023/ha-telink-mesh/actions/workflows/tests.yml)

Local control of **legacy Telink Bluetooth Mesh lighting** through Home Assistant's native Bluetooth stack and active Bluetooth proxies. No dedicated mesh gateway, MQTT bridge or vendor cloud is required.

This is an independent fork of [AwoX Connect (BLE Proxy)](https://github.com/cibkp89/awox_ble). It supports the existing AwoX/EGLO profile and adds the older Lidl LIVARNO / Briloner RGBW controller associated with Briloner Control. It is not Bluetooth SIG Mesh.

NOTE: This is what serious hackers would call AI slop. I used AI to combine 3 existing projects (credits at the end), used AI to inspect all BT communications, used AI to decompile the APK and extract the default passwords. I was purely the architect leading a team of (AI) developers who did all the grunt work, in one evening, and now I have an old BT led strip which I can fully control from Home Assistant instead of building one from esp controllers. No regrets.

## Supported devices

| Profile | Advertisement manufacturer ID | Light capabilities | Validation |
| --- | --- | --- | --- |
| Briloner / LIVARNO | `0x0211` | On/off, brightness, RGB, optional dedicated white mode | Older RGBW controller physically tested through an Echo Show Bluetooth proxy; final build confirmed working by owner |
| AwoX / EGLO Connect | `0x0160` | On/off, brightness, RGB, colour temperature | Inherited from upstream; offline protocol regressions tested; final fork hardware regression pending |

The validated Briloner controller has a single warm-white output; RGB and white are separate modes, not simultaneous RGBW mixing. White mode is optional at setup for RGBW controllers. Manufacturer ID alone is not proof of device compatibility: discovery is a candidate, and setup verifies the protocol, credentials and individual address.

**First official version: v1.0.0.** See [GitHub Releases](https://github.com/stefanmd023/ha-telink-mesh/releases) and [changelog](CHANGELOG.md). The owner confirmed the final Briloner build and clean migration working on 2026-12-18. See the [validation record](docs/PRE_RELEASE.md) for validation scope.

## Requirements

- Home Assistant 2026.10 or later (minimum in Marketplace metadata).
- A connectable Bluetooth adapter or active ESPHome-compatible proxy with a free connection slot. An Echo Show proxy implementing active GATT and raw notifications has been tested. Local BlueZ adapters and other proxy implementations are not independently validated.
- Known mesh name and password. Briloner Control 1.84 application defaults are prefilled but editable. They may have been changed by a vendor or an app. No provisioning or reset is performed.
- One controller per config entry; keep other devices sharing its mesh powered off during initial address validation and avoid multi-node meshes that cannot be unambiguously addressed. The Briloner profile refuses commands if multiple individual addresses are observed.

## Installation

### Marketplace (recommended)

Marketplace (formerly HACS) supports installing by Git revision; a tagged release is not required.

1. Add `https://github.com/stefanmd023/ha-telink-mesh` as a custom repository, category **Integration**.
2. Open **Telink Mesh** and install the latest official release (v1.0.0 or later). For development or rollback, select a reviewed Git revision instead.
3. Restart Home Assistant Core.

**Existing `awox_ble` installations:** the internal integration domain is now `telink_mesh`. Do not update across the rename without following the [migration guide](docs/MIGRATION.md). The old and new domains cannot migrate config entries automatically; back up first and use the explicit clean migration. No simultaneous connection to the same device from both integrations.

### Manual installation (fallback)

Copy the complete `custom_components/telink_mesh` folder into `/config/custom_components/telink_mesh/` and restart Core. Do not copy individual files into an existing `awox_ble` folder.

## Configuration

1. Close the vendor app, nRF Connect and other mesh hubs. For Briloner, isolate the intended controller from other devices on the same mesh.
2. Open **Settings → Devices & services**. Connectable Briloner and AwoX candidates should appear under **Discovered**. If discovery is absent, choose **Add integration → Telink Mesh** and select the profile manually.
3. For Briloner, select the controller or enter its Bluetooth MAC if no candidates are listed. Confirm the application defaults or enter your own mesh credentials. Confirm isolation and enable **Separate white mode** for an RGBW controller. The setup verifies login and address with no lighting commands.
4. For AwoX / EGLO, select the lamp and enter its existing mesh name/password. Keep **Test connection now** and **Keep connected** enabled for normal use.
5. The light entity supports native HA power, brightness and colour controls. For Briloner RGBW, press the **W** control in the light dialog to switch to the dedicated white LEDs, then use the brightness slider. Selecting white on the RGB wheel is not equivalent.

For diagnostics without configuration, use **Read-only GATT diagnostic** or **Test Telink Mesh authentication** in the add-integration menu. These disconnect without creating an entry or changing the light.

## Connection and state feedback

Home Assistant supplies a connectable device and proxy. The integration logs into the legacy mesh using GATT, enables notifications and encrypts directed commands. Legacy devices without a CCCD can use the ESPHome raw notification fallback. That fallback uses private bleak-esphome APIs and must be retested after dependency updates.

Briloner keeps a connection open (one proxy slot). Reconnect attempts back off after temporary failures. Invalid authentication, ambiguous addresses and unconfirmed disconnects stop retries until the issue is resolved and the entry is reloaded. No periodic state polling is used. A detailed status query is coalesced two seconds after the last lighting write to avoid intermediate fade values. Power/online status notifications continue immediately. AwoX retains its original keep-connected/on-demand configuration. Unknown mesh destinations cannot receive lighting commands; the inherited AwoX read-only status discovery query may use broadcast.

| Diagnostic attribute | Meaning |
| --- | --- |
| `connected` | Active authenticated session |
| `via` | Advertisement source/proxy identifier (not independent proof of physical connection route) |
| `notify_mode` | Standard or raw ESPHome notification path |
| `mesh_id` | Individual mesh address |
| `detail_received` (Briloner) | Detailed state report present |
| `refresh_pending` (Briloner) | Deferred post-transition read pending |
| `reported_*` (Briloner) | Decoded values from last device report |

If the device becomes unavailable, confirm it is powered on, the Bluetooth proxy has an available active slot, and no other app is connected. If authentication is rejected, verify credentials rather than resetting. If address confirmation fails, isolate the device and reload. Check the logs for the failure category.

Enable local debugging if necessary:

```yaml
logger:
  logs:
    custom_components.telink_mesh: debug
    bleak_esphome: debug
    bleak_retry_connector: debug
```

Redact Bluetooth/proxy addresses, mesh names, passwords, packet captures and any personal information before sharing logs. Lower-level Bluetooth debugging can contain identifiers or sensitive protocol data.

## Updates and rollback

Use Marketplace to install official releases or reviewed Git revisions (including when the development manifest version has not changed). Record the exact revision in issue reports. Restart Core after Python changes. To roll back within the same domain, reinstall the known-good revision. For rollback across the domain rename, follow the [migration guide](docs/MIGRATION.md) and restore the pre-migration backup rather than editing internal HA storage.

## Limitations

- Legacy Telink only, not Bluetooth SIG Mesh.
- No OTA, provisioning, mesh resets, groups, scenes/effects, music modes or simultaneous RGB/white mixing.
- Other devices with matching manufacturer IDs are not necessarily compatible.
- One active connection slot per connected controller; do not assume many lamps on one shared mesh are supported.
- Physical compatibility of final AwoX changes, additional hardware variants and local adapters remains to be verified. Final Briloner migration and operation are owner-confirmed on the tested setup.

## Development and testing

Run `python -m pip install cryptography pytest voluptuous` and `python -m pytest -v tests` (Python 3.13 or later for offline tests). GitHub Actions runs offline protocol, session, discovery, flow-stub and packaging tests on pushes and pull requests; the workflow can also be started manually. Offline tests do not replace a real Home Assistant runtime or Bluetooth hardware test.

See [roadmap](docs/ROADMAP.md), [testing](docs/TESTING.md), [protocol notes](docs/PROTOCOL.md), [state feedback](docs/STATE_FEEDBACK.md), [migration](docs/MIGRATION.md), and [pre-release checklist](docs/PRE_RELEASE.md).

## Credits

The protocol implementation follows
[python-awox-mesh-light](https://github.com/Leiaz/python-awox-mesh-light) (Leiaz),
[home-assistant-awox](https://github.com/fsaris/home-assistant-awox) and
[EspHome-AwoX-BLE-mesh-hub](https://github.com/fsaris/EspHome-AwoX-BLE-mesh-hub)
(Frans Saris). Thanks to both for years of reverse engineering.

The original integration was developed by [cibkp89](https://github.com/cibkp89) with AI assistance (Claude) and tested on a real lamp. This fork extends that work; its new device support is subject to separate validation.

AwoX, EGLO, Lidl, LIVARNO and Briloner are trademarks of their respective owners. This independent project is not affiliated with or endorsed by them.

## License

Upstream and third-party material remains under [MIT](LICENSE). Original fork-specific additions and modifications owned by Stefan MD are distributed under [MIT + No Claude (MITNC-1.0)](LICENSE-MITNC), subject to its scope notice. Previously granted licenses remain unaffected.
