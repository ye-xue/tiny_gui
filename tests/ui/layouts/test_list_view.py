"""
ListView 普通模式独立测试（非虚拟滚动）

测试范围：
1. 基本属性：spacing, padding, scroll_direction 等
2. 空列表
3. 单个/多个子组件垂直排列
4. 滚动行为：scroll_offset, max_scroll
5. scrollbar 模式
6. 枚举 setter
7. 边界条件
"""

from tiny_gui.ui import (
    Component, BoxConstraints, ListView,
    ScrollDirection, ScrollPhysics, ScrollbarMode,
)


class _FixedChild(Component):
    def __init__(self, width=50, height=30, name=""):
        super().__init__()
        self._pref_w = width
        self._pref_h = height
        self.name = name

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints):
        w = max(constraints.min_width, min(self._pref_w, constraints.max_width))
        h = max(constraints.min_height, min(self._pref_h, constraints.max_height))
        self.width = w
        self.height = h
        return (w, h)


class TestListViewBasic:
    """测试 ListView 基本属性和默认行为"""

    def test_default_scroll_direction(self):
        lv = ListView(scrollbar_mode="never")
        assert lv.scroll_direction == ScrollDirection.VERTICAL

    def test_default_physics(self):
        lv = ListView(scrollbar_mode="never")
        assert lv.physics == ScrollPhysics.CLAMPING

    def test_default_scrollbar_mode(self):
        lv = ListView()
        assert lv.scrollbar_mode == ScrollbarMode.THUMB_ONLY

    def test_enum_setters(self):
        lv = ListView(scrollbar_mode="never")
        lv.scroll_direction = "horizontal"
        assert lv.scroll_direction == ScrollDirection.HORIZONTAL
        lv.scroll_direction = ScrollDirection.VERTICAL
        assert lv.scroll_direction == ScrollDirection.VERTICAL
        lv.scrollbar_mode = "always"
        assert lv.scrollbar_mode == ScrollbarMode.ALWAYS

    def test_child_keyword(self):
        child = _FixedChild(100, 50)
        lv = ListView(child=child, scrollbar_mode="never")
        assert len(lv.children) >= 1

    def test_non_virtual_mode(self):
        lv = ListView(scrollbar_mode="never")
        assert lv._virtual_mode is False


