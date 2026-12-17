# Telink Mesh for Home Assistant

An experimental Home Assistant integration for **legacy Telink Bluetooth Mesh lighting**, using Home Assistant's native Bluetooth stack and connectable Bluetooth proxies.

## Why this repository exists

This project was forked from [AwoX Connect (BLE Proxy)](https://github.com/cibkp89/awox_ble) to extend its existing Telink Mesh implementation beyond AwoX and EGLO lamps, while retaining the original integration's architecture and compatibility.

The initial new target is an older **Lidl LIVARNO / Briloner RGBW LED controller** associated with the Briloner Control app. It uses the proprietary legacy Telink GATT service and advertises manufacturer ID `0x0211`, rather than the AwoX identifier `0x0160`. The goal is local lighting control through Home Assistant without requiring a dedicated gateway, MQTT bridge or vendor cloud, where the Bluetooth adapter and device protocol permit it.

This is not an implementation of Bluetooth SIG Mesh. Support for other legacy Telink devices may be added once their protocol and capabilities are validated.

## Current development status

> **Experimental.** The target Lidl/Briloner controller has passed physical tests for login, power, brightness, RGB control, dedicated white output and restart/power-cycle recovery via an Echo Show 5 proxy. Detailed colour feedback and the revised separate white mode need retesting. Simultaneous RGB and white is not supported by this profile.

| Capability | Status |
| --- | --- |
| AwoX / EGLO lighting | Inherited from upstream; originally tested with ESPHome proxies |
| Read-only GATT transport diagnostic | Passed on Echo Show 5 / ESPHomeClient |
| Lidl / Briloner mesh authentication | Physical login accepted |
| Lidl power, brightness and RGB control | Physically tested |
| Separate white mode | Dedicated W output confirmed; revised HA mode and feedback pending |
| Echo Bluetooth proxy compatibility | GATT, login and raw notifications confirmed on Echo Show 5 |
| Integration rename to `telink_mesh` | Planned; currently `awox_ble` |

For development details, see the [roadmap](docs/ROADMAP.md), [baseline audit](docs/BASELINE.md), [hardware notes](docs/HARDWARE.md), [protocol notes](docs/PROTOCOL.md) and [testing plan](docs/TESTING.md).

## Installation and initial diagnostic

### Marketplace (recommended)

Marketplace (formerly HACS) supports installing this integration directly from a Git revision; a tagged release is not required.

1. Open Marketplace and add `https://github.com/stefanmd023/ha-telink-mesh` as a custom repository, category **Integration**.
2. Open **Telink Mesh** and install the desired revision. Use the latest reviewed revision of `main` for normal development testing, or select a specific commit for reproducible testing.
3. Restart Home Assistant Core after installation, especially if the integration has already been loaded.

### Updates and rollback

Use Marketplace to check for updates and download the latest reviewed revision, even when the manifest version has not changed. Record the installed commit when reporting issues. To roll back, reinstall a known-good earlier revision through Marketplace and restart Core. Back up HA before testing changes that affect config entries.

### Manual installation (fallback)

Copy the complete `custom_components/awox_ble` directory from the desired revision into `/config/custom_components/awox_ble/` and restart Core.

The integration appears as **Telink Mesh** (internal domain `awox_ble`). Do not install the original integration and this fork simultaneously; they currently share the same domain.

For Lidl/Briloner testing, select **Read-only GATT diagnostic** when adding the integration and enter the target Bluetooth MAC address. The diagnostic enumerates GATT metadata without mesh authentication or lighting commands and attempts to disconnect before reporting the result. No light entity is created. See the [Gate 1 test instructions and results](docs/GATE_1.md). For an explicit login-only test, select **Test Telink Mesh authentication** and follow [Gate 2](docs/GATE_2.md). For experimental lighting setup, select **Set up Briloner / LIVARNO light (experimental)** and follow [the combined test instructions](docs/GATE_3_6.md). Do not use the setup on a non-isolated mesh.

## Automated tests

The [Tests workflow](https://github.com/stefanmd023/ha-telink-mesh/actions/workflows/tests.yml) runs the offline protocol and GATT diagnostic tests on pushes and pull requests. It can also be started manually using **Actions → Tests → Run workflow** once GitHub Actions is enabled.

A passing workflow is not proof of real Bluetooth or Home Assistant configuration-flow compatibility.

---

## Inherited AwoX / EGLO functionality

The following sections document the original AwoX integration. They describe the upstream implementation and its reported hardware tests, not verified support for Lidl or every Telink Mesh device.

### Why the original AwoX implementation uses HA Bluetooth

[fsaris/home-assistant-awox](https://github.com/fsaris/home-assistant-awox) talks to the
local Bluetooth adapter directly (pygatt/gatttool) and locks it for everything else.
Moving it to HA's Bluetooth stack was blocked
([#110](https://github.com/fsaris/home-assistant-awox/issues/110)) because the lamps'
status characteristic has no CCCD (`0x2902`), so a standard `start_notify()` fails.

Telink lamps enable notifications by writing `0x01` to the status characteristic itself.
Over an ESPHome proxy this works as long as the proxy-side subscription is kept. This
integration does exactly that, so the lamp shares the proxy with all your other
Bluetooth devices.

### How it works

1. HA picks the proxy with the best signal and a free connection slot.
2. Mesh login on the pair characteristic (`…1914`) and session key derivation.
3. `start_notify()` is tried first. If it fails with the missing-CCCD error, the
   integration registers the notification directly with the ESPHome proxy.
4. `0x01` is written to the status characteristic (`…1911`), which is the actual
   Telink switch for notifications.
5. Commands are encrypted and written to `…1912`. The lamp confirms every change with a
   status notification, typically within 0.1–0.5 s.

Step 3 uses private attributes of `bleak-esphome`. A proposal for an official option is
open upstream; once it lands, the fallback reduces to a single call.

### Requirements

- Home Assistant 2026.10 or newer
- An ESPHome Bluetooth proxy with `bluetooth_proxy: active: true` within good range of
  the lamp. **-75 dBm or better** is a good rule of thumb: at -72 dBm connections are
  stable, around -75 dBm the first attempt often fails, and at -82 dBm or worse
  connections usually fail even though advertisements still arrive.
- The lamp's **mesh name and mesh password**, for example from the YAML of
  [EspHome-AwoX-BLE-mesh-hub](https://github.com/fsaris/EspHome-AwoX-BLE-mesh-hub) or
  from an existing fsaris setup.

### Setup

1. Switch off any other AwoX hub and close the AwoX / EGLO app. The lamp accepts only
   one BLE connection.
2. Go to **Settings → Devices & services**. The lamp shows up under **Discovered**
   (Bluetooth manufacturer ID 352 / `0x0160`). Factory-reset devices advertising as
   `unpaired` are ignored.
3. For manual setup, choose **Set up AwoX lamp**. Enter mesh name and password. Leave **Keep connected** and **Test connection now**
   checked. The test connection is adopted directly by the new entry.

The lamp's mesh address is not in its advertisement; it is learned from the first status
message after login and stored.

### Wall switches

If the lamp is switched off at the wall it becomes *unavailable*. With *Keep connected*
the integration keeps a connection request pending, and the lamp is usable again roughly
15 seconds after power returns. This keeps one of the proxy's connection slots busy, even
while the lamp has no power.

### Diagnostics

The light entity exposes:

| Attribute | Expected | Meaning |
| --- | --- | --- |
| `connected` | `true` | BLE session is up |
| `via` | proxy MAC | which proxy HA uses |
| `notify_mode` | `esphome-raw` | notification fallback active; `none` means no state feedback |
| `mesh_id` | number | learned mesh address |

**Check `notify_mode` after every Home Assistant update.** If `bleak-esphome` renames
its internals, control keeps working but state feedback stops, `notify_mode` turns to
`none` and a warning is logged.

Debug logging:

```yaml
logger:
  logs:
    custom_components.awox_ble: debug
    bleak_esphome: debug
    bleak_retry_connector: debug
```

> When sharing logs, replace the lamp's advertised name (shown as `name '…'`): for AwoX
> lamps it is usually the mesh name, i.e. half of your credentials.

Typical messages:

- `ESP_GATT_ERROR` / status 133 / `0x3E` while connecting: signal too weak or the lamp
  is briefly not connectable. Move the proxy closer.
- `does not have a characteristic client config descriptor` (debug): expected; it must
  be followed by `notifications: esphome-raw`.
- `lamp rejected mesh name/password`: wrong credentials.

### Limitations

- One lamp per entry. No mesh relaying to other lamps, no groups, no plugs, no effects
  (candle, color cycle).
- Only tested over ESPHome proxies. Whether notifications work over a local BlueZ
  adapter is untested.
- Tested with: EGLO Savatarila-C 99312, ESPHome 2026.10.2, bleak 3.0.2,
  bleak-esphome 4.0.0, habluetooth 7.1.2, Home Assistant 2026.10 and 2026.11.

## Credits

The protocol implementation follows
[python-awox-mesh-light](https://github.com/Leiaz/python-awox-mesh-light) (Leiaz),
[home-assistant-awox](https://github.com/fsaris/home-assistant-awox) and
[EspHome-AwoX-BLE-mesh-hub](https://github.com/fsaris/EspHome-AwoX-BLE-mesh-hub)
(Frans Saris). Thanks to both for years of reverse engineering.

The original integration was developed by [cibkp89](https://github.com/cibkp89) with AI assistance (Claude) and tested on a real lamp. This fork extends that work; its new device support is subject to separate validation.

AwoX, EGLO, Lidl, LIVARNO and Briloner are trademarks of their respective owners. This independent project is not affiliated with or endorsed by them.

## License

[MIT](LICENSE)
