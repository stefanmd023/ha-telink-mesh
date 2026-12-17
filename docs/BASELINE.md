# Source baseline audit — 2026-12-17

Baseline: [da3200576d61d563ef6e4ff23567d505644e705d](https://github.com/stefanmd023/ha-telink-mesh/tree/da3200576d61d563ef6e4ff23567d505644e705d). Original AwoX Connect BLE Proxy integration version 0.3.0; README/HACS minimum HA 2026.10.0. MIT licence includes copyright cibkp89 and attribution to Leiaz and Frans Saris. Public fork. This is a static review, not a runtime test.

## Architecture

| File | Existing responsibility | Development impact |
| --- | --- | --- |
| manifest.json | Bluetooth discovery ID 352 (0x0160), connectable only; integration domain awox_ble, upstream URLs | Add target match only when safe config flow exists; later rename URLs/domain/codeowners |
| const.py | Config keys and single manufacturer ID | Define supported vendor profiles |
| config_flow.py | Discovery list; credentials; optional connection probe and 120 s handover | No free-form MAC field currently; add explicit diagnostic path, byte-length validation and vendor selection |
| __init__.py | Runtime object setup, pending handover, mesh ID persistence, unload | Preserve lifecycle; persist profile and validate mesh ID |
| device.py | HA BLE lookup, retry connector, pairing, notification handling, state requests, reconnect | Separate transport-only probe from login; inspect actual proxy backend, avoid broadcast, validate response and clean up |
| telink.py | Pure AES, pair/session, packet encoding, status decoding | Vendor field is hardcoded to 60 01 (0x0160 little-endian); preserve default, add tested vendor parameter |
| light.py | RGB and color temperature entity, AwoX brightness mapping and commands | Not RGBW; implement capabilities by validated profile, not by product label alone |
| strings.json / translations/ | UI text | Update all translations and error messages when UI changes |
| hacs.json / README.md | Installation and compatibility metadata | Update only after verified behavior |
| tests/test_telink.py | Independent protocol tests with golden vectors and EGLO status fixtures | Add deterministic vectors and mocked HA transport/config lifecycle tests |
| .github/workflows/tests.yml | Python 3.13, pip install cryptography pytest, pytest -v tests on pushes/PRs | Existing CI only covers pure protocol; add HA mocks and integration validation later |

Paths above are under custom_components/awox_ble unless otherwise indicated. Tests were inspected but not executed during this static audit.

## Findings and risk register

1. **High — vendor mismatch**: discovery manifest and _is_telink only accept 0x0160; make_command_packet always inserts bytes 60 01. Manufacturer company ID 0x0211 is observed for Lidl, but matching command vendor ID 11 02 is a hypothesis pending independent evidence and hardware testing.
2. **High — unverified destination**: _write_command uses BROADCAST (0xFFFF) if mesh_id is unknown; _connect immediately requests status, and async_probe sends another status request. Existing flow is NOT transport-only. It also permits a successful probe without valid status. For Lidl do not issue lighting writes until a specific mesh destination is confirmed; do not blindly adopt the first notification from any device. Any discovery/status broadcast must be separately reviewed and explicitly authorized.
3. **High — integrity**: _on_notify logs checksum mismatch but still parses and may learn mesh_id or update state. Validate frame length and reject invalid checksums before processing; use negative regression tests. Verify vendor and source identity for the profile. Pair reply checks opcode only; validate required length before deriving session key and handle unexpected responses safely.
4. **High — proxy dependency**: _enable_notifications uses standard start_notify then private ESPHome backend fields (_backend, _client, _address_as_int, _notify_cancels) and bluetooth_gatt_start_notify. Echo proxies may expose a different backend or lack active GATT. A successful advertisement scan is not proof of connection or notification support. The reported via value comes from last service info, not necessarily the actual selected adapter.
5. **Medium — credentials**: name validation is character-based, password byte-based; enforce 1–16 encoded bytes for both. Do not expose secrets or raw pairing replies in logs; redact MAC and names. Config entry storage is local HA configuration, not a secret vault.
6. **Medium — lifecycle**: investigate reconnect/disconnect races, stale callbacks, cancellation and pending handover expiration, repeated auth failures triggered by advertisements, and on-demand availability. Ensure diagnostic-only probes release slots. These are review targets, not proven production failures.
7. **Medium — model semantics**: existing AwoX decoder assumes EGLO mode/status layout; existing entity uses RGB and adjustable color temperature, which must not be assumed for a four-channel RGBW controller. Optimistic changes are not confirmed physical state.
8. **Medium — metadata**: HACS domain and upstream links remain unchanged. Preserve upstream licence/credits, rename separately, avoid duplicate discovery for the same MAC if both integrations are installed.

## Implementation boundary

The first PR after documentation should add a diagnostic-only HA BLE connection and GATT enumeration path, with no characteristic writes, no automatic authentication, no persistent connection and guaranteed cleanup. Retain the AwoX behavior otherwise. Follow ROADMAP and TESTING for subsequent gates.
