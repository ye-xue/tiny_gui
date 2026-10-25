from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Dialog, Window
from tiny_gui.ui.enums import DialogType


class TestDialog:
    def test_default(self):
        d = Dialog()
        assert d.title == ""
        assert d.visible is False

    def test_with_title(self):
        d = Dialog(title="确认操作")
        assert d.title == "确认操作"

    def test_with_content(self):
        d = Dialog(title="提示", content="确认继续吗？")
        assert d.content == "确认继续吗？"

    def test_dialog_type(self):
        d = Dialog(title="提示", dialog_type="confirm")
        assert d.dialog_type == DialogType.CONFIRM

    def test_show(self):
        d = Dialog(title="测试")
        d.show()
        assert d.visible is True

    def test_close(self):
        d = Dialog(title="测试")
        d.show()
        d.close()
        assert d.visible is False

    def test_layout(self):
        d = Dialog(title="测试", content="内容")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_modal_painted_once_when_registered_in_overlay(self, headless_runner):
        """回归（O4.1 单组件）：Dialog 自身是 modal 层条目，内容只绘制一次。"""
        win = Window(title="t", width=400, height=300)
        dialog = Dialog(title="提示", content="内容")
        win.add_child(dialog)

        runner = headless_runner(win)
        runner.pump_frame()
        dialog.show()
        runner.pump_frame()

        # 固定动画为完成态，消除帧间进度抖动对绘制断言的影响
        dialog._anim_ctrl.stop()
        dialog._anim_ctrl._elapsed = dialog._anim_ctrl._duration
        dialog.request_repaint()

        ctx = runner.pump_frame()
        assert dialog in list(win.overlays)
        assert ctx.texts().count("提示") == 1

    def test_mask_is_translucent_not_opaque_black(self, headless_runner):
        """回归：mask.a 已是 0-255，不能再乘 255（否则遮罩变不透明黑）。"""
        from types import SimpleNamespace

        win = Window(title="mask", width=400, height=300)
        dialog = Dialog(title="提示", content="内容")
        dialog.show()

        runner = headless_runner(win)
        runner.pump_frame()
        # 固定动画进度为完成态（1.0），只验证遮罩 alpha 公式
        dialog._anim_tween = SimpleNamespace(value=1.0)
        dialog.request_repaint()

        ctx = runner.pump_frame()
        mask_rects = [
            call
            for call in ctx.calls
            if call["method"] == "draw_rectangle"
            and call.get("fill") is not None
            and call["fill"].a > 0
            and call["rect"].width >= win.width
            and call["rect"].height >= win.height
        ]
        assert mask_rects, "Dialog 应绘制全窗遮罩"
        expected_alpha = theme_manager.current_theme.bg_mask.a
        assert mask_rects[0]["fill"].a == expected_alpha
        assert mask_rects[0]["fill"].a < 255

