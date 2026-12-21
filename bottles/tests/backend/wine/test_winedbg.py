from bottles.backend.models.config import BottleConfig
from bottles.backend.models.result import Result
from bottles.backend.wine.winedbg import WineDbg


def test_kill_fallback_is_scoped_to_the_bottle_and_executable(monkeypatch, tmp_path):
    prefix = tmp_path / "Games" / "pfx"
    bottle_processes = []

    class Process:
        def __init__(self, name, environment):
            self.name = name
            self.environment = environment
            self.killed = False

        def get_env(self):
            return self.environment

        def get_name(self):
            return self.name

        def kill(self):
            self.killed = True

    target = Process(
        "komoeumamusume.",
        f"WINEPREFIX={prefix}\0PATH=/usr/bin\0",
    )
    other_bottle = Process(
        "komoeumamusume.",
        f"WINEPREFIX={prefix}2\0PATH=/usr/bin\0",
    )
    other_program = Process(
        "other.exe",
        f"WINEPREFIX={prefix}\0PATH=/usr/bin\0",
    )
    bottle_processes.extend([target, other_bottle, other_program])

    config = BottleConfig(Name="Games", Runner="proton-test")
    monkeypatch.setattr(
        "bottles.backend.wine.winedbg.ManagerUtils.get_wine_prefix_path",
        lambda _config: prefix,
    )
    monkeypatch.setattr(
        WineDbg,
        "_WineDbg__wineserver_status",
        lambda _self: True,
    )
    monkeypatch.setattr(
        WineDbg,
        "launch",
        lambda *_args, **_kwargs: Result(True, data="attach failed: error 5"),
    )
    monkeypatch.setattr(
        "bottles.backend.utils.proc.ProcUtils.get_procs",
        lambda: bottle_processes,
    )

    WineDbg(config).kill_process(
        pid="1234",
        name=r"D:\KOMOE Game\komoeumamusume.exe",
    )

    assert target.killed
    assert not other_bottle.killed
    assert not other_program.killed
