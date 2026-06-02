"""
GridView 网格布局组件独立测试

测试范围：
1. 基本属性：columns, spacing, run_spacing, alignment 枚举
2. 固定列数模式 vs max_cross_axis_extent 自适应模式
3. 空子组件行为
4. 单个/多个子组件网格排列
5. 列数自动计算（自适应模式）
6. 行高计算（取行内最大高度）
7. 交叉轴对齐：START, CENTER, END
8. get_preferred_size
9. 枚举 setter
10. 边界条件：0列、单行、单列、大量子组件
"""

from tiny_gui.ui import (
    Component, BoxConstraints, GridView,
    CrossAxisAlignment, MainAxisAlignment,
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


class TestGridViewBasic:
    """测试 GridView 基本属性和默认行为"""

    def test_default_columns(self):
        gv = GridView()
        assert gv.columns == 3

    def test_default_spacing(self):
        gv = GridView()
        assert gv.spacing == 10
        assert gv.run_spacing == 10

    def test_default_alignment(self):
        gv = GridView()
        assert gv.main_axis_align == MainAxisAlignment.START
        assert gv.cross_axis_align == CrossAxisAlignment.START

    def test_custom_columns(self):
        gv = GridView(columns=4)
        assert gv.columns == 4

    def test_columns_minimum_one(self):
        gv = GridView(columns=0)
        assert gv.columns == 1
        gv.columns = -5
        assert gv.columns == 1

    def test_max_cross_axis_extent(self):
        gv = GridView(max_cross_axis_extent=100)
        assert gv.max_cross_axis_extent == 100

    def test_max_cross_axis_extent_setter(self):
        gv = GridView()
        gv.max_cross_axis_extent = 80
        assert gv.max_cross_axis_extent == 80
        gv.max_cross_axis_extent = None
        assert gv.max_cross_axis_extent is None

    def test_enum_setters(self):
        gv = GridView()
        gv.main_axis_align = "center"
        assert gv.main_axis_align == MainAxisAlignment.CENTER
        gv.main_axis_align = MainAxisAlignment.END
        assert gv.main_axis_align == MainAxisAlignment.END
        gv.cross_axis_align = "center"
        assert gv.cross_axis_align == CrossAxisAlignment.CENTER
        gv.cross_axis_align = CrossAxisAlignment.END
        assert gv.cross_axis_align == CrossAxisAlignment.END

    def test_child_keyword(self):
        child = _FixedChild(100, 50)
        gv = GridView(child=child)
        assert len(gv.children) == 1
        assert gv.children[0] is child


class TestGridViewLayout:
    """测试 GridView 布局功能"""

    def test_empty(self):
        gv = GridView()
        w, h = gv.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 0
        assert h == 0

    def test_single_child(self):
        child = _FixedChild(100, 50)
        gv = GridView(children=[child], columns=2, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert child.offset_x == 0
        assert child.offset_y == 0

    def test_two_children_single_row(self):
        c1 = _FixedChild(100, 50, "c1")
        c2 = _FixedChild(100, 50, "c2")
        gv = GridView(children=[c1, c2], columns=2, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c1.offset_x == 0
        assert c2.offset_x > c1.offset_x
        assert c1.offset_y == 0
        assert c2.offset_y == 0

    def test_three_children_two_rows(self):
        c1 = _FixedChild(100, 50, "c1")
        c2 = _FixedChild(100, 50, "c2")
        c3 = _FixedChild(100, 50, "c3")
        gv = GridView(children=[c1, c2, c3], columns=2, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c1.offset_y == 0
        assert c2.offset_y == 0
        assert c3.offset_y > 0

    def test_spacing_between_cells(self):
        c1 = _FixedChild(100, 50, "c1")
        c2 = _FixedChild(100, 50, "c2")
        gv = GridView(children=[c1, c2], columns=2, spacing=20, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c2.offset_x - c1.offset_x >= cell_width(c1, gv, 400)

    def test_run_spacing_between_rows(self):
        c1 = _FixedChild(100, 50, "c1")
        c2 = _FixedChild(100, 50, "c2")
        c3 = _FixedChild(100, 50, "c3")
        gv = GridView(children=[c1, c2, c3], columns=2, spacing=10, run_spacing=30)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c3.offset_y >= 50 + 30

    def test_row_height_is_max_in_row(self):
        c1 = _FixedChild(100, 30, "c1")
        c2 = _FixedChild(100, 80, "c2")
        c3 = _FixedChild(100, 50, "c3")
        gv = GridView(children=[c1, c2, c3], columns=2, spacing=10, run_spacing=10)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c3.offset_y >= 80 + 10


class TestGridViewAutoColumns:
    """测试 max_cross_axis_extent 自适应列数"""

    def test_auto_columns_calculation(self):
        gv = GridView(max_cross_axis_extent=100, spacing=10)
        cols = gv._calc_columns(500)
        assert cols == int((500 + 10) / (100 + 10))

    def test_auto_columns_uses_extent_not_fixed(self):
        gv = GridView(columns=5, max_cross_axis_extent=150, spacing=10)
        cols = gv._calc_columns(500)
        assert cols == int((500 + 10) / (150 + 10))

    def test_auto_columns_minimum_one(self):
        gv = GridView(max_cross_axis_extent=1000, spacing=10)
        cols = gv._calc_columns(300)
        assert cols >= 1

    def test_auto_columns_with_null_extent(self):
        gv = GridView(columns=4)
        assert gv.max_cross_axis_extent is None
        cols = gv._calc_columns(500)
        assert cols == 4


class TestGridViewCrossAxisAlignment:
    """测试交叉轴对齐"""

    def test_cross_align_start(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 80)
        gv = GridView(children=[c1, c2], columns=2, cross_axis_align=CrossAxisAlignment.START)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c1.offset_y == 0

    def test_cross_align_center(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 80)
        gv = GridView(children=[c1, c2], columns=2, cross_axis_align=CrossAxisAlignment.CENTER,
                      spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c1.offset_y == (80 - 30) // 2

    def test_cross_align_end(self):
        c1 = _FixedChild(100, 30)
        c2 = _FixedChild(100, 80)
        gv = GridView(children=[c1, c2], columns=2, cross_axis_align=CrossAxisAlignment.END,
                      spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c1.offset_y == 80 - 30


class TestGridViewPreferredSize:
    """测试 get_preferred_size"""

    def test_empty(self):
        gv = GridView()
        w, h = gv.get_preferred_size()
        assert w == 100
        assert h == 50

    def test_with_children(self):
        c1 = _FixedChild(100, 50)
        c2 = _FixedChild(100, 50)
        gv = GridView(children=[c1, c2], columns=2, spacing=10, run_spacing=10)
        w, h = gv.get_preferred_size()
        assert w == 100 * 2 + 10
        assert h == 50


class TestGridViewEdgeCases:
    """测试边界条件"""

    def test_single_column(self):
        c1 = _FixedChild(100, 50)
        c2 = _FixedChild(100, 60)
        gv = GridView(children=[c1, c2], columns=1, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 400, 0, 500))
        assert c2.offset_y == 50

    def test_exact_fit(self):
        c1 = _FixedChild(100, 50)
        c2 = _FixedChild(100, 50)
        gv = GridView(children=[c1, c2], columns=2, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, 200, 0, 500))
        assert c1.width <= 100
        assert c2.width <= 100

    def test_infinite_constraints(self):
        c1 = _FixedChild(100, 50)
        gv = GridView(children=[c1], columns=2, spacing=0, run_spacing=0)
        gv.layout(BoxConstraints(0, float('inf'), 0, float('inf')))
        assert c1.offset_x >= 0
        assert c1.offset_y >= 0

    def test_many_children(self):
        children = [_FixedChild(80, 40, f"c{i}") for i in range(12)]
        gv = GridView(children=children, columns=3, spacing=5, run_spacing=5)
        w, h = gv.layout(BoxConstraints(0, 300, 0, 500))
        assert h >= 40 * 4 + 5 * 3

    def test_height_respects_constraints(self):
        children = [_FixedChild(100, 200, f"c{i}") for i in range(9)]
        gv = GridView(children=children, columns=3, spacing=0, run_spacing=0)
        w, h = gv.layout(BoxConstraints(0, 500, 0, 300))
        assert h <= 300

    def test_layout_sets_self_width_height(self):
        children = [_FixedChild(100, 50) for _ in range(4)]
        gv = GridView(children=children, columns=2, spacing=10, run_spacing=10)
        w, h = gv.layout(BoxConstraints(0, 500, 0, 500))
        assert gv.width == w
        assert gv.height == h

    def test_layout_sets_self_width_height_empty(self):
        gv = GridView()
        w, h = gv.layout(BoxConstraints(0, 500, 0, 500))
        assert gv.width == w
        assert gv.height == h


def cell_width(child, gv, available):
    total_spacing = gv.spacing * (gv.columns - 1) if gv.columns > 1 else 0
    return max(0, (available - total_spacing) / gv.columns)
