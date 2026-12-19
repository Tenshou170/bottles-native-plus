import shlex

from bottles.backend.models.config import BottleConfig
from bottles.backend.models.result import Result
from bottles.backend.wine.start import Start
from bottles.backend.wine.wineprogram import WineProgram


def _make_config() -> BottleConfig:
    return BottleConfig(Name="TestBottle", Path="TestBottlePath", Environment="Custom")


def test_start_background_adds_switch_and_forwards_sandbox(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    monkeypatch.setattr(Start, "launch", fake_launch)

    Start(_make_config()).run(
        file=r"'C:\Program Files\Example\example.exe'",
        terminal=False,
        background=True,
        sandbox_override="off",
    )

    assert captured["args"][0] == (r"/b /wait 'C:\Program Files\Example\example.exe'")
    assert captured["sandbox_override"] == "off"
    assert captured["use_umu"] is None


def test_start_places_unix_path_after_all_options(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    monkeypatch.setattr(Start, "launch", fake_launch)

    Start(_make_config()).run(
        file="/tmp/example.exe",
        terminal=False,
        background=True,
    )

    assert captured["args"][0] == "/b /wait /unix /tmp/example.exe"


def test_start_keeps_unix_working_directory_on_host(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    def fail_conversion(*_args, **_kwargs):
        raise AssertionError("unix working directory was converted")

    monkeypatch.setattr(Start, "launch", fake_launch)
    monkeypatch.setattr(
        "bottles.backend.wine.start.WinePath.to_windows",
        fail_conversion,
    )

    Start(_make_config()).run(
        file="/games/Example/example.exe",
        cwd="/games/Example",
        terminal=False,
        host_cwd=True,
    )

    assert captured["args"][0] == "/wait /unix /games/Example/example.exe"
    assert captured["cwd"] == "/games/Example"


def test_start_quotes_external_unix_path(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    monkeypatch.setattr(Start, "launch", fake_launch)

    Start(_make_config()).run(
        file="'/games/KeePass Portable/KeePass.exe'",
        cwd="/games/KeePass Portable",
        terminal=False,
        host_cwd=True,
    )

    assert captured["args"][0] == ("/wait /unix '/games/KeePass Portable/KeePass.exe'")
    assert captured["cwd"] == "/games/KeePass Portable"


def test_start_converts_unix_working_directory(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    def fake_to_windows(self, path, native=False, sandbox_override=None):
        captured["converted_cwd"] = path
        captured["native"] = native
        captured["conversion_sandbox_override"] = sandbox_override
        return r"Z:\Games\Example"

    monkeypatch.setattr(Start, "launch", fake_launch)
    monkeypatch.setattr(
        "bottles.backend.wine.start.WinePath.to_windows",
        fake_to_windows,
    )

    Start(_make_config()).run(
        file="/games/Example/example.exe",
        cwd="/games/Example",
        terminal=False,
        sandbox_override="off",
    )

    assert captured["converted_cwd"] == "/games/Example"
    assert captured["native"] is False
    assert captured["conversion_sandbox_override"] == "off"
    assert captured["args"][0] == (
        r"/wait /d 'Z:\Games\Example' /unix /games/Example/example.exe"
    )


def test_start_converts_unix_working_directory_for_windows_path(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    def fake_to_windows(self, path, native=False, sandbox_override=None):
        captured["converted_cwd"] = path
        captured["native"] = native
        captured["conversion_sandbox_override"] = sandbox_override
        return r"Z:\Games\Example"

    monkeypatch.setattr(Start, "launch", fake_launch)
    monkeypatch.setattr(
        "bottles.backend.wine.start.WinePath.to_windows",
        fake_to_windows,
    )

    Start(_make_config()).run(
        file=r"C:\Games\Example\example.exe",
        cwd="/games/Example",
        terminal=False,
        background=True,
        sandbox_override="off",
    )

    assert captured["converted_cwd"] == "/games/Example"
    assert captured["native"] is False
    assert captured["conversion_sandbox_override"] == "off"
    assert captured["args"][0] == (
        r"/b /wait /d 'Z:\Games\Example' C:\Games\Example\example.exe"
    )


def test_start_uses_wine_directory_option(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    monkeypatch.setattr(Start, "launch", fake_launch)

    Start(_make_config()).run(
        file=r"'C:\Program Files\Example\example.exe'",
        cwd=r"C:\Working Dir",
        terminal=False,
        background=True,
    )

    assert captured["args"][0] == (
        r"/b /wait /d 'C:\Working Dir' 'C:\Program Files\Example\example.exe'"
    )


def test_wine_program_forwards_sandbox_override(monkeypatch):
    captured = {}

    class FakeWineCommand:
        def __init__(self, _config, **kwargs):
            captured.update(kwargs)

        @staticmethod
        def run():
            return Result(True)

    monkeypatch.setattr(
        "bottles.backend.wine.wineprogram.WineCommand",
        FakeWineCommand,
    )

    result = WineProgram(_make_config()).launch(sandbox_override="off")

    assert result.status is True
    assert captured["sandbox_override"] == "off"
    assert captured["use_umu"] is False


def test_proton_umu_launches_executable_directly(monkeypatch, tmp_path):
    captured = {}
    converted_paths = []
    prefix = tmp_path / "prefix"
    dosdevices = prefix / "pfx" / "dosdevices"
    target = tmp_path / "extra"
    target.mkdir()
    dosdevices.mkdir(parents=True)
    (target / "Example Game").mkdir()
    executable = target / "Example Game" / "launcher.exe"
    executable.touch()
    (dosdevices / "d:").symlink_to(target)
    mapped_executable = dosdevices / "d:" / "Example Game" / "launcher.exe"

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    def fake_to_unix(self, path, native=False, sandbox_override=None):
        converted_paths.append(path)
        return str(mapped_executable)

    monkeypatch.setattr(Start, "launch", fake_launch)
    monkeypatch.setattr(
        "bottles.backend.wine.start.ManagerUtils.is_proton_bottle",
        lambda _config: True,
    )
    monkeypatch.setattr(
        "bottles.backend.wine.start.WinePath.to_unix",
        fake_to_unix,
    )
    config = BottleConfig(
        Name="TestBottle",
        Path="TestBottlePath",
        Environment="Custom",
        Runner="DW-Proton Latest",
    )
    config.Parameters.use_umu = True

    Start(config).run(
        file=r"'D:\Example Game\launcher.exe'",
        args="--safe-mode",
        terminal=False,
    )

    assert converted_paths == [r"D:\Example Game\launcher.exe"]
    assert captured["args"] == f"{shlex.quote(str(executable))} --safe-mode"


def test_start_run_returns_the_launch_result(monkeypatch):
    launched = Result(False, message="Command exited with status 67.")
    monkeypatch.setattr(Start, "launch", lambda _self, **_kwargs: launched)

    assert Start(_make_config()).run(file="/tmp/setup.exe") is launched


def test_wine_program_keeps_the_exit_status_of_the_last_launch(monkeypatch):
    class FakeWineCommand:
        returncode = 67

        def __init__(self, _config, **_kwargs):
            pass

        def run(self):
            return Result(False, message="Command exited with status 67.")

    monkeypatch.setattr(
        "bottles.backend.wine.wineprogram.WineCommand",
        FakeWineCommand,
    )
    program = WineProgram(_make_config())
    assert program.returncode is None

    program.launch()

    assert program.returncode == 67


def test_start_uses_unix_switch_for_path_through_drive_symlink(monkeypatch):
    captured = {}

    def fake_launch(self, **kwargs):
        captured.update(kwargs)
        return Result(True)

    monkeypatch.setattr(Start, "launch", fake_launch)

    path = "/bottles/Test/dosdevices/a:/Game/Launcher.exe"
    Start(_make_config()).run(file=path, terminal=False)

    assert captured["args"][0] == f"/wait /unix {path}"
