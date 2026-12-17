"""Constants for awox_ble."""

DOMAIN = "telink_mesh"
LEGACY_DOMAIN = "awox_ble"

CONF_MESH_NAME = "mesh_name"
CONF_MESH_PASSWORD = "mesh_password"
CONF_MESH_ID = "mesh_id"
CONF_KEEP_CONNECTED = "keep_connected"
CONF_TEST = "test_connection"

TELINK_MANUFACTURER_ID = 0x0160  # 352

# Advertised manufacturer identifier; not proof of command vendor or mesh address.
BRILONER_MANUFACTURER_ID = 0x0211  # 529

CONF_PROFILE = "profile"
PROFILE_BRILONER = "briloner"
CONF_WHITE_MODE = "white_mode"
CONF_ISOLATED = "isolated_controller"

# Public application defaults from Briloner Control 1.84, not installation secrets.
DEFAULT_BRILONER_MESH_NAME = "BleMesh"
DEFAULT_BRILONER_MESH_PASSWORD = "mesh123"
