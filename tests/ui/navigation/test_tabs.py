from tiny_gui.ui import Component, BoxConstraints, Tabs, Text
from tiny_gui.ui.navigation.tabs import TabItem
from tiny_gui.ui.enums import ComponentSize


class TestTabItem:

    def test_default(self):
        item = TabItem(label="标签")
        assert item.label == "标签"
        assert item.child is None
        assert item.disabled is False

    def test_with_child(self):
        child = Text(text="内容")
        item = TabItem(label="标签", child=child)
        assert item.child is not None

    def test_disabled(self):
        item = TabItem(label="禁用", disabled=True)
        assert item.disabled is True


class TestTabs:

    def test_default(self):
        t = Tabs()
        assert t.active_index == 0
        assert t.size == ComponentSize.DEFAULT

    def test_with_items(self):
        items = [
            TabItem(label="标签1", child=Text(text="内容1")),
            TabItem(label="标签2", child=Text(text="内容2")),
        ]
        t = Tabs(items=items)
        assert len(t.items) == 2

    def test_active_index(self):
        items = [
            TabItem(label="标签1", child=Text(text="内容1")),
            TabItem(label="标签2", child=Text(text="内容2")),
        ]
        t = Tabs(items=items, active_index=1)
        assert t.active_index == 1

    def test_size(self):
        t = Tabs(size=ComponentSize.SMALL)
        assert t.size == ComponentSize.SMALL

    def test_layout(self):
        items = [
            TabItem(label="标签1", child=Text(text="内容1")),
            TabItem(label="标签2", child=Text(text="内容2")),
        ]
        t = Tabs(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0
