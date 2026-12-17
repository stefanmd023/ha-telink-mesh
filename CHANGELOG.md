# Changelog

## Unreleased — Pre-release finalization

- Rename the single installable domain to `telink_mesh`; provide a documented clean migration and duplicate legacy-entry guard. No automatic registry rewrites or release tag.
- Discover both vendor profiles, add Briloner candidate selection and editable public application defaults, keep separate white mode optional. Remove experimental user-facing labels for the validated profile.
- Harden AwoX packet validation, directed lighting destinations, pairing replies, stale callbacks and connection cleanup; retain golden vectors and profile defaults. Harden Briloner disconnect handling and pending refresh invalidation.
- Record physical RGB, white, native UI and settled state tests; document current capabilities, limitations, Marketplace installation and final validation checklist.


## Unreleased — Briloner transition-aware feedback

- Physical tests confirm correct final white and RGB detail decoding; immediate reads during device-side fades report intermediate channel values.
- Debounce a single directed detail read two seconds after the final lighting write. Keep online status notifications active, retain last reported colour until fresh detail arrives, expose `refresh_pending`, and invalidate queued reads on disconnect/unload or new commands. No periodic polling or automatic lighting-command resend. The initial settling interval needs hardware confirmation.


## Unreleased — Briloner white mode and status correction

- Record successful physical power, RGB, dimmer, white-only and recovery tests. Mixed RGB and white was ignored by target firmware.
- Query detailed device state using EA/EB subtype 0 and decode fields using the Android app's observed layout.
- Expose separate RGB and fixed white modes on previously opted-in entries, using the master dimmer for white. Preserve entity ID and config entry; no migration or factory reset. Retest revised feedback and mode switching on hardware.


## Unreleased — Combined Gates 3–6 (experimental)

- Record successful Briloner login and add a separate manual Briloner light profile, validated notifications, individual addressing, directed power and brightness/color commands, and opt-in experimental RGBW.
- Add reconnect/unload handling and profile-specific state feedback. Hardware acceptance remains pending; retain the existing domain and AwoX defaults.
- Update GitHub Actions to Node 24-based action versions.


## Unreleased — Gate 2

- Add an explicit legacy Telink authentication-only diagnostic for manufacturer ID 0x0211.
- Validate credential lengths, pairing characteristic and reply framing; discard session material and disconnect without lighting or status commands.
- Record successful Gate 1 active GATT transport through the owner's Echo Show 5 proxy.
- Add offline authentication tests and local test instructions. No automatic discovery or lighting support for Lidl yet.

## Gate 1

- Add opt-in, read-only GATT metadata diagnostic via Home Assistant Bluetooth, using a manually entered MAC.
- Add offline fake-client tests for successful enumeration, unavailable target, validation, timeout, cancellation, failure and disconnect handling.
- Preserve upstream AwoX domain, discovery, mesh authentication and light control. Lidl control remains unsupported.
