# Migration from awox_ble to telink_mesh

The integration has a single installable domain: `telink_mesh`. Home Assistant identifies config entries and entity registry entries by integration domain, so a Marketplace file update alone cannot transfer them. This project intentionally does not rewrite `.storage` or change the domain of a live config entry. A one-time clean migration is required. Fresh installations skip this guide.

## Before updating

1. Make a full Home Assistant backup, including configuration, registries and custom components. Keep the known-good old revision: `e24e0f922a177365987a300550691d395b820214`.
2. Record each existing light's entity ID, friendly name, area, device-based automations, labels and configuration (profile, mesh credentials, white-mode choice). Keep credentials locally, never in issue reports.
3. Note automations, scenes and dashboards that reference the device/entity. In particular, device IDs will change and entity history/registry metadata may not carry over automatically.

## Clean migration

1. In Settings > Devices & services, remove the old Telink Mesh (`awox_ble`) config entry for each device being migrated. This removes its entity and releases the active BLE connection; do not reset or unpair the physical light.
2. Remove the old integration installation from Marketplace. If the repository entry remains, reinstall using the new revision. For a manual installation remove only the old fork's `/config/custom_components/awox_ble/` folder after removing its entries. Do not delete an unrelated upstream installation or its entries.
3. Install the official v1.0.0 release (or a reviewed new revision) via Marketplace, or manually copy the new `telink_mesh` directory. Verify `/config/custom_components/telink_mesh/manifest.json` exists and the obsolete fork folder is not left installed. If Marketplace cannot switch the folder automatically, uninstall the old package and add/install the repository again. Restart Core.
4. Add Telink Mesh using discovery or the manual profile. For Briloner RGBW, confirm the known credentials, isolate the target and enable separate white mode. The same radio is identified by its MAC but has a new config entry.
5. Rename the new entity in HA to the previous entity ID if available, restore its friendly name/area/labels, and update device-based automations. Check entity-based automations, scenes and dashboards. Do not assume the old device ID or historical registry information is preserved.
6. Verify power, brightness, RGB, dedicated white, settled feedback, reload/restart, and proxy slot release. See the [pre-release checklist](PRE_RELEASE.md).

The new integration refuses setup for an address still configured under `awox_ble`, including disabled entries (ignored discoveries are not active configurations). This is a safeguard, not automatic migration. Do not operate the same device with both integrations.

## Rollback

Restore the full pre-migration HA backup for the best chance of preserving previous config entries, device IDs, entity IDs and metadata. Otherwise remove the new entry/package, reinstall the old revision above via Marketplace and restart Core, then reconfigure and restore references manually. No factory reset or provisioning of the controller is needed.

This is a clean migration procedure, not an automatic migration. On 2026-12-18 the owner confirmed the final build and migration working on their Briloner HA installation; this is not a guarantee of migration behavior on every system.
