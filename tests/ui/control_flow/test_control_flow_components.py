from unittest.mock import MagicMock

from tiny_gui.ui import BoxConstraints, Column, ForEach, MainAxisSize, Match, Show, Text, Visible


class TestShow:
    def test_default(self):
        s = Show()
        assert s.virtual_children == [] or s.virtual_children is not None

    def test_with_child_when_true(self):
        s = Show(when=True, builder=lambda: Text(text="显示内容"))
        s.mount()
        assert len(s.virtual_children) > 0

    def test_with_child_when_false(self):
        s = Show(when=False, builder=lambda: Text(text="隐藏内容"))
        s.mount()
        assert len(s.virtual_children) == 0

    def test_layout_when_visible(self):
        s = Show(when=True, builder=lambda: Text(text="显示内容"))
        s.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_layout_when_hidden(self):
        s = Show(when=False, builder=lambda: Text(text="隐藏内容"))
        s.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_invisible_when_false(self):
        s = Show(when=False, builder=lambda: Text(text="隐藏内容"))
        s.mount()
        assert s.visible is False

    def test_visible_when_true(self):
        s = Show(when=True, builder=lambda: Text(text="显示内容"))
        s.mount()
        assert s.visible is True

    def test_toggle_restores_visibility(self):
        s = Show(when=False, builder=lambda: Text(text="内容"))
        s.mount()
        assert s.visible is False
        s.when = True
        assert s.visible is True
        assert len(s.virtual_children) > 0
        s.when = False
        assert s.visible is False
        assert len(s.virtual_children) == 0

    def test_switching_shows_keep_position(self):
        # 模拟动态内容切换 demo：隐藏的 Show 不占位，切换后内容位置一致
        show_a = Show(when=True, builder=lambda: Text(text="内容 A"))
        show_b = Show(when=False, builder=lambda: Text(text="内容 B"))
        col = Column(children=[show_a, show_b], spacing=10, main_axis_size=MainAxisSize.MIN)
        show_a.mount()
        show_b.mount()
        col.layout(BoxConstraints(0, 500, 0, 500))
        y_a = show_a.virtual_children[0].offset_y
        show_a.when = False
        show_b.when = True
        col.layout(BoxConstraints(0, 500, 0, 500))
        y_b = show_b.virtual_children[0].offset_y
        assert y_a == y_b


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
        m = Match(
            cases=[
                (False, lambda: Text(text="条件1")),
                (True, lambda: Text(text="条件2")),
                (True, lambda: Text(text="条件3")),
            ]
        )
        m.mount()
        assert len(m.virtual_children) > 0

    def test_else_case(self):
        m = Match(
            cases=[
                (False, lambda: Text(text="条件1")),
                (None, lambda: Text(text="默认")),
            ]
        )
        m.mount()
        assert len(m.virtual_children) > 0

    def test_no_match(self):
        m = Match(
            cases=[
                (False, lambda: Text(text="条件1")),
                (False, lambda: Text(text="条件2")),
            ]
        )
        m.mount()
        assert len(m.virtual_children) == 0


class TestForEach:
    def test_default(self):
        f = ForEach()
        assert f.virtual_children is not None

    def test_with_list(self):
        f = ForEach(each=["A", "B", "C"], render=lambda item: Text(text=item))
        f.mount()
        assert len(f.virtual_children) == 3

    def test_empty_list(self):
        f = ForEach(each=[], render=lambda item: Text(text=item))
        f.mount()
        assert len(f.virtual_children) == 0

    def test_layout(self):
        f = ForEach(each=["A", "B"], render=lambda item: Text(text=item))
        f.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = f.layout(constraints)
        assert w >= 0
        assert h >= 0


class TestRenderLocalCoordinates:
    """局部坐标模型回归：控制流组件 render 必须 translate(offset) 到自身位置

    否则子组件（各自 translate 相对偏移）会丢失控制流组件所在层的位置偏移。
    """

    @staticmethod
    def _make_ctx():
        ctx = MagicMock()
        ctx.measure_text = lambda text, font: (len(str(text)) * 7, 12)
        ctx.create_path.return_value = MagicMock()
        return ctx

    @staticmethod
    def _has_translate(ctx, x, y):
        return any(args == (x, y) for args, _ in ctx.translate.call_args_list)

    def test_show_translates_offset(self):
        s = Show(when=True, builder=lambda: Text(text="内容"))
        s.mount()
        s.offset_x = 30.0
        s.offset_y = 40.0
        s.layout(BoxConstraints(0, 500, 0, 500))
        ctx = self._make_ctx()
        s.render(ctx)
        assert self._has_translate(ctx, 30.0, 40.0), "Show.render 必须 translate(offset_x, offset_y)"

    def test_for_each_translates_offset(self):
        f = ForEach(each=["A", "B"], render=lambda item: Text(text=item))
        f.mount()
        f.offset_x = 30.0
        f.offset_y = 40.0
        f.layout(BoxConstraints(0, 500, 0, 500))
        ctx = self._make_ctx()
        f.render(ctx)
        assert self._has_translate(ctx, 30.0, 40.0), "ForEach.render 必须 translate(offset_x, offset_y)"

    def test_match_translates_offset(self):
        m = Match(cases=[(True, lambda: Text(text="分支"))])
        m.mount()
        m.offset_x = 30.0
        m.offset_y = 40.0
        m.layout(BoxConstraints(0, 500, 0, 500))
        ctx = self._make_ctx()
        m.render(ctx)
        assert self._has_translate(ctx, 30.0, 40.0), "Match.render 必须 translate(offset_x, offset_y)"
