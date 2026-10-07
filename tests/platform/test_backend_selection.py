"""平台后端选择测试（TINY_GUI_BACKEND）与渲染器选择测试（TINY_GUI_RENDERER）

后端别名在 ``tiny_gui.platform`` 导入时确定，因此用子进程隔离验证：
- 默认：win32 → 'windows'
- TINY_GUI_BACKEND=headless → 三个别名指向 Headless 实现，Window 可用
- TINY_GUI_BACKEND=windows → 显式选择 Windows 后端
- 非法值 → 导入报 ValueError

渲染器选择（仅 Windows 后端）：
- 默认 auto：Win8.1+ 且 DComp 可用 → DCompRenderer，否则 D2DRenderer
- TINY_GUI_RENDERER=d2d → 强制 D2DRenderer
- TINY_GUI_RENDERER=dcomp → 强制 DCompRenderer（不可用时显式报错）
- 非法值 → 创建渲染器时报 ValueError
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


def _run_probe(backend, renderer=None):
    env = dict(os.environ)
    if backend is None:
        env.pop("TINY_GUI_BACKEND", None)
    else:
        env["TINY_GUI_BACKEND"] = backend
    if renderer is None:
        env.pop("TINY_GUI_RENDERER", None)
    else:
        env["TINY_GUI_RENDERER"] = renderer
    return subprocess.run(
        [sys.executable, "-c", _PROBE],
        capture_output=True,
        text=True,
        env=env,
        cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    )


def _renderer_line(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("renderer="):
            return line[len("renderer=") :].strip()
    return ""


def _d2d_available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        from tiny_gui.platform.windows.d2d_renderer import DIRECT2D_AVAILABLE

        return bool(DIRECT2D_AVAILABLE)
    except Exception:
        return False


def _dcomp_available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        from tiny_gui.platform.windows.dcomp_renderer import is_dcomp_available

        return bool(is_dcomp_available())
    except Exception:
        return False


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
        # 渲染器由 TINY_GUI_RENDERER/自动探测决定（DComp 或 DC 渲染器）
        assert _renderer_line(result.stdout) in ("DCompRenderer", "D2DRenderer")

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


class TestRendererSelection:
    @pytest.mark.skipif(sys.platform != "win32", reason="渲染器选择仅在 Windows 后端")
    def test_default_auto_selection(self):
        """默认 auto：DComp 可用 → DCompRenderer，否则 D2DRenderer"""
        if not _d2d_available():
            pytest.skip("Direct2D 不可用")
        result = _run_probe(None)
        assert result.returncode == 0, result.stderr
        expected = "DCompRenderer" if _dcomp_available() else "D2DRenderer"
        assert _renderer_line(result.stdout) == expected

    @pytest.mark.skipif(sys.platform != "win32", reason="渲染器选择仅在 Windows 后端")
    def test_forced_d2d_renderer(self):
        if not _d2d_available():
            pytest.skip("Direct2D 不可用")
        result = _run_probe(None, renderer="d2d")
        assert result.returncode == 0, result.stderr
        assert _renderer_line(result.stdout) == "D2DRenderer"

    @pytest.mark.skipif(sys.platform != "win32", reason="渲染器选择仅在 Windows 后端")
    def test_forced_dcomp_renderer_or_explicit_error(self):
        if not _d2d_available():
            pytest.skip("Direct2D 不可用")
        result = _run_probe(None, renderer="dcomp")
        if _dcomp_available():
            assert result.returncode == 0, result.stderr
            assert _renderer_line(result.stdout) == "DCompRenderer"
        else:
            assert result.returncode != 0
            assert "DirectComposition is not available" in result.stderr

    @pytest.mark.skipif(sys.platform != "win32", reason="渲染器选择仅在 Windows 后端")
    def test_invalid_renderer_env_raises(self):
        if not _d2d_available():
            pytest.skip("Direct2D 不可用")
        result = _run_probe(None, renderer="bogus")
        assert result.returncode != 0
        assert "Unknown TINY_GUI_RENDERER" in result.stderr
