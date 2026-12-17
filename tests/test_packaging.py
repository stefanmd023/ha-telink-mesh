"""Repository layout and translation contract tests."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
PACKAGE = ROOT / "custom_components" / "telink_mesh"


def test_single_installable_domain_and_manifest():
    packages = [p.name for p in (ROOT / "custom_components").iterdir() if (p / "manifest.json").is_file()]
    assert packages == ["telink_mesh"]
    manifest = json.loads((PACKAGE / "manifest.json").read_text())
    assert manifest["domain"] == PACKAGE.name and manifest["name"] == "Telink Mesh"
    assert manifest["config_flow"] is True
    assert {p["manufacturer_id"] for p in manifest["bluetooth"] if p["connectable"]} == {0x0160, 0x0211}
    assert (PACKAGE / "brand" / "icon.png").is_file()
    assert (PACKAGE / "brand" / "icon@2x.png").is_file()
    assert json.loads((ROOT / "hacs.json").read_text())["name"] == manifest["name"]


def test_translations_cover_flow():
    strings = json.loads((PACKAGE / "strings.json").read_text())["config"]
    for locale in ("en", "de"):
        translated = json.loads((PACKAGE / "translations" / f"{locale}.json").read_text())["config"]
        for section in ("step", "error", "abort"):
            assert set(translated[section]) == set(strings[section])
        for step, value in strings["step"].items():
            for section in ("menu_options", "data"):
                if section in value:
                    assert set(translated["step"][step][section]) == set(value[section])
    tree = ast.parse((PACKAGE / "config_flow.py").read_text())
    forms = {node.value for node in ast.walk(tree) if isinstance(node, ast.keyword)
             and node.arg == "step_id" and isinstance(node.value, ast.Constant)}
    assert all(node.value in strings["step"] for node in forms)
    assert strings["step"]["briloner_credentials"]["data"].keys() == {"mesh_name", "mesh_password", "isolated_controller", "white_mode"}
