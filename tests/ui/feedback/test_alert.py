from tiny_gui.ui import Alert, BoxConstraints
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


class TestAlertRenderLocalCoordinates:
    """局部坐标模型回归：Alert.render 必须 translate(offset) 到自身位置

    否则 _root（Container，offset 相对 Alert 为 0,0）会丢失 Alert 所在层的位置偏移。
    """

    def test_render_translates_offset(self):
        from unittest.mock import MagicMock

        alert = Alert(title="成功提示", message="操作成功", type=ComponentType.SUCCESS)
        alert.offset_x = 30.0
        alert.offset_y = 40.0
        alert.layout(BoxConstraints(0, 500, 0, 500))

        ctx = MagicMock()
        ctx.measure_text = lambda text, font: (len(str(text)) * 7, 12)
        alert.render(ctx)

        assert any(
            args == (30.0, 40.0) for args, _ in ctx.translate.call_args_list
        ), "Alert.render 必须 translate(offset_x, offset_y)"
