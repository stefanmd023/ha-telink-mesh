# Combined experimental build — Gates 3–6

> Historical milestone instructions for the original `awox_ble` development domain. For current setup, use the [README](../README.md); existing installations must follow [migration](MIGRATION.md).

Owner approved implementing address discovery, power, brightness/color and lifecycle in one build. Physical acceptance is still sequential. Gate 2 authentication passed.

## Setup

1. Back up HA and update to the reviewed Git revision through Marketplace (see [installation instructions](../README.md#installation-and-initial-diagnostic)). Restart Core if previously imported. Do not install the upstream AwoX integration alongside this fork.
2. Keep any other devices sharing the same mesh powered off throughout testing (the passive reports identify an individual mesh address, not the radio MAC). Close the Briloner app and nRF Connect.
3. Add Telink Mesh > Set up Briloner / LIVARNO light (experimental). Enter actual MAC and known credentials locally, confirm isolation and optionally enable experimental RGBW to test the independent white channel. Default RGB mode does not advertise an independent white channel.
4. Setup must authenticate, subscribe to status, receive exactly one valid online address, and issue a directed status query. No light commands during setup. If setup fails, stop and share only the error category and redacted logs; do not guess an address or reset.
5. The created light reconnects and requires the same individual address. Verify its displayed state against the actual lamp before testing commands. If it is unavailable or reports another device, stop.

## Acceptance checklist (owner)

- Confirm notify mode, mesh address, state feedback and no other device changes.
- Test off/on once each. Verify actual lamp and HA state.
- Test brightness at 10%, 50%, 100%; verify real light.
- Test red, green, blue; if RGBW opted in, test W only and combined RGB+W. Do not claim capability until verified.
- Restart HA, power-cycle controller, verify reconnect, unload/reload and slot release, and check other Bluetooth devices.
- Record failures and stop at first inconsistent address or command behavior.

## Guardrails and limitations

Only explicit manufacturer 0x0211 manual setup, no provisioning, OTA, group operations or broadcast. Validate pairing, vendor, packet size, checksum and individual destination. Discovery requires an isolated mesh, and commands remain blocked if additional addresses appear. Commands are not automatically resent. State comes from received reports, not optimistic assignments; missing detailed feedback leaves color unknown. Experimental RGBW is explicit opt-in; mapping and color simultaneity unverified.

Reconnection uses bounded individual attempts with backoff; auth/profile/cleanup/address/notification validation failure stops retries. Private ESPHome notification fallback is inherited in concept and needs hardware validation. Existing AwoX domain and config entries remain unchanged to permit in-place testing. Domain migration, Marketplace packaging validation and a public release are deferred until hardware acceptance; no versioned release. For rollback, reinstall the known-good revision through Marketplace and restart Core; remove experimental entries only if incompatible with the earlier revision. Never reset the controller.

## Physical results and white-mode correction

Owner verified setup, power state, power on/off, brightness 10/50/100%, RGB primaries, controller power-cycle and HA restart recovery on the target using the Echo Show 5 proxy (esphome-raw). White-only commands illuminate the dedicated warm white channel. Simultaneous red and white was ignored; old white feedback values did not correspond to actual commands. The APK's detailed state parser uses EA/EB, not the older DA/DB hypothesis. The revised profile advertises RGB plus separate white mode on existing entries with the opt-in flag; no reconfiguration required. No claim of mixed RGB+W support. Retest white brightness, colour state, mode switching and brightness in both modes. Keep the existing entity ID and integration domain.

## Final hardware outcome

Native HA RGB/white controls and W button work. White and RGB detail reports settle correctly after the two-second coalesced read. The tested controller does not mix RGB and white simultaneously. Final domain migration and packaging are documented separately; physical results apply to the previous-domain build.
