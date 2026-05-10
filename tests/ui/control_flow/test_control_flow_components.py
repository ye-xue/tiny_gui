from tiny_gui.ui import Component, BoxConstraints, Show, Match, ForEach, Visible, Text
from tiny_gui.core import create_signal


class TestShow:

    def test_default(self):
        s = Show()
        assert s.virtual_children == [] or s.virtual_children is not None

    def test_with_child_when_true(self):
        child = Text(text="显示内容")
        s = Show(when=True, child=child)
        s.mount()
        assert len(s.virtual_children) > 0

    def test_with_child_when_false(self):
        child = Text(text="隐藏内容")
        s = Show(when=False, child=child)
        s.mount()
        assert len(s.virtual_children) == 0

    def test_layout_when_visible(self):
        child = Text(text="显示内容")
        s = Show(when=True, child=child)
        s.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_layout_when_hidden(self):
        child = Text(text="隐藏内容")
        s = Show(when=False, child=child)
        s.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w >= 0
        assert h >= 0


class TestVisible:

    def test_default(self):
        v = Visible()
        assert v.virtual_children is not None

    def test_with_child_when_true(self):
        child = Text(text="可见内容")
        v = Visible(when=True, child=child)
        v.mount()
        assert len(v.virtual_children) > 0

    def test_with_child_when_false(self):
        child = Text(text="不可见内容")
        v = Visible(when=False, child=child)
        v.mount()
        assert len(v.virtual_children) > 0

    def test_layout_when_visible(self):
        child = Text(text="可见内容")
        v = Visible(when=True, child=child)
        v.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = v.layout(constraints)
        assert w >= 0
        assert h >= 0


class TestMatch:

    def test_default(self):
        m = Match()
        assert m.virtual_children == [] or m.virtual_children is not None

    def test_first_matching_case(self):
        m = Match(cases=[
            (False, [Text(text="条件1")]),
            (True, [Text(text="条件2")]),
            (True, [Text(text="条件3")]),
        ])
        m.mount()
        assert len(m.virtual_children) > 0

    def test_else_case(self):
        m = Match(cases=[
            (False, [Text(text="条件1")]),
            (None, [Text(text="默认")]),
        ])
        m.mount()
        assert len(m.virtual_children) > 0

    def test_no_match(self):
        m = Match(cases=[
            (False, [Text(text="条件1")]),
            (False, [Text(text="条件2")]),
        ])
        m.mount()
        assert len(m.virtual_children) == 0


class TestForEach:

    def test_default(self):
        f = ForEach()
        assert f.virtual_children is not None

    def test_with_list(self):
        f = ForEach(
            each=["A", "B", "C"],
            render=lambda item: Text(text=item)
        )
        f.mount()
        assert len(f.virtual_children) == 3

    def test_empty_list(self):
        f = ForEach(
            each=[],
            render=lambda item: Text(text=item)
        )
        f.mount()
        assert len(f.virtual_children) == 0

    def test_layout(self):
        f = ForEach(
            each=["A", "B"],
            render=lambda item: Text(text=item)
        )
        f.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = f.layout(constraints)
        assert w >= 0
        assert h >= 0
