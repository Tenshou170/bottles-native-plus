# ruff: noqa: E402
# Tests for g_show_uri_handler and the handoff portal helper.

import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from gi.repository import Gio

from bottles.backend.models.result import Result
from bottles.backend.utils import handoff

_resource_path = Path(
    os.environ.get("BOTTLES_TEST_RESOURCE", "build/bottles.gresource")
)
if _resource_path.is_file():
    Gio.resources_register(Gio.Resource.load(str(_resource_path)))


class PortalStub:
    directory_calls: list = []
    uri_calls: list = []

    def open_uri(self, *args):
        PortalStub.uri_calls.append(args)

    def open_directory(self, *args):
        PortalStub.directory_calls.append(args)


class XdpStub:
    OpenUriFlags = SimpleNamespace(NONE=0)


class XdpGtk4Stub:
    @staticmethod
    def parent_new_gtk(_window):
        return object()


def _handler(uri, portal_opener, gtk_show_uri_fn, monkeypatch):
    from bottles.frontend.windows import window as window_module

    monkeypatch.setattr(handoff, "open_uri_with_portal", portal_opener)
    monkeypatch.setattr(window_module.Gtk, "show_uri", gtk_show_uri_fn)
    from bottles.frontend.windows.window import BottlesWindow

    BottlesWindow.g_show_uri_handler.__wrapped__(SimpleNamespace(), Result(data=uri))


def test_portal_used_for_file_uri_when_xdp_available(monkeypatch):
    uri = "file:///home/user/bottles"
    gtk_calls = []
    PortalStub.directory_calls = []
    PortalStub.uri_calls = []

    _handler(uri, lambda *_args: True, lambda *a: gtk_calls.append(a), monkeypatch)

    assert not PortalStub.directory_calls
    assert not gtk_calls


def test_portal_used_for_web_uri_when_xdp_available(monkeypatch):
    uri = "https://usebottles.com"
    gtk_calls = []

    _handler(uri, lambda *_args: True, lambda *a: gtk_calls.append(a), monkeypatch)

    assert not gtk_calls


def test_gtk_show_uri_used_as_fallback_when_xdp_unavailable(monkeypatch):
    uri = "https://usebottles.com"
    gtk_calls = []

    _handler(uri, lambda *_args: False, lambda *a: gtk_calls.append(a), monkeypatch)

    assert len(gtk_calls) == 1
    assert gtk_calls[0][1] == uri


def test_open_uri_with_portal_uses_xdp_uri_method(monkeypatch):
    uri = "https://usebottles.com"
    PortalStub.directory_calls = []
    PortalStub.uri_calls = []
    monkeypatch.setattr(handoff, "portal", PortalStub())
    monkeypatch.setattr(handoff, "Xdp", XdpStub)
    monkeypatch.setattr(handoff, "_load_xdp_gtk4", lambda: XdpGtk4Stub)

    assert handoff.open_uri_with_portal(SimpleNamespace(), uri)

    assert len(PortalStub.uri_calls) == 1
    assert PortalStub.uri_calls[0][1] == uri
    assert not PortalStub.directory_calls


def test_open_uri_with_portal_falls_back_without_portal(monkeypatch):
    monkeypatch.setattr(handoff, "portal", None)

    assert not handoff.open_uri_with_portal(SimpleNamespace(), "https://usebottles.com")


@pytest.mark.parametrize("uri", [False, True])
@pytest.mark.parametrize("override,flags", [(None, []), ("off", ["--no-sandbox"])])
def test_bottle_picker_launches_through_the_sandbox_guard(
    monkeypatch, uri, override, flags
):
    from bottles.frontend.windows import bottlepicker

    portal_path = "/run/user/1000/doc/document-id/My Game.exe"
    launched_path = "/bottle/.bottles_staged/My Game.exe"
    config = SimpleNamespace(Name="Bottle")
    guarded = []
    commands = []

    def guard(_parent, bottle, path, on_launch):
        guarded.append((bottle, path))
        on_launch(override, launched_path)

    monkeypatch.setattr(bottlepicker, "guard_sandbox_launch", guard)
    monkeypatch.setattr(bottlepicker.subprocess, "Popen", commands.append)
    picker = SimpleNamespace(
        arg_exe="file://" + portal_path.replace(" ", "%20") if uri else portal_path,
        list_bottles=SimpleNamespace(
            get_selected_row=lambda: SimpleNamespace(config=config)
        ),
        destroy=lambda: None,
    )

    bottlepicker.BottlePickerDialog._BottlePickerDialog__select(picker)

    assert guarded == [(config, portal_path)]
    assert commands == [
        ["bottles-cli", "run", "-b", '"Bottle"', "-e", f'"{launched_path}"', *flags]
    ]


def test_bottle_picker_stays_open_when_the_launch_is_cancelled(monkeypatch):
    from bottles.frontend.windows import bottlepicker

    monkeypatch.setattr(bottlepicker, "guard_sandbox_launch", lambda *_args: None)
    destroyed = []
    picker = SimpleNamespace(
        arg_exe="/run/user/1000/doc/document-id/Game.exe",
        list_bottles=SimpleNamespace(
            get_selected_row=lambda: SimpleNamespace(
                config=SimpleNamespace(Name="Bottle")
            )
        ),
        destroy=lambda: destroyed.append(True),
    )

    bottlepicker.BottlePickerDialog._BottlePickerDialog__select(picker)

    assert destroyed == []
