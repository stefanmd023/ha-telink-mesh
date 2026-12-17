# Development roadmap

All versions below are milestone labels, not released package versions. Existing integration is 0.3.0; do not downgrade its manifest or publish a release until naming/version scheme is reviewed.

| Gate | Scope | Acceptance |
| --- | --- | --- |
| 0 | Baseline audit/documentation | Documentation-only PR, owner review |
| 1 | Transport diagnostic | Connectable device selection using HA, enumerate services/characteristics and properties, read optional standard Device Information only, disconnect; no writes |
| 2 | Vendor profile and authentication | Preserve AwoX tests; explicit target profile, validated credentials and pair reply; bounded opt-in login with no lighting/status writes; release slot |
| 3 | Address and status | Independently validate vendor/opcodes and targeted destination; reject invalid checksums; confirm notification backend or document limitations; never broadcast power |
| 4 | Directed on/off | Owner opt-in single-device test; physical confirmation and valid status if supported; no collateral device changes |
| 5 | Brightness and color | Test brightness limits, RGB primaries and white behavior; advertise only verified HA capabilities |
| 6 | Reliability and packaging | Restart, reconnect, unload, slot contention, duplicate integration handling; rename domain separately, update metadata/docs/CI; Marketplace packaging validation |
| 7 | Release | Owner approval, tagged release with known limitations and rollback instructions |

Owner approved combining Gates 3–6 into one experimental implementation PR to reduce HA update cycles. Physical acceptance remains sequential. Domain migration and release remain separate. Marketplace supports revision-based development installation and rollback without tagged releases. Keep existing domain initially for minimal diffs; use a test HA instance or avoid installing upstream and fork simultaneously. Preserve AwoX profile and golden vectors. Do not merge automatically. If Echo backend fails active GATT, report exact limitation; consider an ESPHome active proxy only after evidence and owner approval.

Never conflate factory default credentials, manufacturer ID, mesh address and command vendor ID. Do not infer completion from an advertisement or a passing offline test.
