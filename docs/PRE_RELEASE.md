# Pre-release checklist

The owner approved the first official release (v1.0.0) on 2026-12-18. Publication and its exact tag are tracked on [GitHub Releases](https://github.com/stefanmd023/ha-telink-mesh/releases).

## Confirmed on the previous-domain build

- [x] Active GATT, login, individual address validation and raw notification path through the owner's Echo Show proxy.
- [x] Power state and on/off, brightness at 10/50/100%, red/green/blue.
- [x] Dedicated white control and separate HA RGB/white modes; native W button works.
- [x] Deferred state query returns settled RGB/white detail after one command.
- [x] Controller power-cycle and HA restart recovery.
- [x] Marketplace revision-based installation/update.

Mixed RGB and white was ignored by the target firmware and is intentionally not exposed.

## Final build validation

On 2026-12-18 the owner reported that the final build and checks were complete and working on their Home Assistant installation. The confirmation covers the Briloner controller on the post-rename integration; the checks below are owner-reported, not independently captured individual test logs. PR #10 merged at `c4f7e7023933add043b9579a45793897cc932b7f`; the exact installed revision was not separately recorded.

- [x] Finalization PR [#10](https://github.com/stefanmd023/ha-telink-mesh/pull/10) merged after successful [CI](https://github.com/stefanmd023/ha-telink-mesh/actions/runs/50120908339). The PR head passed 111 offline tests.
- [x] Perform clean migration per MIGRATION.md; verify only telink_mesh folder and new entry for the target.
- [x] Automatic discovery routes Briloner to its credentials step; manual selection and fallback still work.
- [x] Public application credential defaults prefilled and editable; wrong credentials reject safely.
- [x] Enable white mode, verify correct HA light entity, power, brightness, RGB, W button and settled feedback with one command.
- [x] Rapid slider changes, disconnect during pending refresh, HA reload/unload, power cycle, restart and slot release.
- [x] Confirm duplicate guard and no simultaneous old/new sessions.
- [x] Confirm Marketplace name/icon, revision install/update, rollback instructions and logs.
- [ ] AwoX hardware regression if hardware becomes available. The final AwoX changes have offline regression coverage, but no AwoX-specific hardware result has been supplied.
- [x] Document known limitations and distinguish owner hardware confirmation from offline tests.
- [x] Owner explicitly approved the first official release on 2026-12-18 after the outstanding AwoX hardware limitation was disclosed.

Tests are not a substitute for runtime validation. Hardware coverage is limited to the reported Briloner setup. Do not infer universal compatibility from these results. The AwoX hardware regression remains a follow-up, not a claim of validation.
