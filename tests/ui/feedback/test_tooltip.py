from tiny_gui.ui import Component, BoxConstraints, Tooltip, Button


class TestTooltip:

    def test_default(self):
        t = Tooltip()
        assert t.content == ""

    def test_with_content(self):
        target = Button(text="悬停")
        t = Tooltip(content="提示文字", target=target)
        assert t.content == "提示文字"

    def test_position(self):
        t = Tooltip(content="提示", position="top")
        assert t._position is not None

    def test_layout(self):
        target = Button(text="悬停")
        t = Tooltip(content="提示文字", target=target)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w >= 0
        assert h >= 0
