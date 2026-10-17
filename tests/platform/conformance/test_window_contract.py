"""IWindow 接口契约（类级双后端 + headless 行为 + Windows 真窗口 opt-in）

默认**不创建真实 Windows 窗口**（CI/服务会话可能无交互式桌面）：
- 类级契约：两后端均验证 ``issubclass`` 与 ``__abstractmethods__`` 为空；
- headless 行为：直接驱动纯 Python 桩断言状态语义；
- 真实 WindowsWindow 行为：仅在 ``TINY_GUI_REAL_WINDOW_TESTS=1`` 时运行。
"""

import os
import sys

import pytest

from tiny_gui.platform.window import IWindow

_REAL_WINDOW_TESTS = os.environ.get("TINY_GUI_REAL_WINDOW_TESTS") == "1"


class TestWindowClassContract:
    def test_headless_window_class(self):
        from tiny_gui.platform.headless import HeadlessWindow

        assert issubclass(HeadlessWindow, IWindow)
        assert not HeadlessWindow.__abstractmethods__

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows 后端仅在 win32 参与")
    def test_windows_window_class(self):
        from tiny_gui.platform.windows import WindowsWindow

        assert issubclass(WindowsWindow, IWindow)
        assert not WindowsWindow.__abstractmethods__


class TestHeadlessWindowBehavior:
    def _window(self):
        from tiny_gui.platform.headless import HeadlessWindow

        return HeadlessWindow("T", 120, 80)

    def test_title_round_trip(self):
        window = self._window()
        assert window.get_title() == "T"
        window.set_title("X")
        assert window.get_title() == "X"

    def test_visibility_lifecycle(self):
        window = self._window()
        assert window.is_visible() is False
        window.show()
        assert window.is_visible() is True
        window.hide()
        assert window.is_visible() is False

    def test_bounds_and_client_rect(self):
        from tiny_gui.core import Rect

        window = self._window()
        window.set_bounds(10, 20, 300, 200)
        assert window.get_position() == (10, 20)
        assert window.get_size() == (300, 200)
        assert window.get_client_rect() == Rect(0, 0, 300, 200)

    def test_opacity_round_trip(self):
        window = self._window()
        assert window.set_opacity(0.5) is True
        assert window.get_opacity() == 0.5

    def test_state_save_restore(self):
        from tiny_gui.platform.window import WindowState

        window = self._window()
        window.set_bounds(5, 6, 111, 99)
        state = window.save_state()
        assert isinstance(state, WindowState)
        window.set_bounds(0, 0, 10, 10)
        assert window.restore_state(state) is True
        assert window.get_position() == (5, 6)

    def test_message_pump_triplet(self):
        window = self._window()
        message_pump, wake_func, drain_func = window.create_message_pump()
        assert message_pump() is True
        assert drain_func() is False
        wake_func()  # no-op 不应抛异常
        window.post_quit_message(0)
        assert message_pump() is False

    def test_handle_is_unique_int(self):
        assert isinstance(self._window().handle, int)
        assert self._window().handle != self._window().handle


@pytest.mark.skipif(sys.platform != "win32", reason="需要 Windows 后端")
@pytest.mark.skipif(
    not _REAL_WINDOW_TESTS,
    reason="真实窗口测试需交互式桌面：设置 TINY_GUI_REAL_WINDOW_TESTS=1 启用",
)
class TestWindowsWindowRealWindow:
    """opt-in 冒烟：创建真实 HWND 验证核心 IWindow 行为。"""

    def _window(self):
        from tiny_gui.platform.windows import WindowsWindow

        return WindowsWindow(title="conformance", width=160, height=120)

    def test_title_and_visibility(self):
        window = self._window()
        try:
            window.set_title("conformance-2")
            assert window.get_title() == "conformance-2"
            assert window.is_visible() is False
            window.show()
            assert window.is_visible() is True
        finally:
            window.destroy()

    def test_bounds_and_state(self):
        window = self._window()
        try:
            window.set_bounds(120, 140, 320, 240)
            position = window.get_position()
            size = window.get_size()
            assert position[0] > 0 and position[1] > 0
            assert size[0] > 0 and size[1] > 0
            window.minimize()
            assert window.is_minimized() is True
            window.restore()
            assert window.is_minimized() is False
        finally:
            window.destroy()

    def test_capabilities_match_window(self):
        """声明 ``taskbar_progress`` / ``taskbar_flash`` 与真实窗口查询一致。"""
        from tiny_gui.platform.windows import get_backend_capabilities

        capabilities = get_backend_capabilities()
        window = self._window()
        try:
            assert capabilities.taskbar_progress is window.supports_taskbar_progress()
            assert capabilities.taskbar_flash is window.supports_taskbar_flash()
        finally:
            window.destroy()
