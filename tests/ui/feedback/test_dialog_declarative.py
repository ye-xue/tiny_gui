"""Dialog 单组件模型（O4.1）

- ``Dialog(layer="modal", open=signal)`` 可声明在页面里，signal 驱动显隐；
- ``layer=None`` 内联渲染（无遮罩/无浮层栈），面板参与正常布局；
- 自定义 child / 按钮 / ESC / 遮罩点击 / close 回调行为不回退；
- 无需 ``add_child(dialog)`` 即可 show。
"""

from tiny_gui.core import create_signal
from tiny_gui.core.events import EventType
from tiny_gui.ui import Column, Container, Dialog, Text, Window


def _make_window(headless_runner, content=None):
    win = Window(title="dialog-declarative", width=400, height=300, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestDeclarativeOpen:
    def test_open_signal_drives_adoption_and_hide(self, headless_runner):
        open_sig, set_open = create_signal(False)
        dialog = Dialog(layer="modal", open=open_sig, title="提示", content="内容")
        page = Column(children=[Text("page"), dialog])
        win, runner = _make_window(headless_runner, page)
        runner.pump_frame()

        assert win.overlay_host.layer_for(dialog) is None
        assert dialog.visible is False

        set_open(True)
        runner.pump_frame()
        assert dialog.visible is True
        assert win.overlay_host.layer_for(dialog) is not None
        assert win.overlay_host.layer_for(dialog).name == "modal"

        set_open(False)
        runner.pump_frame()
        assert dialog.visible is False

    def test_show_without_add_child(self, headless_runner):
        win, runner = _make_window(headless_runner)
        dialog = Dialog(title="提示", content="内容")
        assert dialog.parent is None

        dialog.show()
        runner.pump_frame()

        assert dialog._is_mounted is True
        assert win.overlay_host.layer_for(dialog).name == "modal"
        assert dialog in win.overlays


class TestInlineMode:
    def test_layer_none_renders_inline_without_mask(self, headless_runner):
        dialog = Dialog(layer=None, title="内联", content="内联内容")
        page = Column(children=[Text("page"), dialog])
        win, runner = _make_window(headless_runner, page)

        dialog.show()
        runner.pump_frame()

        assert dialog.effective_layer is None
        assert win.overlay_host.layer_for(dialog) is None
        assert dialog.visible is True
        assert dialog.width > 0 and dialog.height > 0
        container = dialog._dialog_container
        assert container is not None and container.parent is dialog
        assert win.find_component_at(
            int(container.offset_x + container.width / 2),
            int(container.offset_y + container.height / 2),
        ) is not None

    def test_inline_dialog_does_not_block_lower_content(self, headless_runner):
        content = Container(width=400, height=300)
        dialog = Dialog(layer=None, title="内联", content="内容")
        page = Column(children=[content, dialog])
        win, runner = _make_window(headless_runner, page)
        dialog.show()
        runner.pump_frame()

        # 内联 Dialog 不进层；被点击区域外仍命中内容区
        assert win.find_component_at(380, 280) is content


class TestInteractions:
    def test_escape_closes(self, headless_runner):
        dialog = Dialog(title="ESC", content="内容")
        win, runner = _make_window(headless_runner)
        dialog.show()
        runner.pump_frame()
        assert dialog.visible is True

        runner.dispatch_key(EventType.KEY_DOWN, key_code=27)
        runner.pump_frame()

        assert dialog.visible is False

    def test_close_on_escape_disabled(self, headless_runner):
        dialog = Dialog(title="ESC", content="内容", close_on_esc=False)
        win, runner = _make_window(headless_runner)
        dialog.show()
        runner.pump_frame()

        runner.dispatch_key(EventType.KEY_DOWN, key_code=27)
        runner.pump_frame()

        assert dialog.visible is True

    def test_mask_click_closes_only_when_configured(self, headless_runner):
        win, runner = _make_window(headless_runner)
        dialog = Dialog(title="遮罩", content="内容")
        dialog.show()
        runner.pump_frame()

        # close_on_click_mask=False：遮罩点击不关闭，但事件被消费
        runner.dispatch_mouse(EventType.MOUSE_DOWN, 5, 5)
        runner.pump_frame()
        assert dialog.visible is True

        win.overlay_host.dispose(dialog)
        dialog2 = Dialog(title="遮罩", content="内容", close_on_click_mask=True)
        dialog2.show()
        runner.pump_frame()
        runner.dispatch_mouse(EventType.MOUSE_DOWN, 5, 5)
        runner.pump_frame()
        assert dialog2.visible is False

    def test_panel_click_does_not_close_and_bubbles_to_page(self, headless_runner):
        page = Column(children=[Text("page")])
        win, runner = _make_window(headless_runner, page)
        calls = []
        page.on(EventType.MOUSE_DOWN, lambda event: calls.append("page"))

        dialog = Dialog(title="面板", content="内容")
        page.add_child(dialog)
        dialog.show()
        runner.pump_frame()

        container = dialog._dialog_container
        x = int(container.offset_x + container.width / 2)
        y = int(container.offset_y + container.height / 2)
        runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)

        assert dialog.visible is True
        assert calls == ["page"]

    def test_close_callback_fires_once(self, headless_runner):
        closed = []
        dialog = Dialog(title="回调", content="内容", on_close=lambda: closed.append("closed"))
        win, runner = _make_window(headless_runner)
        dialog.show()
        runner.pump_frame()

        dialog._handle_close()  # 关闭按钮
        runner.pump_frame()

        assert closed == ["closed"]
        assert dialog.visible is False

    def test_custom_child_and_buttons(self, headless_runner):
        result = []
        dialog = Dialog(
            title="自定义",
            child=Text("自定义内容"),
            on_confirm=lambda: result.append("ok"),
            on_cancel=lambda: result.append("cancel"),
        )
        win, runner = _make_window(headless_runner)
        dialog.show()
        runner.pump_frame()

        dialog._handle_confirm()
        runner.pump_frame()
        assert result == ["ok"]
        assert dialog.visible is False

        dialog.show()
        runner.pump_frame()
        dialog._handle_cancel()
        assert result == ["ok", "cancel"]
