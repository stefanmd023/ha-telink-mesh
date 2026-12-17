"""Exercise config-flow routing with explicit HA/BLE interface stubs.

Uses real voluptuous schemas and protocol helpers, not Home Assistant Core.
"""
import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

MAC = "A4:C1:38:00:11:22"


class Abort(Exception):
    pass


class FakeFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    async def async_set_unique_id(self, address):
        self.unique_id = address

    def _abort_if_unique_id_configured(self):
        if self.unique_id in self.current:
            raise Abort("already_configured")

    def _async_current_ids(self, **kwargs):
        return self.current

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_show_menu(self, **kwargs):
        return {"type": "menu", **kwargs}

    def async_abort(self, **kwargs):
        return {"type": "abort", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


class FakeSelector:
    def __init__(self, config):
        self.config = config

    def __call__(self, value):
        return value


def adv(manufacturer=0x0211, name="TestLamp", address=MAC):
    return SimpleNamespace(
        address=address, name=name, manufacturer_data={manufacturer: b""},
        rssi=-60, source="fake-proxy",
    )


def legacy(address=MAC, source="user"):
    return SimpleNamespace(source=source, unique_id=address.lower(), data={"address": address})


@pytest.fixture
def env(monkeypatch):
    def module(name, **attrs):
        mod = ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
        return mod

    package = "_flow_test"
    module(package, __path__=[str(Path(__file__).parents[1] / "custom_components" / "telink_mesh")])
    module("bleak", BleakClient=Mock())
    module("homeassistant")
    module("homeassistant.components")
    bluetooth = module(
        "homeassistant.components.bluetooth",
        BluetoothServiceInfoBleak=SimpleNamespace,
        async_discovered_service_info=Mock(return_value=[adv()]),
        async_ble_device_from_address=Mock(),
        async_last_service_info=Mock(return_value=adv()),
    )
    module("homeassistant.config_entries", ConfigFlow=FakeFlow, ConfigFlowResult=dict)
    module("homeassistant.const", CONF_ADDRESS="address")
    module("homeassistant.helpers")
    module(
        "homeassistant.helpers.selector", TextSelector=FakeSelector,
        TextSelectorConfig=lambda **kw: kw, TextSelectorType=SimpleNamespace(PASSWORD="password"),
    )
    fake_awox = module(
        package + ".device",
        AwoxAuthError=type("AwoxAuthError", (Exception,), {}),
        AwoxNotFound=type("AwoxNotFound", (Exception,), {}),
        AwoxLamp=Mock(),
    )
    lamp = SimpleNamespace(async_probe=AsyncMock(return_value={"mesh_id": 7, "notify_mode": "esphome-raw"}))
    briloner = module(package + ".briloner_device", BrilonerLamp=Mock(return_value=lamp))
    flow_mod = importlib.import_module(package + ".config_flow")
    flow = flow_mod.TelinkMeshConfigFlow()
    flow.context = {}
    flow.current = set()
    flow.hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=Mock(return_value=[])))
    yield SimpleNamespace(flow=flow, mod=flow_mod, bluetooth=bluetooth, lamp=lamp,
                          briloner=briloner, awox=fake_awox)
    for name in list(sys.modules):
        if name.startswith(package + "."):
            sys.modules.pop(name)


def run(coro):
    return asyncio.run(coro)


def inputs(**kwargs):
    return {
        "mesh_name": "TestMesh", "mesh_password": "secret12",
        "isolated_controller": True, "white_mode": True, **kwargs,
    }


def test_briloner_discovery_and_defaults(env):
    result = run(env.flow.async_step_bluetooth(adv()))
    assert result["step_id"] == "briloner_credentials"
    assert env.flow.unique_id == MAC
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults["mesh_name"] == "BleMesh"
    assert defaults["mesh_password"] == "mesh123"
    assert defaults["white_mode"] is False
    assert defaults["isolated_controller"] is False
    env.briloner.BrilonerLamp.assert_not_called()


