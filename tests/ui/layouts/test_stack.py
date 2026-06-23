"""
Stack 堆叠布局 + Positioned 定位组件独立测试

测试范围：
Stack:
1. 基本属性：alignment, fit, clip_behavior
2. 空 Stack / 单个子组件 / 多个子组件
3. 尺寸策略：LOOSE vs EXPAND
4. 非定位子组件的9种对齐方式
5. 枚举 setter
6. get_preferred_size

Positioned:
1. 基本属性：top, left, right, bottom, width, height
2. 精确定位功能
3. 固定尺寸
4. left+right / top+bottom 拉伸模式
5. 无子组件行为
6. get_preferred_size
7. 枚举 setter（top/left/right/bottom/width/height）
"""

from tiny_gui.ui import (
    BoxConstraints,
    Component,
    Positioned,
    Stack,
    StackAlignment,
    StackFit,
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


class TestStackBasic:
    """测试 Stack 基本属性和默认行为"""

    def test_default_values(self):
        s = Stack()
        assert s.alignment == StackAlignment.TOP_LEFT
        assert s.fit == StackFit.LOOSE
        assert s.clip_behavior is False

    def test_enum_setters(self):
        s = Stack()
        s.alignment = "center"
        assert s.alignment == StackAlignment.CENTER
        s.alignment = StackAlignment.BOTTOM_RIGHT
        assert s.alignment == StackAlignment.BOTTOM_RIGHT
        s.fit = "expand"
        assert s.fit == StackFit.EXPAND
        s.fit = StackFit.LOOSE
        assert s.fit == StackFit.LOOSE

    def test_preferred_size_empty(self):
        s = Stack()
        w, h = s.get_preferred_size()
        assert w == 0
        assert h == 0

    def test_preferred_size_single_child(self):
        child = _FixedChild(120, 90)
        s = Stack(children=[child])
        w, h = s.get_preferred_size()
        assert w == 120
        assert h == 90

    def test_preferred_size_multiple_children(self):
        c1 = _FixedChild(100, 80)
        c2 = _FixedChild(150, 60)
        s = Stack(children=[c1, c2])
        w, h = s.get_preferred_size()
        assert w == 150
        assert h == 80

    def test_child_keyword(self):
        child = _FixedChild(100, 50)
        s = Stack(child=child)
        assert len(s.children) == 1
        assert s.children[0] is child


class TestStackLayout:
    """测试 Stack 布局功能"""

    def test_empty(self):
        s = Stack()
        w, h = s.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 0
        assert h == 0

    def test_single_child_loose(self):
        child = _FixedChild(100, 80)
        s = Stack(children=[child], fit=StackFit.LOOSE)
        w, h = s.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 500
        assert h == 500

    def test_multiple_children_loose(self):
        c1 = _FixedChild(100, 80)
        c2 = _FixedChild(60, 40)
        s = Stack(children=[c1, c2], fit=StackFit.LOOSE)
        w, h = s.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 500
        assert h == 500

    def test_expand_to_constraints(self):
        child = _FixedChild(100, 80)
        s = Stack(children=[child])
        w, h = s.layout(BoxConstraints(0, 300, 0, 200))
        assert w == 300
        assert h == 200

    def test_tight_constraints(self):
        child = _FixedChild(100, 80)
        s = Stack(children=[child])
        w, h = s.layout(BoxConstraints.tight(150, 120))
        assert w == 150
        assert h == 120


class TestStackAlignment:
    """测试 Stack 非定位子组件的对齐方式"""

    def test_alignment_top_left(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.TOP_LEFT)
        s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == 0
        assert child.offset_y == 0

    def test_alignment_top_center(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.TOP_CENTER)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == (w - 50) // 2
        assert child.offset_y == 0

    def test_alignment_top_right(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.TOP_RIGHT)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == w - 50
        assert child.offset_y == 0

    def test_alignment_center_left(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.CENTER_LEFT)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == 0
        assert child.offset_y == (h - 30) // 2

    def test_alignment_center(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.CENTER)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == (w - 50) // 2
        assert child.offset_y == (h - 30) // 2

    def test_alignment_center_right(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.CENTER_RIGHT)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == w - 50
        assert child.offset_y == (h - 30) // 2

    def test_alignment_bottom_left(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.BOTTOM_LEFT)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == 0
        assert child.offset_y == h - 30

    def test_alignment_bottom_center(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.BOTTOM_CENTER)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == (w - 50) // 2
        assert child.offset_y == h - 30

    def test_alignment_bottom_right(self):
        child = _FixedChild(50, 30)
        s = Stack(children=[child], alignment=StackAlignment.BOTTOM_RIGHT)
        w, h = s.layout(BoxConstraints(0, 500, 0, 400))
        assert child.offset_x == w - 50
        assert child.offset_y == h - 30


class TestPositionedBasic:
    """测试 Positioned 基本属性和默认行为"""

    def test_default_values(self):
        p = Positioned()
        assert p.top is None
        assert p.left is None
        assert p.right is None
        assert p.bottom is None
        assert p.fixed_width is None
        assert p.fixed_height is None

    def test_top_left(self):
        p = Positioned(top=10, left=20)
        assert p.top == 10
        assert p.left == 20

    def test_right_bottom(self):
        p = Positioned(right=30, bottom=40)
        assert p.right == 30
        assert p.bottom == 40

    def test_fixed_size(self):
        p = Positioned(width=100, height=50)
        assert p.fixed_width == 100
        assert p.fixed_height == 50

    def test_preferred_size_no_child(self):
        p = Positioned()
        w, h = p.get_preferred_size()
        assert w == 0
        assert h == 0

    def test_preferred_size_with_child(self):
        child = _FixedChild(80, 40)
        p = Positioned(child=child)
        w, h = p.get_preferred_size()
        assert w == 80
        assert h == 40

    def test_layout_no_child(self):
        p = Positioned()
        w, h = p.layout(BoxConstraints(0, 100, 0, 100))
        assert w == 0
        assert h == 0


class TestPositionedLayout:
    """测试 Positioned 在 Stack 中的布局功能"""

    def test_top_left_position(self):
        child = _FixedChild(50, 30)
        p = Positioned(child=child, top=10, left=15)
        s = Stack(children=[p])
        s.layout(BoxConstraints(0, 500, 0, 500))
        assert p.offset_x == 15
        assert p.offset_y == 10

    def test_right_bottom_position(self):
        child = _FixedChild(50, 30)
        p = Positioned(child=child, right=20, bottom=10)
        s = Stack(children=[p])
        w, h = s.layout(BoxConstraints(0, 300, 0, 200))
        assert p.offset_x == 300 - 50 - 20
        assert p.offset_y == 200 - 30 - 10

    def test_fixed_width_height(self):
        child = _FixedChild(100, 50)
        p = Positioned(child=child, width=80, height=40)
        s = Stack(children=[p])
        s.layout(BoxConstraints(0, 500, 0, 500))
        assert child.width == 80
        assert child.height == 40

    def test_left_right_stretch(self):
        child = _FixedChild(50, 30)
        p = Positioned(child=child, left=10, right=30)
        s = Stack(children=[p])
        s.layout(BoxConstraints(0, 200, 0, 200))
        assert child.width == 200 - 10 - 30

    def test_top_bottom_stretch(self):
        child = _FixedChild(50, 30)
        p = Positioned(child=child, top=10, bottom=50)
        s = Stack(children=[p])
        s.layout(BoxConstraints(0, 200, 0, 200))
        assert child.height == 200 - 10 - 50

    def test_multiple_positioned_in_stack(self):
        c1 = _FixedChild(50, 30)
        p1 = Positioned(child=c1, top=10, left=10)
        c2 = _FixedChild(40, 25)
        p2 = Positioned(child=c2, top=50, right=20)
        s = Stack(children=[p1, p2])
        s.layout(BoxConstraints(0, 300, 0, 200))
        assert p1.offset_x == 10
        assert p1.offset_y == 10
        assert p2.offset_x == 300 - 40 - 20
        assert p2.offset_y == 50

    def test_mixed_positioned_and_non_positioned(self):
        c1 = _FixedChild(50, 30)
        p1 = Positioned(child=c1, top=20, left=20)
        c2 = _FixedChild(100, 50)
        s = Stack(children=[c2, p1], alignment=StackAlignment.CENTER)
        s.layout(BoxConstraints(0, 300, 0, 200))
        assert p1.offset_x == 20
        assert p1.offset_y == 20
        assert c2.offset_x == (300 - 100) // 2
        assert c2.offset_y == (200 - 50) // 2
