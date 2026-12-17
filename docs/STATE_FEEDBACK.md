# Briloner transition-aware state feedback

> Historical milestone instructions for the original `awox_ble` development domain. For current setup, use the [README](../README.md); existing installations must follow [migration](MIGRATION.md).

Physical validation confirmed that white mode and RGB state decode correctly after the controller settles. An immediate query could report intermediate brightness and channel values, while a second identical command five seconds later returned the expected values. In particular, white 10 returned master brightness 4% and W 255; full red returned RGB 255/0/0 and master brightness 100%.

The integration now schedules one directed detail query two seconds after the final lighting write. This is a conservative initial delay, not a measured minimum. It does not delay the lighting write or poll periodically. Multiple rapid commands replace the pending query. Queries and writes share the same lock; in-flight GATT operations finish without cancellation. Disconnection, session replacement and unload invalidate pending reads. The last received detail stays visible during the settling window; `refresh_pending` indicates that a follow-up is pending. A failed/timed-out query clears the detail rather than inventing a confirmed state.

## Retest

Install the reviewed Git revision through Marketplace and restart Home Assistant Core. Use the existing entity; no config migration is required.

- Send `white: 255` once, then `white: 10` once. After each action wait around 3–5 seconds before reading attributes. Expect `refresh_pending: false`, `reported_white: 255`, `reported_brightness_pct: 4` and HA brightness around 10 at the low setting.
- Send RGB 255/0/0 with brightness 100% once. After settling expect `reported_rgb: 255, 0, 0` and `reported_brightness_pct: 100`.
- Move the brightness or colour slider rapidly, then stop. Confirm the final state matches the last command without needing a second call.
- Power-cycle and reload the integration to check no deferred reads survive a disconnected session.

No AwoX changes. Do not claim the delay is sufficient until the single-command physical tests pass.

## Physical result

Owner confirmed a single RGB command returned the expected full red and master brightness 100%, with `refresh_pending: false`; native HA white mode also worked. The two-second delay was sufficient on the tested device. Retest after the domain migration; other firmware timing remains unknown.
