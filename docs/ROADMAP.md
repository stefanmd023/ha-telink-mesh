# Development roadmap

| Gate | Scope | Status |
| --- | --- | --- |
| 0 | Baseline audit/documentation | Complete |
| 1 | Transport diagnostic | Physically verified |
| 2 | Vendor profile and authentication | Physically verified |
| 3 | Address and status | Physically verified on Briloner |
| 4 | Directed on/off | Physically verified on Briloner |
| 5 | Brightness, RGB and separate white | Physically verified, including native HA controls and settled state feedback |
| 6 | Reliability and packaging | Complete for tested Briloner setup (owner confirmed final HA/Marketplace build working 2026-12-18); AwoX hardware regression not confirmed |
| 7 | First official release | v1.0.0 approved on 2026-12-18; publication tracked in [GitHub Releases](https://github.com/stefanmd023/ha-telink-mesh/releases) |

Gates 3–6 were combined with owner approval to reduce installation cycles. The final domain is telink_mesh. See [migration](MIGRATION.md) and [pre-release checklist](PRE_RELEASE.md) for validation scope and outstanding hardware coverage. Marketplace supports revision-based development installation and rollback without tagged releases. Keep original MIT credits and AwoX golden vectors. Never conflate factory default credentials, manufacturer ID, mesh address and command vendor ID. Do not infer completion from an advertisement or a passing offline test.
