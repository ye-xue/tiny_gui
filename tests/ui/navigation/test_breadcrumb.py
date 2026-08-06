from tiny_gui.ui import BoxConstraints, Breadcrumb
from tiny_gui.ui.navigation.breadcrumb import BreadcrumbItem


class TestBreadcrumbItem:
    def test_default(self):
        item = BreadcrumbItem(text="首页")
        assert item.text == "首页"
        assert item.path is None

    def test_with_path(self):
        item = BreadcrumbItem(text="首页", path="/home")
        assert item.path == "/home"


class TestBreadcrumb:
    def test_default(self):
        b = Breadcrumb()
        assert b.separator == "/"

    def test_with_items(self):
        items = [
            BreadcrumbItem(text="首页", path="/home"),
            BreadcrumbItem(text="产品", path="/products"),
            BreadcrumbItem(text="详情"),
        ]
        b = Breadcrumb(items=items)
        assert len(b.items) == 3

    def test_custom_separator(self):
        b = Breadcrumb(separator=">")
        assert b.separator == ">"

    def test_layout(self):
        items = [
            BreadcrumbItem(text="首页", path="/home"),
            BreadcrumbItem(text="详情"),
        ]
        b = Breadcrumb(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = b.layout(constraints)
        assert w > 0
        assert h > 0


class TestBreadcrumbRenderLocalCoordinates:
    """局部坐标模型回归：Breadcrumb.render 必须 translate(offset) 到自身位置"""

    def test_render_translates_offset(self):
        from unittest.mock import MagicMock

        items = [
            BreadcrumbItem(text="首页", path="/home"),
            BreadcrumbItem(text="详情"),
        ]
        b = Breadcrumb(items=items)
        b.offset_x = 30.0
        b.offset_y = 40.0
        b.layout(BoxConstraints(0, 500, 0, 500))

        ctx = MagicMock()
        ctx.measure_text = lambda text, font: (len(str(text)) * 7, 12)
        b.render(ctx)

        assert any(
            args == (30.0, 40.0) for args, _ in ctx.translate.call_args_list
        ), "Breadcrumb.render 必须 translate(offset_x, offset_y)"
