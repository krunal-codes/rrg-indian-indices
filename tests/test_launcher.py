"""Launcher safety: process ownership and avoiding occupied local ports."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location('launch_app', Path(__file__).resolve().parents[1] / 'scripts/launch_app.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def test_missing_pid_is_not_reused():
    assert not launcher.owns_process(None)
    assert not launcher.owns_process(-1)


def test_other_checkout_process_is_not_reused(monkeypatch):
    monkeypatch.setattr(launcher.os, 'kill', lambda *_: None)
    monkeypatch.setattr(launcher.subprocess, 'run', lambda *_, **__: SimpleNamespace(stdout='p123\nfcwd\nn/another/checkout\n'))
    assert not launcher.owns_process(123)


def test_own_checkout_process_can_be_reused(monkeypatch):
    monkeypatch.setattr(launcher.os, 'kill', lambda *_: None)
    monkeypatch.setattr(launcher.subprocess, 'run', lambda *_, **__: SimpleNamespace(stdout=f'p123\nfcwd\nn{launcher.ROOT}\n'))
    assert launcher.owns_process(123)


def test_open_browser_url_prefers_chrome_when_installed(monkeypatch):
    calls = []
    monkeypatch.setattr(launcher.Path, 'exists', lambda self: str(self) == '/Applications/Google Chrome.app')
    monkeypatch.setattr(launcher.subprocess, 'run', lambda cmd, **_: calls.append(cmd))
    launcher.open_browser_url('http://127.0.0.1:5175/dashboard')
    assert calls == [['/usr/bin/open', '-a', 'Google Chrome', 'http://127.0.0.1:5175/dashboard']]
