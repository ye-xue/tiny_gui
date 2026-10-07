"""DirectComposition 分层渲染器测试（Windows 8.1+；不可用时跳过）

覆盖：
- ``is_dcomp_available`` 能力探测（不强制 True——老系统/无 dcomp.dll 时为 False）
- ``DCompRenderer`` 分层协议表面：supports_layers=True、无有效窗口句柄时安全降级、
  cleanup/shutdown 不抛异常
- 真实窗口 opt-in 冒烟（``TINY_GUI_REAL_WINDOW_TESTS=1``）：分层归因、层同步、
  脏层独立重绘、浮层移除与清理（CI/服务会话默认跳过）
"""

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="DirectComposition 后端仅在 win32")

_REAL_WINDOW_TESTS = os.environ.get("TINY_GUI_REAL_WINDOW_TESTS") == "1"


def _dcomp_available() -> bool:
    try:
        from tiny_gui.platform.windows.dcomp_renderer import is_dcomp_available

        return bool(is_dcomp_available())
    except Exception:
        return False


DCOMP_AVAILABLE = _dcomp_available()


@pytest.fixture
def dcomp_renderer():
    if not DCOMP_AVAILABLE:
        pytest.skip("DirectComposition 不可用（需要 Windows 8.1+ 与 dcomp.dll）")
    from tiny_gui.platform.windows.dcomp_renderer import DCompRenderer

    try:
        renderer = DCompRenderer()
    except Exception as e:  # 设备探测失败（无 D3D11 等）
        pytest.skip(f"DComp 设备创建失败: {e}")
    yield renderer
    renderer.shutdown()


class TestDCompAvailability:
    def test_is_dcomp_available_returns_bool(self):
        from tiny_gui.platform.windows.dcomp_renderer import is_dcomp_available

        assert isinstance(is_dcomp_available(), bool)

    def test_win81_requirement_flag(self):
        # _WIN81_PLUS 为版本判定基准；可用性判定必须包含该条件
        from tiny_gui.platform.windows.dcomp_renderer import is_dcomp_available

        if sys.getwindowsversion()[:2] < (6, 3):
            assert is_dcomp_available() is False


class TestDCompRendererProtocol:
    def test_supports_layers_and_interface(self, dcomp_renderer):
        from tiny_gui.platform.rendering import IRenderer

        assert dcomp_renderer.supports_layers is True
        assert isinstance(dcomp_renderer, IRenderer)
        assert not type(dcomp_renderer).__abstractmethods__

    def test_invalid_hwnd_operations_are_safe(self, dcomp_renderer):
        """无有效窗口句柄时全部操作安全降级（不抛异常、返回空操作上下文）"""
        from tiny_gui.core import Rect
        from tiny_gui.platform.rendering import BASE_LAYER

        dcomp_renderer.mark_layer_dirty(0, BASE_LAYER)
        dcomp_renderer.mark_layer_dirty(0, BASE_LAYER, Rect(0, 0, 10, 10))
        dcomp_renderer.mark_all_layers_dirty(0)
        dcomp_renderer.begin_layered_frame(0, [BASE_LAYER])
        assert dcomp_renderer.should_paint_layer(0, BASE_LAYER) is False
        context = dcomp_renderer.begin_paint_layer(0, BASE_LAYER)
        assert context is not None
        dcomp_renderer.end_paint_layer(0, BASE_LAYER, context)
        dcomp_renderer.end_layered_frame(0)
        dcomp_renderer.cleanup(0)

    def test_damage_rect_conversion(self, dcomp_renderer):
        """逻辑脏区 → 表面 updateRect：保守外扩、钳制、整组退化"""
        from tiny_gui.core import Rect

        update = dcomp_renderer._to_surface_update_rect(Rect(10, 10, 50, 40), 2.0, 934, 569)
        assert update is not None
        # floor(10*2)-3=17；ceil(60*2)+3=123；floor(10*2)-3=17；ceil(50*2)+3=103
        assert (update.left, update.top, update.right, update.bottom) == (17, 17, 123, 103)

        # 近似整表面 → 退化为整表面（None）
        assert dcomp_renderer._to_surface_update_rect(Rect(0, 0, 500, 300), 2.0, 934, 569) is None
        # 完全越界 → None
        assert dcomp_renderer._to_surface_update_rect(Rect(1000, 1000, 10, 10), 2.0, 934, 569) is None
        # 零尺寸表面 → None
        assert dcomp_renderer._to_surface_update_rect(Rect(0, 0, 10, 10), 2.0, 0, 0) is None

    def test_cleanup_and_shutdown_idempotent(self, dcomp_renderer):
        dcomp_renderer.cleanup(12345)
        dcomp_renderer.cleanup(12345)
        # 由 fixture teardown 再做一次 shutdown：此处仅验证不抛异常
        dcomp_renderer.shutdown()
        dcomp_renderer.shutdown()


