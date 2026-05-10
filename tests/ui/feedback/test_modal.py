from tiny_gui.ui import Component, BoxConstraints, Modal, Text


class TestModal:

    def test_default(self):
        m = Modal()
        assert m.visible is False

    def test_with_child(self):
        child = Text(text="模态内容")
        m = Modal(child=child)
        assert len(m.children) > 0

    def test_show(self):
        m = Modal()
        m.show()
        assert m.visible is True

    def test_close(self):
        m = Modal()
        m.show()
        m.close()
        assert m.visible is False

    def test_layout(self):
        m = Modal()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = m.layout(constraints)
        assert w >= 0
        assert h >= 0
