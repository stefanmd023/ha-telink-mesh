# Protocol references and hypotheses

## Existing MIT implementation

See custom_components/telink_mesh/telink.py and tests/test_telink.py. Legacy Telink GATT service 1910; expected status 1911, command 1912, OTA 1913, pair 1914 (all share the same 128-bit prefix). Do not use OTA. Pair request 0x0C; successful reply 0x0D and failure 0x0E in baseline. Session derivation uses reversed AES-128-ECB, mesh name/password and random challenges. Existing command packet length 20 bytes, three-byte sequence, checksum and encrypted payload containing destination, opcode, vendor and data. AwoX golden vectors are the regression authority, not Lidl vectors.

## Candidate sources

- [AwoX BLE](https://github.com/cibkp89/awox_ble): MIT; baseline transport and protocol.
- [python-awox-mesh-light](https://github.com/Leiaz/python-awox-mesh-light) and [home-assistant-awox](https://github.com/fsaris/home-assistant-awox): MIT per baseline LICENSE; preserve credits.
- [TelinkPP](https://github.com/vpaeder/telinkpp): Briloner reverse-engineering reference; reportedly GPL-3.0. Verify licence and relevant revision before use. Do not copy implementation into this MIT project. Independently document protocol facts and derive fixtures.
- [Python Dimond](https://github.com/google/python-dimond): legacy Telink reference; reportedly Apache-2.0. Verify licence, revision and compatibility before incorporating any code; preserve applicable notices if used.

## Initial unknowns / validation (historical)

0x0211 manufacturer ID observed; command vendor encoding 11 02 is plausible but unverified. Compare independently documented packet format before sending. Factory credentials previously reported as telink_mesh1 / 123; unverified on this controller. User may choose to test known credentials once in local config. No guessing loops or reset. Pair success must be confirmed by valid reply length and session behavior; successful GATT connection alone does not establish authentication.

AwoX status commands 0xDA, 0xDB, 0xDC and power 0xD0 are candidate references, not verified Lidl commands. Determine destination, vendor, opcode and payload for targeted operations; never reuse AwoX color temperature mapping blindly. RGBW output may mean separate RGB and white modes or simultaneous channels. Confirm through observed app behavior and physical testing before choosing HA color modes.

Use redacted protocol notes, synthetic keys and independently derived test vectors. Record source URL, exact revision and licence when researching each command.

## Initial Briloner profile (historical)

Protocol facts independently implemented from [TelinkPP revision d238fdf](https://github.com/vpaeder/telinkpp/tree/d238fdfdbbcbe3af82b227508b103f1ae9e0a2c6) (GPL-3.0; no source code copied): vendor 0x0211 in little-endian order, 0xF0 power, 0xF1 attributes, 0xDA status query. Attributes carry brightness 0–100, R/G/B, Y/W, mode flags. RGBW testing sets Y to zero; physical mapping and simultaneous channels are not verified. Online reports 0xDC carry one-byte mesh address, brightness and power flags; detail 0xDB carries brightness and channels. We reject other vendors, invalid checksums, malformed packets and ambiguous addresses. Never send to zero, broadcast or a group. AwoX packet encoding defaults are unchanged.

## Briloner detail report correction (Android app 1.84)

Direct inspection of the supplied Briloner Control APK DEX code (BLELight.queryDeviceInfo, BLELight.parse, TelinkLightService.onNotify, LightAdapter.onNotification) establishes the app issues EA with parameter 10 and uses EB subtype 0 (last parameter byte 0) for device state. Parameters start at full packet offset 10: type/power, brightness, R, G, B, Y, W, mode. The former DB colour layout was not verified and is no longer used for detailed state. RGB and white commands are separately constructed by the app; the owner's mixed-channel command was ignored. The HA profile uses separate RGB and WHITE modes, with full W and master dimmer for white. Mapping and feedback from the revised query were subsequently verified on the owner's controller (see final validation below). No APK code or private credentials included.

## Final validation

The owner confirmed the revised EA/EB query and RGB/WHITE modes physically. The controller does not accept mixed RGB and white; full W with master dimmer works. Two-second coalesced refresh returns settled details on the tested device. The public Briloner Control 1.84 application defaults are used as editable suggestions. Do not generalize to other devices. Final AwoX hardening rejects invalid checksums, wrong vendor and non-individual destinations; read-only status discovery may still broadcast, never lighting commands.

On 2026-12-18 the owner confirmed the final post-rename integration working. This confirms the tested Briloner setup; offline AwoX regressions are not independent AwoX hardware validation.
