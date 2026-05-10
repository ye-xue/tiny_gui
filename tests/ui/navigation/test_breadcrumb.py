from tiny_gui.ui import Component, BoxConstraints, Breadcrumb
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
