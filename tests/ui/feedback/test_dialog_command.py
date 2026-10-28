"""Dialog / Modal 命令式 API 测试（Naive UI useDialog 风格，B2 方案 B）

覆盖：
- Dialog.info/success/warning/error/confirm/create 命令类方法统一返回 OverlayHandle
- show_modal 裸模态模块函数同样返回 OverlayHandle
- 组件通过 handle.component 获取
- 自动挂载（窗口树 + Overlay 层注册）
- 关闭回调与延迟自动销毁（含 handle.close() / component.hide() 两条路径）
"""
import pytest

from tiny_gui.ui import Dialog, Text
from tiny_gui.ui.enums import DialogType
from tiny_gui.ui.feedback import show_modal
from tiny_gui.ui.feedback._overlay_base import COMMAND_DESTROY_DELAY_MS, destroy_component_from_window
from tiny_gui.ui.feedback.modal import Modal
from tiny_gui.ui.overlay import OverlayHandle


@pytest.fixture
def win(headless_window):
    """便捷 fixture：只取窗口实例。"""
    w, _ = headless_window
    return w


@pytest.fixture
def capture_timer(win, monkeypatch):
    """拦截窗口 timer_manager.set_timer，捕获延迟回调以便测试中同步触发。"""
    captured = {}

    def fake_set_timer(callback, interval_ms, priority=None):
        captured["callback"] = callback
        captured["interval_ms"] = interval_ms
        return 1

    monkeypatch.setattr(win.timer_manager, "set_timer", fake_set_timer)
    return captured


# ==================== Dialog 命令类方法 ====================


class TestDialogCommands:
    def test_info_auto_mount_and_show(self, win):
        handle = Dialog.info("提示", "内容")
        assert isinstance(handle, OverlayHandle)
        d = handle.component
        assert isinstance(d, Dialog)
        # 单组件模型（O4.1）：Dialog 自身是 modal 层条目，不再挂内容区
        assert d.parent is not win.overlay_host.base_layer
        assert d not in win.overlay_host.base_layer.children
        assert d._is_mounted
        assert d.visible is True
        assert d in list(win.overlays)
        entry = win.overlay_host._get_entry(d)
        assert entry is not None
        assert entry.opaque is True
        assert entry.layer_name == "modal"

    @pytest.mark.parametrize(
        "cmd,expected",
        [
            ("info", DialogType.INFO),
            ("success", DialogType.SUCCESS),
            ("warning", DialogType.WARNING),
            ("error", DialogType.ERROR),
            ("confirm", DialogType.CONFIRM),
        ],
    )
    def test_command_types_return_handle(self, win, cmd, expected):
        handle = getattr(Dialog, cmd)("t", "c")
        assert isinstance(handle, OverlayHandle)
        assert handle.component.dialog_type is expected

    def test_create_returns_handle(self, win):
        text = Text(text="自定义内容")
        handle = Dialog.create(child=text, title="自定义")
        assert isinstance(handle, OverlayHandle)
        d = handle.component
        assert d._custom_child is text
        assert d.title == "自定义"
        assert d.visible is True

    def test_confirm_callbacks(self, win):
        result = []
        handle = Dialog.confirm(
            "确认",
            "确定吗？",
            on_confirm=lambda: result.append("ok"),
            on_cancel=lambda: result.append("cancel"),
        )
        d = handle.component
        d._handle_confirm()
        assert result == ["ok"]
        assert d._visible is False

    def test_on_close_fires_on_hide(self, win):
        closed = []
        d = Dialog.info("t", "c", on_close=lambda: closed.append(1)).component
        d.hide()
        assert closed == [1]
        assert d._visible is False

    def test_auto_destroy_scheduled_and_executes(self, win, capture_timer):
        d = Dialog.info("t", "c").component
        d.hide()
        assert capture_timer["interval_ms"] == COMMAND_DESTROY_DELAY_MS
        # 模拟延迟到期：销毁回调同步执行
        capture_timer["callback"]()
        assert d.parent is None
        assert d not in win.children
        assert d not in list(win.overlays)

    def test_handle_close_also_schedules_destroy(self, win, capture_timer):
        handle = Dialog.info("t", "c")
        d = handle.component
        handle.close()
        assert d._visible is False
        assert handle.is_adopted is False
        assert capture_timer["interval_ms"] == COMMAND_DESTROY_DELAY_MS
        capture_timer["callback"]()
        assert d.parent is None
        assert d not in list(win.overlays)

    def test_destroy_idempotent(self, win):
        d = Dialog.info("t", "c").component
        d.hide()
        destroy_component_from_window(d)
        destroy_component_from_window(d)  # 二次调用无效果
        assert d.parent is None

    def test_re_show_within_delay_prevents_destroy(self, win, capture_timer):
        d = Dialog.info("t", "c").component
        d.hide()
        d.show()  # 延迟期间重新打开
        capture_timer["callback"]()
        assert d.parent is not win.overlay_host.base_layer
        assert win.overlay_host.is_overlay_component(d) is True
        assert d._visible is True

    def test_explicit_window_accepted(self, win):
        handle = Dialog.info("t", "c", window=win)
        d = handle.component
        assert win.overlay_host.is_overlay_component(d) is True
        assert win.overlay_host.layer_for(d).name == "modal"

    def test_requires_window(self):
        # conftest autouse fixture 已清空全局当前窗口，且未传 window=
        with pytest.raises(RuntimeError, match="目标窗口"):
            Dialog.info("t", "c")

    def test_close_on_click_mask_via_command(self, win, capture_timer):
        d = Dialog.info("t", "c", close_on_click_mask=True).component
        assert d.close_on_click_mask is True
        d.hide()
        capture_timer["callback"]()
        assert d.parent is None


# ==================== show_modal 裸模态 ====================


class TestShowModal:
    def test_show_and_register(self, win):
        handle = show_modal(child=Text(text="面板"))
        assert isinstance(handle, OverlayHandle)
        m = handle.component
        assert isinstance(m, Modal)
        assert m.parent is win.overlay_host.layer_for(m)
        assert m._is_mounted
        assert m.visible is True
        assert m in list(win.overlays)
        entry = win.overlay_host._get_entry(m)
        assert entry is not None
        assert entry.opaque is True

    def test_close_fires_on_close_and_destroys(self, win, capture_timer):
        closed = []
        handle = show_modal(child=Text(text="面板"), on_close=lambda: closed.append(1))
        m = handle.component
        m.hide()
        assert closed == [1]
        capture_timer["callback"]()
        assert m.parent is None
        assert m not in list(win.overlays)

    def test_handle_close_path(self, win, capture_timer):
        handle = show_modal(child=Text(text="面板"))
        m = handle.component
        handle.close()
        assert m._visible is False
        assert handle.is_adopted is False
        capture_timer["callback"]()
        assert m.parent is None
        assert m not in list(win.overlays)

    def test_requires_window(self):
        with pytest.raises(RuntimeError, match="目标窗口"):
            show_modal(child=Text(text="面板"))

    def test_no_window_leak_after_destroy(self, win, capture_timer):
        """销毁后窗口浮层数量恢复（无泄漏）。"""
        before = len(win.overlays)
        handle = show_modal(child=Text(text="面板"))
        m = handle.component
        assert len(win.overlays) == before + 1
        m.hide()
        capture_timer["callback"]()
        assert len(win.overlays) == before
        assert m not in win.overlays
