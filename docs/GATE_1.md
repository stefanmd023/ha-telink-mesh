# Gate 1 — GATT transport diagnostic (experimental)

This branch adds an explicitly selected manual-MAC diagnostic to the existing AwoX integration. It does not change automatic discovery (0x0160), the AwoX configuration steps after menu selection, packet encoding, authentication or lighting control. Lidl is not yet a supported light.

## Install for physical test

Use a test HA instance if available. Back up HA and do not install upstream and fork together (same integration domain awox_ble). From the feature branch or reviewed commit, copy the complete custom_components/awox_ble folder into /config/custom_components/awox_ble, then restart HA. No versioned release has been created. A manual copy avoids assumptions about HACS branch support.

Close Briloner Control and disconnect nRF Connect. In Settings > Devices & services > Add integration, search AwoX Connect (BLE Proxy), select Read-only GATT diagnostic, enter the target MAC locally and submit. The normal end of the diagnostic is an abort message saying completed; no config entry or light is created. Open Settings > System > Logs and find "Read-only GATT diagnostic". Copy the backend name and GATT metadata (UUIDs, properties, handles, descriptors). Redact private identifiers in other logs. Confirm the light did not change and the proxy slot is released.

The diagnostic uses HA's connectable BLEDevice lookup and a single BleakClient connection (no retry wrapper to retain the client reference even on partial connect failure). It reports the backend class where available, not a proven physical proxy identifier. Check the HA Bluetooth/proxy diagnostics separately to identify the actual proxy and connection slot. The GATT data may be backend-cached; it does not prove a characteristic is writable/readable or that authentication works. It does not read characteristic values. Timeout is 25 s plus up to 10 s for disconnect. Cleanup is attempted on errors and cancellation; backend failures can prevent confirmation, in which case do not repeat until the connection is cleared.

## Acceptance

- CI passes original protocol tests and new fake-client tests.
- HA config flow loads, normal AwoX setup still works, target is selected explicitly.
- Real connection via intended Echo proxy, GATT 1910–1914 and descriptors recorded.
- No characteristic reads/writes, pairing, notification subscription, persistent entry or lighting changes; no retained slot.
- No authentication/control until separate Gate 2 PR.

Offline tests do not verify HA config flow integration or BLE backend compatibility. The owner performs hardware acceptance. If active GATT is unavailable or connection fails, retain logs and stop rather than introducing a new gateway automatically.
