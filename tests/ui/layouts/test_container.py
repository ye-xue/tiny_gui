"""
Container 通用容器布局组件独立测试

测试范围：
1. 基本属性：width, height, padding, margin, color, border_* 等
2. 空子组件行为
3. 固定尺寸
4. padding 和 margin 计算
5. 5种对齐方式：CENTER, TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT, BOTTOM_RIGHT
6. get_preferred_size
7. 约束边界条件
8. 枚举 setter
9. tuple 形式的 padding 和 margin
"""

from tiny_gui.ui import Component, BoxConstraints, Container
from tiny_gui.ui.enums import ContainerAlignment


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


class TestContainerBasic:
    """测试 Container 基本属性和默认行为"""

    def test_default_attributes(self):
        c = Container()
        assert c.fixed_width is None
        assert c.fixed_height is None
        assert c.padding_left == 0
        assert c.padding_top == 0
        assert c.padding_right == 0
        assert c.padding_bottom == 0
        assert c.margin_left == 0
        assert c.margin_top == 0
        assert c.margin_right == 0
        assert c.margin_bottom == 0
        assert c.alignment is None

    def test_fixed_width_height(self):
        c = Container(width=200, height=150)
        assert c.fixed_width == 200
        assert c.fixed_height == 150

    def test_alignment_enum(self):
        c = Container(alignment=ContainerAlignment.TOP_LEFT)
        assert c.alignment == ContainerAlignment.TOP_LEFT

    def test_alignment_string(self):
        c = Container(alignment="bottom_right")
        assert c.alignment == ContainerAlignment.BOTTOM_RIGHT

    def test_alignment_setter(self):
        c = Container()
        c.alignment = "top_left"
        assert c.alignment == ContainerAlignment.TOP_LEFT
        c.alignment = ContainerAlignment.CENTER
        assert c.alignment == ContainerAlignment.CENTER
        c.alignment = None
        assert c.alignment is None

    def test_preferred_size_no_child_no_fixed(self):
        c = Container()
        w, h = c.get_preferred_size()
        assert w == 0
        assert h == 0

    def test_preferred_size_no_child_fixed(self):
        c = Container(width=200, height=100)
        w, h = c.get_preferred_size()
        assert w == 200
        assert h == 100

    def test_preferred_size_with_child(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=0, margin=0)
        w, h = c.get_preferred_size()
        assert w == 100
        assert h == 50

    def test_preferred_size_with_padding(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=20, margin=0)
        w, h = c.get_preferred_size()
        assert w == 100 + 20 + 20
        assert h == 50 + 20 + 20


