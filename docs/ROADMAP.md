# Development roadmap

| Gate | Scope | Status |
| --- | --- | --- |
| 0 | Baseline audit/documentation | Complete |
| 1 | Transport diagnostic | Physically verified |
| 2 | Vendor profile and authentication | Physically verified |
| 3 | Address and status | Physically verified on Briloner |
| 4 | Directed on/off | Physically verified on Briloner |
| 5 | Brightness, RGB and separate white | Physically verified, including native HA controls and settled state feedback |
| 6 | Reliability and packaging | Finalization implementation, final HA/Marketplace migration validation pending |
| 7 | First official release | Withheld pending owner approval |

Gates 3–6 were combined with owner approval to reduce installation cycles. The final domain is telink_mesh. See [migration](MIGRATION.md) and [pre-release checklist](PRE_RELEASE.md) for remaining runtime verification. Marketplace supports revision-based development installation and rollback without tagged releases. Keep original MIT credits and AwoX golden vectors. Never conflate factory default credentials, manufacturer ID, mesh address and command vendor ID. Do not infer completion from an advertisement or a passing offline test.
