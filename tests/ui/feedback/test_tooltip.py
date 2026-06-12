from tiny_gui.ui import Component, BoxConstraints, Tooltip, Button


class TestTooltip:

    def test_default(self):
        t = Tooltip()
        assert t.content == ""

    def test_with_content(self):
        target = Button(text="悬停")
        t = Tooltip(content="提示文字", child=target)
        assert t.content == "提示文字"

    def test_position(self):
        t = Tooltip(content="提示", position="top")
        assert t._position is not None

    def test_layout(self):
        target = Button(text="悬停")
        t = Tooltip(content="提示文字", child=target)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_auto_max_zindex_default(self):
        t = Tooltip(content="提示")
        assert t._auto_max_zindex is False

    def test_auto_max_zindex_enabled(self):
        t = Tooltip(content="提示", auto_max_zindex=True)
        assert t._auto_max_zindex is True

    def test_show_hide(self):
        t = Tooltip(content="提示")
        assert t._visible_tooltip is False
        t.show(100, 100)
        assert t._visible_tooltip is True
        assert t._arrow_target_x == 100
        assert t._arrow_target_y == 100
        t.hide()
        assert t._visible_tooltip is False

    def test_show_without_position(self):
        t = Tooltip(content="提示")
        t.show()
        assert t._visible_tooltip is True
        assert t._arrow_target_x is None
        assert t._arrow_target_y is None
        t.hide()

    def test_close(self):
        t = Tooltip(content="提示")
        t.show()
        assert t._visible_tooltip is True
        t.close()
        assert t._visible_tooltip is False

    def test_without_child(self):
        t = Tooltip(content="纯文字提示")
        assert t._child is None
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w == 0
        assert h == 0
