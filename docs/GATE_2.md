# Gate 2 — authentication-only diagnostic

> Historical milestone instructions for the original `awox_ble` development domain. For current setup, use the [README](../README.md); existing installations must follow [migration](MIGRATION.md).

Gate 1 active transport passed on the owner's Echo Show 5 proxy (backend ESPHomeClient). The new manual diagnostic is limited to devices advertising manufacturer ID 0x0211 and the expected legacy Telink service/pairing characteristic. This is not automatic Lidl discovery or light configuration.

## Local physical test

1. Install the reviewed Git revision through Marketplace (see [installation instructions](../README.md#installation-and-initial-diagnostic)). Restart Home Assistant Core if the existing Python config flow has already been imported; refresh the UI if menu text is stale.
2. Close Briloner Control and nRF Connect. In Settings > Devices & services > Add integration > Telink Mesh, select **Test Telink Mesh authentication**.
3. Enter the controller's actual MAC locally and known mesh credentials. TelinkPP documents factory candidates `telink_mesh1` / `123`, not verified on this controller. Test only if appropriate; do not reset or repeatedly guess if rejected.
4. Submit once. Success shows "Mesh authentication accepted and disconnected" and backend. The diagnostic does not create an integration entry or change lights. A rejection or unexpected response is a stop point; report only the displayed error and redacted diagnostic message.
5. Search HA logs for "Mesh authentication diagnostic". Do not share Bluetooth captures, raw pairing replies, actual credentials or session material. Verify slot release and that lights are unchanged.

## Implementation and limits

Use existing MIT-licensed telink.py pair request and session key functions, one write with response to 1914 and one read from 1914 after a 300 ms delay (behavior documented in [Python Dimond](https://github.com/google/python-dimond/blob/master/dimond/__init__.py)). Reject missing service/characteristic, invalid UTF-8 credential byte lengths, explicit 0x0E rejection and short/unexpected replies. An acceptance opcode 0x0D plus 8 challenge bytes permits local session-key derivation; this does not independently prove peer possession of the session key or command compatibility. Do not retain or log credentials, frames, or key.

No Bluetooth bonding, provisioning, OTA, status writes, notification subscription, mesh address discovery, command encoder changes, broadcast or lighting control. No entry, reconnect, or retry. Bounded disconnect attempted even on failure or cancellation. If cleanup is unconfirmed, stop and check the connection before retrying. Manufacturer company ID is not yet asserted to be the command vendor ID. Vendor-specific packet encoding and directed status are deferred to Gate 3.

Offline fake-client tests exercise acceptance, padded and malformed replies, rejection, wrong profile, credential validation, timeout, cancellation and cleanup. HA UI and actual authentication require manual testing. A successful response is a Gate 2 login acceptance, not proof of end-to-end control.

## Physical result

Owner confirmed a successful login and disconnection via ESPHomeClient, using locally supplied Briloner-specific credentials derived from the Android application's initialization. Generic Telink defaults were rejected. Credentials are not reproduced here. No lighting commands were sent. Gate 2 login acceptance passed; encrypted command delivery remains to be verified.
