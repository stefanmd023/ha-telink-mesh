# Development instructions

This MIT-licensed fork of cibkp89/awox_ble supports legacy Telink Mesh lighting via Home Assistant Bluetooth. Read docs/PROTOCOL.md, HARDWARE.md, ROADMAP.md, TESTING.md, MIGRATION.md and PRE_RELEASE.md before changes.

- Use a feature branch and reviewed PR. Keep main stable; no merge, tag or release without explicit owner approval. Preserve upstream copyright and LICENSE; use independently implemented protocol facts or compatible licensed sources, never copy GPL code into this MIT fork.
- The installable domain is telink_mesh. The historical awox_ble domain requires documented clean migration. Never directly edit Home Assistant internal storage. Preserve vendor-specific defaults and AwoX golden vectors.
- Use HA native connectable Bluetooth APIs. Raw ESPHome fallback uses private backend APIs; the owner's Echo Show proxy has been tested with Briloner. Do not generalize hardware compatibility or claim live validation from unit tests.
- Never commit actual device MAC addresses, private mesh credentials, session material or unredacted logs. The public Briloner Control 1.84 application defaults are allowed as editable setup suggestions; never brute force, reset or provision devices.
- Validate profile, authentication replies, individual mesh addresses, vendor, packet size and checksums. No OTA, credential changes or broadcast lighting control. AwoX retains a read-only status discovery query where needed. Stop on ambiguous identities or unconfirmed cleanup.
- Briloner supports separate RGB and white modes; never advertise simultaneous RGBW mixing on the tested controller. Report actual feedback, not fabricated state. Retain the coalesced post-transition query; no periodic state polling.
- Add regression tests and report results separately from hardware validation. No public release until the owner completes the checklist and approves it.
- Use Marketplace (formerly HACS) terminology; install/update by reviewed Git revision without a release tag. Keep the hacs.json metadata filename, record revisions in test reports and rollback instructions.
