from tiny_gui.ui import BoxConstraints, Button, Tooltip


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

    def test_manual_line_breaks(self):
        t = Tooltip(content="第一行\n第二行\n第三行")
        t._font_size = 14
        t._tooltip_padding_h = 11
        t._tooltip_padding_v = 5
        t._measure_tooltip()
        assert len(t._tooltip_lines) == 3
        assert t._tooltip_lines[0] == "第一行"
        assert t._tooltip_lines[1] == "第二行"
        assert t._tooltip_lines[2] == "第三行"

    def test_manual_line_breaks_blank_line(self):
        t = Tooltip(content="第一行\n\n第三行")
        t._font_size = 14
        t._tooltip_padding_h = 11
        t._tooltip_padding_v = 5
        t._measure_tooltip()
        assert len(t._tooltip_lines) == 3
        assert t._tooltip_lines[0] == "第一行"
        assert t._tooltip_lines[1] == ""
        assert t._tooltip_lines[2] == "第三行"

    def test_manual_line_breaks_crlf(self):
        t = Tooltip(content="第一行\r\n第二行")
        t._font_size = 14
        t._tooltip_padding_h = 11
        t._tooltip_padding_v = 5
        t._measure_tooltip()
        assert len(t._tooltip_lines) == 2
        assert t._tooltip_lines[0] == "第一行"
        assert t._tooltip_lines[1] == "第二行"
