from tiny_gui.ui import Component, BoxConstraints, Dialog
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
