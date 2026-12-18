# First target — Lidl / Briloner RGBW

Evidence provided by owner via controller label and Android nRF Connect screenshots during December 2026. Initial observations were collected before physical testing through HA; subsequent validation is recorded below.

| Item | Observed/reported |
| --- | --- |
| Retail brand | Lidl, LIVARNO (owner identification) |
| Original app | Briloner Control (owner recollection; not independently verified) |
| Controller label | DC 12–24 V, max input 2 A, four outputs 4 x 1 A; RGBW |
| Advertisement name | BleMesh |
| Manufacturer data company ID | 529 / 0x0211 |
| Advertised service UUID | None shown |
| GATT proprietary service | 00010203-0405-0607-0809-0a0b0c0d1910 |
| Device Information manufacturer | telink_mesh1 |
| Firmware | V1.K |
| Model string | model id 123 |
| Hardware revision | Empty |
| Android connection | Successful; no initial bonding required |

Four proprietary characteristics were observed but individual UUIDs were truncated; expected 1911–1914 from the known service family, verify through GATT enumeration. Standard notification CCCD absence is suspected, not verified per characteristic. Manufacturer string is not proof of mesh name. Exact IAN/model and current credentials are unknown.

Actual MAC and original screenshots intentionally omitted because the fork is public. Use the actual MAC locally only. Synthetic address for tests: A4:C1:38:00:11:22 (existing baseline fixture).

Owner environment: HA native Bluetooth with Echo-based proxies; no new gateway planned. Active GATT support and backend identity must be demonstrated. Close Android BLE app and disconnect nRF Connect before testing; leave controller provisioned.

2026-12-17 follow-up: owner reports active GATT transport via Echo Show 5 proxy. HA returned ESPHomeClient, 3 services, 10 characteristics and confirmed disconnection. Full 1911–1914 characteristic identities and absence of 2902 on 1911 confirmed by HA; see [Gate 1 results](GATE_1.md). No credentials or lighting commands had been tested at that gate.

2026-12-18 final follow-up: the owner confirms the final `telink_mesh` integration working with the tested Briloner controller. The previous hardware sessions verified directed power, brightness, RGB, separate white mode using the native HA W control, and settled detail feedback. See [pre-release validation](PRE_RELEASE.md) for scope. No final AwoX hardware result has been provided.