def test_awox_discovery_stays_separate(env):
    result = run(env.flow.async_step_bluetooth(adv(0x0160)))
    assert result["step_id"] == "credentials"
    env.briloner.BrilonerLamp.assert_not_called()


@pytest.mark.parametrize("info, reason", [(adv(0x9999), "unsupported_profile"),
                                        (adv(name="unpaired"), "unpaired")])
def test_unsupported_discovery(env, info, reason):
    assert run(env.flow.async_step_bluetooth(info))["reason"] == reason


def test_ambiguous_manufacturer_discovery(env):
    info = adv()
    info.manufacturer_data[0x0160] = b""
    assert run(env.flow.async_step_bluetooth(info))["reason"] == "unsupported_profile"


def test_legacy_conflict_before_login(env):
    env.flow.hass.config_entries.async_entries.return_value = [legacy()]
    assert run(env.flow.async_step_bluetooth(adv()))["reason"] == "legacy_configured"
    assert run(env.flow.async_step_briloner({"address": MAC}))["reason"] == "legacy_configured"
    env.briloner.BrilonerLamp.assert_not_called()


def test_ignored_legacy_discovery_is_not_active_entry(env):
    env.flow.hass.config_entries.async_entries.return_value = [legacy(source="ignore")]
    assert run(env.flow.async_step_bluetooth(adv()))["step_id"] == "briloner_credentials"


def test_manual_selection_and_entry(env):
    result = run(env.flow.async_step_briloner())
    assert result["step_id"] == "briloner"
    result = run(env.flow.async_step_briloner({"address": MAC.lower()}))
    assert result["step_id"] == "briloner_credentials"
    result = run(env.flow.async_step_briloner_credentials(inputs()))
    assert result["type"] == "create_entry"
    assert result["title"] == "Briloner RGB + White"
    assert result["data"]["profile"] == "briloner"
    assert result["data"]["white_mode"] is True
    assert result["data"]["mesh_id"] == 7
    assert result["data"]["address"] == MAC
    env.lamp.async_probe.assert_awaited_once()


def test_manual_fallback(env):
    env.bluetooth.async_discovered_service_info.return_value = []
    result = run(env.flow.async_step_briloner())
    assert result["step_id"] == "briloner"
    assert list(result["data_schema"].schema.values()) == [str]


@pytest.mark.parametrize("data, field", [(inputs(isolated_controller=False), "isolated_controller"),
                                       (inputs(mesh_name="é" * 9), "mesh_name"),
                                       (inputs(mesh_password=""), "mesh_password")])
def test_input_validation_before_connect(env, data, field):
    run(env.flow.async_step_bluetooth(adv()))
    result = run(env.flow.async_step_briloner_credentials(data))
    assert field in result["errors"]
    env.briloner.BrilonerLamp.assert_not_called()


def test_rejected_credentials(env):
    run(env.flow.async_step_bluetooth(adv()))
    env.lamp.async_probe.side_effect = env.mod.AuthRejected("rejected")
    result = run(env.flow.async_step_briloner_credentials(inputs()))
    assert result["errors"]["base"] == "invalid_auth"


def test_cleanup_failure_aborts(env):
    run(env.flow.async_step_bluetooth(adv()))
    env.lamp.async_probe.side_effect = env.mod.ProbeCleanupError("failed")
    assert run(env.flow.async_step_briloner_credentials(inputs()))["reason"] == "gatt_cleanup_failed"


def test_duplicate_current_entry(env):
    env.flow.current = {MAC}
    with pytest.raises(Abort, match="already_configured"):
        run(env.flow.async_step_bluetooth(adv()))
    env.briloner.BrilonerLamp.assert_not_called()


def test_diagnostics_do_not_use_configured_legacy_device(env):
    env.flow.hass.config_entries.async_entries.return_value = [legacy()]
    assert run(env.flow.async_step_gatt_probe({"address": MAC}))["reason"] == "legacy_configured"
    auth = {"address": MAC, "mesh_name": "TestMesh", "mesh_password": "secret12"}
    assert run(env.flow.async_step_auth_probe(auth))["reason"] == "legacy_configured"
