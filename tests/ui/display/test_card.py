from tiny_gui.ui import Component, BoxConstraints, Card, Text


class TestCard:

    def test_default(self):
        c = Card()
        assert c.header == ""
        assert c.sub_header == ""
        assert c.shadow is True

    def test_with_header(self):
        c = Card(header="卡片标题")
        assert c.header == "卡片标题"

    def test_with_sub_header(self):
        c = Card(header="标题", sub_header="副标题")
        assert c.sub_header == "副标题"

    def test_with_child(self):
        child = Text(text="内容")
        c = Card(header="标题", child=child)
        assert len(c.children) > 0

    def test_no_shadow(self):
        c = Card(shadow=False)
        assert c.shadow is False

    def test_layout_with_child(self):
        child = Text(text="内容")
        c = Card(header="标题", child=child, padding=0)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_without_child(self):
        c = Card(header="标题")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_header_setter(self):
        c = Card(header="旧标题")
        c.header = "新标题"
        assert c.header == "新标题"

    def test_shadow_setter(self):
        c = Card(shadow=True)
        c.shadow = False
        assert c.shadow is False
