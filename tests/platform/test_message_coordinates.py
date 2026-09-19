"""P0-3: Windows 消息坐标解码测试

覆盖：
- 0xFFFF / 负 lparam 的有符号扩展（GET_X/Y_LPARAM 语义）
- 拖拽出窗口的负客户区坐标
- 多屏负屏幕坐标（左侧/上方监视器）
- WM_CONTEXTMENU 键盘唤出的 (-1, -1) 判定
- 物理像素 → 逻辑像素换算（负值不 wrap 成 6 万+）
"""

import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32",
    reason="Windows-specific platform tests",
)


class TestSignedWordDecoding:
    def test_low_word_negative_one(self):
        from tiny_gui.platform.windows.coordinates import signed_low_word

        assert signed_low_word(0xFFFF) == -1
        assert signed_low_word(0xFFFFFFFF) == -1

    def test_high_word_negative_one(self):
        from tiny_gui.platform.windows.coordinates import signed_high_word

        assert signed_high_word(0xFFFF0000) == -1
        assert signed_high_word(0xFFFFFFFF) == -1

    def test_positive_values_unchanged(self):
        from tiny_gui.platform.windows.coordinates import signed_high_word, signed_low_word

        assert signed_low_word(300) == 300
        assert signed_high_word(300 << 16) == 300

    def test_sign_boundary(self):
        from tiny_gui.platform.windows.coordinates import signed_low_word

        assert signed_low_word(32767) == 32767
        assert signed_low_word(0x8000) == -32768

    def test_unsigned_helpers(self):
        from tiny_gui.platform.windows.coordinates import unsigned_high_word, unsigned_low_word

        assert unsigned_low_word(0xFFFFFFFF) == 0xFFFF
        assert unsigned_high_word(0xFFFFFFFF) == 0xFFFF


class TestDecodePoint:
    def test_context_menu_keyboard_sentinel(self):
        from tiny_gui.platform.windows.coordinates import decode_point, is_negative_one_point

        point = decode_point(0xFFFFFFFF)
        assert point == (-1, -1)
        assert is_negative_one_point(point) is True
        assert is_negative_one_point((0xFFFF, 0xFFFF)) is False

    def test_drag_outside_window_negative_client_coords(self):
        """拖拽出窗口左上角：客户区坐标 (-5, -12) 不能变成 65531"""
        from tiny_gui.platform.windows.coordinates import decode_point

        lparam = ((-12 & 0xFFFF) << 16) | (-5 & 0xFFFF)
        assert decode_point(lparam) == (-5, -12)

    def test_multimonitor_negative_screen_coords(self):
        """多屏左侧显示器：屏幕坐标可为负（如 x=-1920）"""
        from tiny_gui.platform.windows.coordinates import decode_point

        lparam = ((-1920 & 0xFFFF) << 16) | 300
        assert decode_point(lparam) == (300, -1920)

    def test_negative_lparam_as_python_int(self):
        """ctypes 以有符号 int 传入 lparam 时行为一致"""
        from tiny_gui.platform.windows.coordinates import decode_point

        assert decode_point(-1) == (-1, -1)


class TestDecodeSize:
    def test_decode_size(self):
        from tiny_gui.platform.windows.coordinates import decode_size

        assert decode_size((400 << 16) | 800) == (800, 400)

    def test_large_size_unsigned(self):
        from tiny_gui.platform.windows.coordinates import decode_size

        assert decode_size((60000 << 16) | 50000) == (50000, 60000)


class TestWheelDelta:
    def test_positive_delta(self):
        from tiny_gui.platform.windows.coordinates import wheel_delta

        assert wheel_delta(120 << 16) == 120

    def test_negative_delta(self):
        from tiny_gui.platform.windows.coordinates import wheel_delta

        assert wheel_delta((-120 & 0xFFFF) << 16) == -120

    def test_negative_wparam_python_int(self):
        from tiny_gui.platform.windows.coordinates import wheel_delta

        assert wheel_delta(-120 << 16) == -120


class TestPhysicalToLogical:
    def test_negative_physical_not_wrapped(self):
        from tiny_gui.platform.windows.coordinates import physical_to_logical

        assert physical_to_logical(-5, -12, 1.0) == (-5, -12)

    def test_scale_conversion(self):
        from tiny_gui.platform.windows.coordinates import physical_to_logical

        assert physical_to_logical(300, 150, 1.5) == (200, 100)

    def test_zero_scale_falls_back_to_identity(self):
        from tiny_gui.platform.windows.coordinates import physical_to_logical

        assert physical_to_logical(10, 20, 0) == (10, 20)


class TestWindowCoordinateHelpers:
    """WindowsWindow 实例级坐标换算（不创建真实窗口）"""

    def _make_window(self, monkeypatch, dpi_scale=1.0, scale_factor=1.0):
        from tiny_gui.platform.windows import window as win_mod

        win = object.__new__(win_mod.WindowsWindow)
        win._hwnd = 123
        win._scale_factor = scale_factor
        monkeypatch.setattr(win, "get_dpi_scale", lambda: dpi_scale)
        return win, win_mod

    def test_client_point_negative_and_scaled(self, monkeypatch):
        win, _ = self._make_window(monkeypatch, dpi_scale=1.0, scale_factor=2.0)
        lparam = ((-12 & 0xFFFF) << 16) | (-5 & 0xFFFF)
        assert win._client_point_from_lparam(lparam) == (-2, -6)  # round(-5/2), round(-12/2)

    def test_screen_point_sign_extended_before_conversion(self, monkeypatch):
        win, win_mod = self._make_window(monkeypatch, dpi_scale=1.0, scale_factor=1.5)
        captured = {}

        def fake_screen_to_client(hwnd, pt_ref):
            pt = pt_ref._obj
            captured["input"] = (pt.x, pt.y)
            pt.x = pt.x + 300
            pt.y = pt.y + 600
            return 1

        monkeypatch.setattr(win_mod.user32, "ScreenToClient", fake_screen_to_client)

        # 多屏负坐标：屏幕 (-300, -1920)
        lparam = ((-1920 & 0xFFFF) << 16) | (-300 & 0xFFFF)
        x, y = win._screen_point_from_lparam(lparam)

        assert captured["input"] == (-300, -1920)
        assert x == round(0 / 1.5)  # -300 + 300
        assert y == round(-1320 / 1.5)  # -1920 + 600

    def test_context_menu_sentinel_detected_via_decode(self):
        from tiny_gui.platform.windows.coordinates import decode_point, is_negative_one_point

        assert is_negative_one_point(decode_point(0xFFFFFFFF)) is True