@pytest.mark.skipif(
    not _REAL_WINDOW_TESTS,
    reason="真实窗口测试需交互式桌面：设置 TINY_GUI_REAL_WINDOW_TESTS=1 启用",
)
class TestDCompRealWindow:
    """opt-in 冒烟：真实（隐藏）窗口驱动完整分层绘制链路"""

    def _build(self, dcomp_renderer):
        from tiny_gui.core import Color
        from tiny_gui.platform.windows import WindowsWindow
        from tiny_gui.ui import Container, Text, Window

        base = Container(width=320, height=240, color=Color(0, 128, 255), child=Text("BASE"))
        win = Window(title="dcomp-test", width=320, height=240, child=base, renderer=dcomp_renderer)
        pw = WindowsWindow("dcomp-test", 320, 240)
        win.attach_platform(pw)
        return win, pw

    def test_layered_frames_attribution_and_cleanup(self, dcomp_renderer):
        from tiny_gui.core import Color
        from tiny_gui.platform.rendering import BASE_LAYER
        from tiny_gui.ui import Container

        win, _pw = self._build(dcomp_renderer)
        try:
            # 首帧：仅 base 视觉组
            win.on_paint_requested(win.hwnd)
            comp = dcomp_renderer._compositions[win.hwnd]
            assert comp.layer_order == [BASE_LAYER]

            # 新增浮层：声明新组，由渲染器建组并首绘
            overlay = Container(width=100, height=60, color=Color(255, 0, 0))
            win.add_child(overlay)
            win.overlay_stack.push(overlay, layer_name="modal")
            win._needs_layout = True
            win.on_paint_requested(win.hwnd)
            comp = dcomp_renderer._compositions[win.hwnd]
            assert comp.layer_order == [BASE_LAYER, overlay]

            # 浮层内组件请求重绘 → 渲染器只把浮层组标脏（附脏区提示）；base 组保持干净
            overlay.request_repaint()
            overlay_layer = comp.layers[overlay]
            base_layer = comp.layers[BASE_LAYER]
            assert overlay_layer.dirty is True
            assert overlay_layer.dirty_full is False
            assert overlay_layer.dirty_rect is not None
            assert base_layer.pending is False

            # 监听表面更新调用：仅浮层组被绘制，且走局部更新（updateRect 非空）
            begin_calls = []
            original_begin = dcomp_renderer._begin_surface_draw

            def _spy(surface, update_rect, rt, offset):
                begin_calls.append(update_rect)
                return original_begin(surface, update_rect, rt, offset)

            dcomp_renderer._begin_surface_draw = _spy
            try:
                win.on_paint_requested(win.hwnd)
            finally:
                dcomp_renderer._begin_surface_draw = original_begin

            assert len(begin_calls) == 1 and begin_calls[0] is not None  # 脏区局部更新
            assert overlay_layer.pending is False and overlay_layer.dirty is False
            assert overlay_layer.pending_rect is None

            # 浮层移除：声明列表收敛，渲染器销毁对应组
            win.overlay_stack.pop(overlay)
            win.on_paint_requested(win.hwnd)
            assert dcomp_renderer._compositions[win.hwnd].layer_order == [BASE_LAYER]
        finally:
            if not win._closed:
                win.close()
