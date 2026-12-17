# Pre-release checklist

No release, tag or manifest-version bump has been made. The first public release is intentionally withheld for owner approval.

## Confirmed on the previous-domain build

- [x] Active GATT, login, individual address validation and raw notification path through the owner's Echo Show proxy.
- [x] Power state and on/off, brightness at 10/50/100%, red/green/blue.
- [x] Dedicated white control and separate HA RGB/white modes; native W button works.
- [x] Deferred state query returns settled RGB/white detail after one command.
- [x] Controller power-cycle and HA restart recovery.
- [x] Marketplace revision-based installation/update.

Mixed RGB and white was ignored by the target firmware and is intentionally not exposed.

## Final build validation

- [ ] Merge reviewed finalization PR only after CI passes.
- [ ] Perform clean migration per MIGRATION.md; verify only telink_mesh folder and new entry for the target.
- [ ] Automatic discovery routes Briloner to its credentials step; manual selection and fallback still work.
- [ ] Public application credential defaults prefilled and editable; wrong credentials reject safely.
- [ ] Enable white mode, verify correct HA light entity, power, brightness, RGB, W button and settled feedback with one command.
- [ ] Rapid slider changes, disconnect during pending refresh, HA reload/unload, power cycle, restart and slot release.
- [ ] Confirm duplicate guard and no simultaneous old/new sessions.
- [ ] Confirm Marketplace name/icon, revision install/update, rollback instructions and logs.
- [ ] AwoX hardware regression if available (offline golden vectors alone are not hardware validation).
- [ ] Document any remaining limitations, then obtain owner approval for the first release.

Tests are not a substitute for runtime validation. Only the owner can execute these hardware and Marketplace checks on their HA instance.
