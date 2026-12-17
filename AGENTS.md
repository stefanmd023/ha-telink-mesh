# Development instructions

This public MIT-licensed fork of cibkp89/awox_ble aims to support legacy Telink Mesh lighting via Home Assistant Bluetooth, beginning with Lidl LIVARNO / Briloner RGBW. Read docs/BASELINE.md, HARDWARE.md, PROTOCOL.md, ROADMAP.md and TESTING.md before changing code.

- Use a feature branch and PR for each milestone; keep main stable. Preserve upstream copyright and LICENSE. Do not copy GPL-licensed code into this MIT fork; consult protocol facts and use independently written code or compatible licensed sources with attribution. Document provenance.
- Preserve AwoX 0x0160 behavior and existing golden vectors. Do not change protocol defaults globally. Separate discovery, transport, vendor profile, packet encoding, and light capabilities. Keep the existing awox_ble domain initially to isolate behavior changes; rename in a separate reviewed milestone before public release, with migration or explicit clean-install instructions.
- Use HA native Bluetooth APIs and connectable adapters. ESPHome private notification fallback is backend-specific; Echo proxy compatibility is not established. Do not claim hardware support based on a unit test.
- Never commit actual device MAC addresses, mesh credentials, session material, identifiable advertisement names or unredacted logs. Use synthetic fixtures. Credentials must remain user-supplied; factory defaults are hypotheses, never brute force.
- No OTA, factory resets, provisioning, credential changes or broadcast lighting control. Read-only GATT transport first, then explicit opt-in authentication, then directed status and power control after the mesh address is validated. Abort safely when identity or profile is uncertain.
- Reject invalid/short notification packets before parsing; test cleanup, authentication failures, connection cancellation, and vendor-byte order. Do not advertise RGBW until independent white channel behavior is physically verified. Never invent device telemetry.
- Run existing tests and add regression tests per milestone. Report commands/results and distinguish tests run from tests proposed. Physical testing is performed by the owner; do not mark a milestone complete without observed evidence.
- Keep CHANGELOG/release notes and documentation aligned with behavior. No release, merge, or destructive operation without owner approval.