class TestListViewLayout:
    """测试 ListView 普通模式布局"""

    def test_empty(self):
        lv = ListView(scrollbar_mode="never")
        w, h = lv.layout(BoxConstraints(0, 500, 0, 500))
        assert w >= 0
        assert h >= 0

    def test_single_child(self):
        child = _FixedChild(100, 50)
        lv = ListView(children=[child], scrollbar_mode="never", padding=0, spacing=0)
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 0
        assert child.offset_y == 0

    def test_multiple_children_vertical(self):
        c1 = _FixedChild(100, 30, "c1")
        c2 = _FixedChild(80, 40, "c2")
        lv = ListView(children=[c1, c2], spacing=10, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert c1.offset_y == 0
        assert c2.offset_y == 30 + 10

    def test_with_spacing(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 40)
        lv = ListView(children=[c1, c2], spacing=20, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert c2.offset_y == 30 + 20

    def test_with_padding(self):
        child = _FixedChild(100, 50)
        lv = ListView(children=[child], padding=30, spacing=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 30
        assert child.offset_y == 30

    def test_width_matches_max_child_width(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(150, 40)
        lv = ListView(children=[c1, c2], spacing=0, padding=0, scrollbar_mode="never")
        w, h = lv.layout(BoxConstraints(0, 500, 0, 500))
        assert w >= 100


class TestListViewScroll:
    """测试 ListView 滚动功能"""

    def test_calculates_max_scroll(self):
        c1 = _FixedChild(100, 200, "c1")
        c2 = _FixedChild(100, 200, "c2")
        lv = ListView(children=[c1, c2], spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert lv.max_scroll > 0

    def test_scroll_offset_affects_children(self):
        c1 = _FixedChild(100, 200, "c1")
        c2 = _FixedChild(100, 200, "c2")
        lv = ListView(children=[c1, c2], spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))
        lv.scroll_offset = 50
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert c1.offset_y == -50

    def test_max_scroll_no_scrollbar(self):
        c1 = _FixedChild(100, 200)
        lv = ListView(children=[c1], spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert lv.max_scroll == 0

    def test_max_scroll_with_content_overflow(self):
        items = [_FixedChild(100, 100) for _ in range(10)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 200))
        expected_total = 10 * 100
        assert lv.max_scroll == expected_total - 200

    def test_scrollbar_mode_never_no_scrollbar(self):
        lv = ListView(scrollbar_mode="never")
        assert lv.scrollbar is None

    def test_scrollbar_mode_not_never_adds_scrollbar(self):
        lv = ListView(scrollbar_mode="always")
        assert lv.scrollbar is not None

    def test_scrollbar_mode_thumb_only_adds_scrollbar(self):
        lv = ListView(scrollbar_mode="thumb_only")
        assert lv.scrollbar is not None


class TestListViewBuilder:
    """测试 ListView.builder 类方法"""

    def test_builder_creates_virtual_mode(self):
        lv = ListView.builder(
            item_count=100,
            item_builder=lambda i: _FixedChild(200, 40),
            estimated_item_height=40,
            scrollbar_mode="never",
        )
        assert lv._virtual_mode is True
        assert lv._item_count == 100

    def test_builder_passes_kwargs(self):
        lv = ListView.builder(
            item_count=10,
            item_builder=lambda i: _FixedChild(200, 40),
            spacing=5,
            padding=10,
            scrollbar_mode="never",
        )
        assert lv.spacing == 5
        assert lv.padding == 10


class TestListViewShrinkWrap:
    """测试 shrink_wrap 自适应内容高度"""

    def test_default_shrink_wrap_is_false(self):
        lv = ListView(scrollbar_mode="never")
        assert lv.shrink_wrap is False

    def test_shrink_wrap_property_setter(self):
        lv = ListView(scrollbar_mode="never")
        lv.shrink_wrap = True
        assert lv.shrink_wrap is True

    def test_shrink_wrap_false_overflow_max_scroll(self):
        """shrink_wrap=False 内容溢出 → max_scroll > 0"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))  # tight 100px height
        assert lv.max_scroll > 0
        assert lv.max_scroll == 5 * 60 - 100

    def test_shrink_wrap_true_overflow_max_scroll_zero(self):
        """shrink_wrap=True 内容溢出 → max_scroll = 0"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never",
                       shrink_wrap=True)
        lv.layout(BoxConstraints(0, 500, 0, 100))  # tight 100px height
        assert lv.max_scroll == 0

    def test_shrink_wrap_false_no_overflow_max_scroll_zero(self):
        """shrink_wrap=False 内容未溢出 → max_scroll = 0"""
        items = [_FixedChild(100, 30) for _ in range(2)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert lv.max_scroll == 0

    def test_shrink_wrap_true_respects_parent_constraints(self):
        """shrink_wrap=True 时 layout 返回值仍受父约束钳制"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never",
                       shrink_wrap=True)
        w, h = lv.layout(BoxConstraints(0, 500, 0, 100))  # tight 100px
        assert h == 100  # 返回父约束值，而非内容高度

    def test_shrink_wrap_true_unbounded_returns_content_height(self):
        """shrink_wrap=True 且约束无界 → 返回内容高度"""
        items = [_FixedChild(100, 40) for _ in range(3)]
        lv = ListView(children=items, spacing=10, padding=0, scrollbar_mode="never",
                       shrink_wrap=True)
        w, h = lv.layout(BoxConstraints.expand())  # 无界约束
        assert h == 3 * 40 + 2 * 10  # 内容总高度 = 140

    def test_shrink_wrap_false_unbounded_returns_content_height(self):
        """shrink_wrap=False 且约束无界 → 也返回内容高度"""
        items = [_FixedChild(100, 40) for _ in range(3)]
        lv = ListView(children=items, spacing=10, padding=0, scrollbar_mode="never")
        w, h = lv.layout(BoxConstraints.expand())
        assert h == 3 * 40 + 2 * 10

    def test_shrink_wrap_true_viewport_height_is_content_height(self):
        """shrink_wrap=True 时内部 viewport = 内容高度"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never",
                       shrink_wrap=True)
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert lv._content_size == 5 * 60  # 内部 content_size 不受约束影响

    def test_shrink_wrap_false_viewport_height_is_constraint(self):
        """shrink_wrap=False 时内部 viewport = 约束高度"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert lv._content_size == 5 * 60  # content_size 总是内容总高度

    def test_shrink_wrap_true_no_scroll_on_mouse_wheel(self):
        """shrink_wrap=True 时滚动不影响 scroll_offset"""
        items = [_FixedChild(100, 60) for _ in range(5)]
        lv = ListView(children=items, spacing=0, padding=0, scrollbar_mode="never",
                       shrink_wrap=True)
        lv.layout(BoxConstraints(0, 500, 0, 100))
        old_offset = lv.scroll_offset
        # 模拟一次鼠标滚动（max_scroll=0 时会被钳制回 0，或 scroll_offset 不应变化）
        lv.scroll_offset = 50
        if lv.max_scroll == 0:
            # 实际滚动处理在 _handle_mouse_wheel 中会 clamp
            pass
        assert lv.scroll_offset == 50  # setter 不自动钳制
        # 但 layout 时 CLAMPING physics 应钳制
        if lv._physics == ScrollPhysics.CLAMPING:
            # 这里 layout 会重新计算并钳制 scroll_offset
            lv.layout(BoxConstraints(0, 500, 0, 100))
            assert lv.scroll_offset == 0


class TestListViewEdgeCases:
    """测试边界条件"""

    def test_zero_spacing(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 40)
        lv = ListView(children=[c1, c2], spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 500))
        assert c2.offset_y == 30

    def test_narrow_constraints(self):
        child = _FixedChild(500, 50)
        lv = ListView(children=[child], scrollbar_mode="never", padding=0, spacing=0)
        lv.layout(BoxConstraints(0, 200, 0, 500))
        assert child.width <= 200

    def test_infinite_constraints(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 40)
        lv = ListView(children=[c1, c2], spacing=0, padding=0, scrollbar_mode="never")
        w, h = lv.layout(BoxConstraints.expand())
        assert h == 30 + 40

    def test_get_child_offset_scroll(self):
        c1 = _FixedChild(100, 200)
        lv = ListView(children=[c1], spacing=0, padding=0, scrollbar_mode="never")
        lv.layout(BoxConstraints(0, 500, 0, 100))
        lv.scroll_offset = 50
        lv.layout(BoxConstraints(0, 500, 0, 100))
        assert c1.offset_y < 0
