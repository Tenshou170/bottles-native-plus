from types import SimpleNamespace

from bottles.backend.models.config import BottleConfig
from bottles.backend.wine.executor import WineExecutor
from bottles.frontend.utils import sandbox_guard


def test_launch_resolves_accessible_portal_path(monkeypatch):
    portal_path = "/run/user/1000/doc/document-id/Game.exe"
    host_path = "/home/user/Games/Game/Game.exe"
    launches = []
    config = SimpleNamespace(Parameters=SimpleNamespace(sandbox=False))
    monkeypatch.setattr(
        sandbox_guard.handoff,
        "resolve_portal_path",
        lambda path: host_path if path == portal_path else path,
    )

    sandbox_guard.guard_sandbox_launch(
        object(), config, portal_path, lambda *args: launches.append(args)
    )

    assert launches == [(None, host_path)]


def test_native_host_program_outside_bottle_needs_guard(tmp_path):
    bottle_path = tmp_path / "Bottle"
    bottle_path.mkdir()
    program = tmp_path / "Downloads" / "Game.exe"
    program.parent.mkdir()
    program.touch()
    inside = bottle_path / "drive_c" / "Game.exe"
    inside.parent.mkdir()
    inside.touch()
    config = BottleConfig(Name="Bottle", Path=str(bottle_path))
    config.Parameters.sandbox = True

    assert WineExecutor.is_unreachable_in_sandbox(str(program), config)
    assert not WineExecutor.is_unreachable_in_sandbox(str(inside), config)

    config.Sandbox.share_paths_ro.append(str(program.parent))
    assert not WineExecutor.is_unreachable_in_sandbox(str(program), config)


def test_native_sandbox_guard_honors_home_and_working_dir_shares(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    bottle_path = tmp_path / "Bottle"
    bottle_path.mkdir()
    program = tmp_path / "Downloads" / "Game.exe"
    program.parent.mkdir()
    program.touch()
    config = BottleConfig(Name="Bottle", Path=str(bottle_path))
    config.Parameters.sandbox = True

    config.WorkingDir = str(program.parent)
    assert not WineExecutor.is_unreachable_in_sandbox(str(program), config)

    config.WorkingDir = ""
    config.Sandbox.share_user = True
    assert not WineExecutor.is_unreachable_in_sandbox(str(program), config)
