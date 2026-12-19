from io import StringIO

import pytest

from bottles.backend.models.config import BottleConfig
from bottles.backend.models.samples import Samples
from bottles.backend.wine.winecommand import WineEnv


def _reload(config):
    stream = StringIO()
    assert config.dump(stream).status is True
    stream.seek(0)
    result = BottleConfig.load(stream)
    assert result.status is True
    return result.data


def test_bottle_notes_survive_config_serialization():
    config = BottleConfig(
        Name="Test", Notes="Installation notes\nSecond line: <text> & symbols"
    )

    assert _reload(config).Notes == config.Notes


@pytest.mark.parametrize(
    "excluded_defaults",
    [
        ["XDG_CONFIG_HOME"],
        ["XCURSOR_SIZE", "XDG_CONFIG_HOME"],
        ["XCURSOR_SIZE", "XDG_CONFIG_HOME", "XMODIFIERS"],
        [
            "MANGOHUD_CONFIG",
            "XCURSOR_SIZE",
            "XDG_CONFIG_HOME",
            "XMODIFIERS",
        ],
    ],
)
def test_load_migrates_default_inherited_environment(monkeypatch, excluded_defaults):
    legacy_defaults = [
        name
        for name in Samples.default_inherited_environment
        if name not in excluded_defaults
    ]
    config = BottleConfig(
        Limit_System_Environment=True,
        Inherited_Environment_Variables=legacy_defaults,
    )
    monkeypatch.setenv("XMODIFIERS", "@im=fcitx")
    monkeypatch.setenv("XDG_CONFIG_HOME", "/var/config")

    loaded = _reload(config)
    env = WineEnv(allowed_keys=loaded.Inherited_Environment_Variables)

    assert env.get()["envs"]["XMODIFIERS"] == "@im=fcitx"
    assert env.get()["envs"]["XDG_CONFIG_HOME"] == "/var/config"


@pytest.mark.parametrize(
    "limit_environment,inherited",
    [
        (False, []),
        (True, ["DISPLAY"]),
        (True, ["DISPLAY", "CUSTOM_VARIABLE"]),
    ],
)
def test_load_preserves_custom_inherited_environment(limit_environment, inherited):
    config = BottleConfig(
        Limit_System_Environment=limit_environment,
        Inherited_Environment_Variables=inherited,
    )

    loaded = _reload(config)

    assert loaded.Inherited_Environment_Variables == inherited


def test_load_sanitizes_external_program_path_fields():
    result = BottleConfig._fill_with(
        {
            "External_Programs": {
                "game": {
                    "path": "  /games/game.exe  ",
                    "path_override": "'/games/game.exe'",
                    "windows_path": "D:\\Games\\game.exe",
                    "path_mode": 99,
                }
            }
        }
    )

    assert result.ok
    program = result.data.External_Programs["game"]
    assert program["path"] == "/games/game.exe"
    assert program["path_override"] is None
    assert "windows_path" not in program
    assert program["path_mode"] == 0


def test_load_migrates_legacy_winebridge_and_discards_stale_keys():
    result = BottleConfig._fill_with(
        {
            "Winebridge": True,
            "Parameters": {
                "show_component_updates": True,
                "fsr_level": 4,
            },
        }
    )

    assert result.ok
    assert result.data.Parameters.winebridge is True
    assert result.data.Parameters.fsr_sharpening_strength == 4
    assert not hasattr(result.data, "Winebridge")
    assert "show_component_updates" not in result.data.Parameters


def test_load_preserves_current_fsr_level_over_legacy_value():
    result = BottleConfig._fill_with(
        {
            "Parameters": {
                "fsr_sharpening_strength": 7,
                "fsr_level": 4,
            }
        }
    )

    assert result.ok
    assert result.data.Parameters.fsr_sharpening_strength == 7


def test_load_discards_legacy_component_update_preference():
    result = BottleConfig._fill_with({"Parameters": {"show_component_updates": False}})

    assert result.ok
    assert "show_component_updates" not in result.data.Parameters
