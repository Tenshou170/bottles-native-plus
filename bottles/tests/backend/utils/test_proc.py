from bottles.backend.utils.proc import ProcUtils


def test_get_by_env_matches_complete_environment_entry(monkeypatch):
    class Process:
        def __init__(self, environment):
            self.environment = environment

        def get_env(self):
            return self.environment

    bottle = Process("WINEPREFIX=/bottles/Games/pfx\0PATH=/usr/bin\0")
    nested_bottle = Process("WINEPREFIX=/bottles/Games/pfx2\0PATH=/usr/bin\0")
    monkeypatch.setattr(
        ProcUtils,
        "get_procs",
        lambda: [bottle, nested_bottle],
    )

    assert ProcUtils.get_by_env("WINEPREFIX=/bottles/Games/pfx") == [bottle]
