from tiny_gui.ui import BoxConstraints, Tabs, Text
from tiny_gui.ui.navigation.tabs import TabItem


class TestTabItem:
    def test_default(self):
        item = TabItem("标签", "标签")
        assert item.label == "标签"
        assert item.children is None
        assert item.disabled is False

    def test_with_child(self):
        child = Text(text="内容")
        item = TabItem("标签", "标签", children=child)
        assert item.children is not None

    def test_disabled(self):
        item = TabItem("禁用", "禁用", disabled=True)
        assert item.disabled is True


class TestTabs:
    def test_default(self):
        t = Tabs()
        assert t.active_key == ""
        assert t.tab_height is None
        assert t.effective_tab_height == 40

    def test_with_items(self):
        items = [
            TabItem("标签1", "标签1", children=Text(text="内容1")),
            TabItem("标签2", "标签2", children=Text(text="内容2")),
        ]
        t = Tabs(items=items)
        assert len(t.items) == 2

    def test_active_key(self):
        items = [
            TabItem("k1", "标签1", children=Text(text="内容1")),
            TabItem("k2", "标签2", children=Text(text="内容2")),
        ]
        t = Tabs(items=items, active_key="k2")
        assert t.active_key == "k2"

    def test_custom_tab_height(self):
        t = Tabs(tab_height=50)
        assert t.tab_height == 50

    def test_layout(self):
        items = [
            TabItem("标签1", "标签1", children=Text(text="内容1")),
            TabItem("标签2", "标签2", children=Text(text="内容2")),
        ]
        t = Tabs(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0
