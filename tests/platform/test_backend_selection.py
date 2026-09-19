"""平台后端选择测试（TINY_GUI_BACKEND）

后端别名在 ``tiny_gui.platform`` 导入时确定，因此用子进程隔离验证：
- 默认：win32 → 'windows'
- TINY_GUI_BACKEND=headless → 三个别名指向 Headless 实现，Window 可用
- TINY_GUI_BACKEND=windows → 显式选择 Windows 后端
- 非法值 → 导入报 ValueError
"""

import os
import subprocess
import sys

import pytest

_PROBE = """
from tiny_gui.platform import (
    PlatformRenderer, PlatformWindow, PlatformSystem, get_platform_backend,
)
from tiny_gui.ui import Window

backend = get_platform_backend()
print("backend=" + backend)

if backend == "headless":
    from tiny_gui.platform.headless import HeadlessRenderer, HeadlessSystem, HeadlessWindow
    assert PlatformRenderer is HeadlessRenderer
    assert PlatformWindow is HeadlessWindow
    assert PlatformSystem is HeadlessSystem

win = Window(title="t", width=120, height=80)
print("renderer=" + type(win.renderer).__name__)
print("ok")
"""


def _run_probe(backend):
    env = dict(os.environ)
    if backend is None:
        env.pop("TINY_GUI_BACKEND", None)
    else:
        env["TINY_GUI_BACKEND"] = backend
    return subprocess.run(
        [sys.executable, "-c", _PROBE],
        capture_output=True,
        text=True,
        env=env,
        cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    )


class TestBackendSelection:
    def test_default_backend(self):
        result = _run_probe(None)
        assert result.returncode == 0, result.stderr
        expected = "windows" if sys.platform == "win32" else "headless"
        assert f"backend={expected}" in result.stdout

    @pytest.mark.skipif(sys.platform != "win32", reason="仅 Windows 有 windows 后端")
    def test_explicit_windows_backend(self):
        result = _run_probe("windows")
        assert result.returncode == 0, result.stderr
        assert "backend=windows" in result.stdout
        assert "renderer=D2DRenderer" in result.stdout

    def test_headless_backend_selectable(self):
        result = _run_probe("headless")
        assert result.returncode == 0, result.stderr
        assert "backend=headless" in result.stdout
        assert "renderer=HeadlessRenderer" in result.stdout
        assert "ok" in result.stdout

    def test_invalid_backend_raises(self):
        result = _run_probe("bogus")
        assert result.returncode != 0
        assert "Unknown TINY_GUI_BACKEND" in result.stderr
