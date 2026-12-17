# Changelog

## Unreleased — Gate 2

- Add an explicit legacy Telink authentication-only diagnostic for manufacturer ID 0x0211.
- Validate credential lengths, pairing characteristic and reply framing; discard session material and disconnect without lighting or status commands.
- Record successful Gate 1 active GATT transport through the owner's Echo Show 5 proxy.
- Add offline authentication tests and local test instructions. No automatic discovery or lighting support for Lidl yet.

## Gate 1

- Add opt-in, read-only GATT metadata diagnostic via Home Assistant Bluetooth, using a manually entered MAC.
- Add offline fake-client tests for successful enumeration, unavailable target, validation, timeout, cancellation, failure and disconnect handling.
- Preserve upstream AwoX domain, discovery, mesh authentication and light control. Lidl control remains unsupported.