class TestContainerLayout:
    """测试 Container 布局功能"""

    def test_layout_no_child(self):
        c = Container()
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 500
        assert h == 500
        assert c.width == w
        assert c.height == h

    def test_layout_no_child_only_height(self):
        c = Container(height=40)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 500
        assert h == 40
        assert c.width == w
        assert c.height == h

    def test_layout_no_child_only_width(self):
        c = Container(width=200)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 200
        assert h == 500
        assert c.width == w
        assert c.height == h

    def test_layout_no_child_fixed(self):
        c = Container(width=200, height=100)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 200
        assert h == 100
        assert c.width == w
        assert c.height == h

    def test_layout_with_child(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=0, margin=0, alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 100
        assert h == 50
        assert c.width == w
        assert c.height == h
        assert child.offset_x == 0
        assert child.offset_y == 0

    def test_layout_with_fixed_size(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, width=300, height=200, padding=0, margin=0)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 300
        assert h == 200

    def test_layout_constrained_by_parent(self):
        child = _FixedChild(500, 300)
        c = Container(child=child, padding=0, margin=0)
        w, h = c.layout(BoxConstraints(0, 300, 0, 200))
        assert w <= 300
        assert h <= 200


class TestContainerPadding:
    """测试 Container 内边距"""

    def test_int_padding(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=20, margin=0, alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 100 + 40
        assert h == 50 + 40
        assert child.offset_x == 20
        assert child.offset_y == 20

    def test_tuple_padding(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=(5, 10, 15, 20), margin=0, alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert c.padding_left == 5
        assert c.padding_top == 10
        assert c.padding_right == 15
        assert c.padding_bottom == 20
        assert w == 100 + 5 + 15
        assert h == 50 + 10 + 20
        assert child.offset_x == 5
        assert child.offset_y == 10

    def test_padding_constrains_child(self):
        child = _FixedChild(500, 50)
        c = Container(child=child, padding=30, margin=0)
        c.layout(BoxConstraints(0, 200, 0, 500))
        assert child.width <= 200 - 30 - 30


class TestContainerMargin:
    """测试 Container 外边距"""

    def test_int_margin(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=0, margin=15, alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 100 + 30
        assert h == 50 + 30

    def test_tuple_margin(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=0, margin=(10, 20, 30, 40), alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert c.margin_left == 10
        assert c.margin_top == 20
        assert c.margin_right == 30
        assert c.margin_bottom == 40
        assert w == 100 + 10 + 30
        assert h == 50 + 20 + 40

    def test_padding_and_margin_combined(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=10, margin=20, alignment=ContainerAlignment.CENTER)
        w, h = c.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 100 + 20 + 40
        assert h == 50 + 20 + 40
        assert child.offset_x == 10
        assert child.offset_y == 10


class TestContainerAlignment:
    """测试 Container 对齐方式"""

    def test_align_center(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.CENTER)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == (200 - 50) // 2
        assert child.offset_y == (150 - 30) // 2

    def test_align_top_left(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.TOP_LEFT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 0
        assert child.offset_y == 0

    def test_align_top_right(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.TOP_RIGHT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 200 - 50
        assert child.offset_y == 0

    def test_align_bottom_left(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.BOTTOM_LEFT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 0
        assert child.offset_y == 150 - 30

    def test_align_bottom_right(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.BOTTOM_RIGHT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 200 - 50
        assert child.offset_y == 150 - 30

    def test_align_top_center(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.TOP_CENTER)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == (200 - 50) // 2
        assert child.offset_y == 0

    def test_align_center_left(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.CENTER_LEFT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 0
        assert child.offset_y == (150 - 30) // 2

    def test_align_center_right(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.CENTER_RIGHT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 200 - 50
        assert child.offset_y == (150 - 30) // 2

    def test_align_bottom_center(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=0, margin=0,
                      alignment=ContainerAlignment.BOTTOM_CENTER)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == (200 - 50) // 2
        assert child.offset_y == 150 - 30

    def test_align_with_padding(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, width=200, height=150, padding=(10, 20, 30, 40),
                      alignment=ContainerAlignment.TOP_LEFT)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.offset_x == 10
        assert child.offset_y == 20


class TestContainerConstraints:
    """测试 Container 在各种约束下的行为"""

    def test_tight_constraints(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=0, margin=0)
        w, h = c.layout(BoxConstraints.tight(200, 150))
        assert w == 200
        assert h == 150

    def test_min_constraints(self):
        child = _FixedChild(50, 30)
        c = Container(child=child, padding=0, margin=0)
        w, h = c.layout(BoxConstraints(200, 500, 100, 500))
        assert w >= 200
        assert h >= 100

    def test_fixed_size_less_than_child(self):
        child = _FixedChild(300, 200)
        c = Container(child=child, width=150, height=100, padding=0, margin=0)
        c.layout(BoxConstraints(0, 500, 0, 500))
        assert child.width <= 150
        assert child.height <= 100

    def test_padding_with_tight_constraints(self):
        child = _FixedChild(100, 50)
        c = Container(child=child, padding=30, margin=0)
        c.layout(BoxConstraints.tight(100, 100))
        assert child.width <= 100 - 60
        assert child.height <= 100 - 60
