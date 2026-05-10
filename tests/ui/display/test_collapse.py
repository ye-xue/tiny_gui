from tiny_gui.ui import Component, BoxConstraints, Collapse, Text
from tiny_gui.ui.display.collapse import CollapseItem


class TestCollapseItem:

    def test_default(self):
        item = CollapseItem(title="标题")
        assert item.title == "标题"
        assert item.child is None
        assert item.disabled is False
        assert item.expanded is False

    def test_with_child(self):
        child = Text(text="内容")
        item = CollapseItem(title="标题", child=child)
        assert item.child is not None

    def test_disabled(self):
        item = CollapseItem(title="禁用", disabled=True)
        assert item.disabled is True


class TestCollapse:

    def test_default(self):
        c = Collapse()
        assert c.accordion is False
        assert c.items is None or c.items == []

    def test_with_items(self):
        items = [
            CollapseItem(title="项目1"),
            CollapseItem(title="项目2"),
        ]
        c = Collapse(items=items)
        assert len(c.items) == 2

    def test_accordion(self):
        c = Collapse(accordion=True)
        assert c.accordion is True

    def test_layout(self):
        items = [
            CollapseItem(title="项目1", child=Text(text="内容1")),
            CollapseItem(title="项目2", child=Text(text="内容2")),
        ]
        c = Collapse(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_empty(self):
        c = Collapse()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w >= 0
        assert h >= 0
