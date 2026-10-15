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
        """回归：Dialog 在窗口树中且内部 Modal 已注册浮层栈时，Modal 只能在
        浮层渲染路径绘制一次——Dialog.render 再绘一遍会使遮罩 alpha 双重
        合成（明显偏暗）且内容文本被重复绘制。"""
        win = Window(title="t", width=400, height=300)
        dialog = Dialog(title="提示", content="内容")
        win.add_child(dialog)

        runner = headless_runner(win)
        runner.pump_frame()
        dialog.show()
        runner.pump_frame()

        # 固定动画为完成态，消除帧间进度抖动对绘制断言的影响
        dialog._modal._anim_ctrl.stop()
        dialog._modal._anim_ctrl._elapsed = dialog._modal._anim_ctrl._duration
        dialog._modal.request_repaint()

        ctx = runner.pump_frame()
        assert dialog._modal in win.content_stack.get_render_list()
        assert ctx.texts().count("提示") == 1

