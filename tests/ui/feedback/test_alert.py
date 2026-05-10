from tiny_gui.ui import Component, BoxConstraints, Alert
from tiny_gui.ui.enums import ComponentType


class TestAlert:

    def test_default(self):
        a = Alert()
        assert a.title == ""
        assert a.type == ComponentType.DEFAULT

    def test_with_title(self):
        a = Alert(title="提示信息")
        assert a.title == "提示信息"

    def test_type(self):
        a = Alert(title="成功", type="success")
        assert a.type == ComponentType.SUCCESS

    def test_closable(self):
        a = Alert(title="可关闭", closable=True)
        assert a.closable is True

    def test_show_icon(self):
        a = Alert(title="带图标", show_icon=True)
        assert a.show_icon is True

    def test_layout(self):
        a = Alert(title="提示信息")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = a.layout(constraints)
        assert w > 0
        assert h > 0

    def test_all_types(self):
        for ct in ComponentType:
            a = Alert(title=ct.name, type=ct)
            assert a.type == ct
