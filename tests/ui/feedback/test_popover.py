from tiny_gui.ui import Component, BoxConstraints, Popover, Button


class TestPopover:

    def test_default(self):
        p = Popover()
        assert p.content == ""

    def test_with_content(self):
        target = Button(text="点击")
        p = Popover(content="弹出内容", target=target)
        assert p.content == "弹出内容"

    def test_position(self):
        p = Popover(content="弹出", position="bottom")
        assert p._position is not None

    def test_layout(self):
        target = Button(text="点击")
        p = Popover(content="弹出内容", target=target)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w >= 0
        assert h >= 0
