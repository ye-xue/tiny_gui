from unittest.mock import MagicMock

from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Divider, HBox, Text
from tiny_gui.ui.enums import DividerOrientation


class TestDivider:
    def test_default_horizontal(self):
        d = Divider()
        assert d.orientation == DividerOrientation.HORIZONTAL
        assert d.title == ""
        assert d.variant.value == "solid"

    def test_with_text(self):
        d = Divider(title="分割线")
        assert d.title == "分割线"

    def test_vertical(self):
        d = Divider(orientation="vertical")
        assert d.orientation == DividerOrientation.VERTICAL

    def test_dashed(self):
        d = Divider(variant="dashed")
        assert d.variant.value == "dashed"

    def test_layout_horizontal(self):
        d = Divider()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_vertical(self):
        d = Divider(orientation=DividerOrientation.VERTICAL)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w > 0
        assert h > 0

    def test_direction_setter(self):
        d = Divider()
        d.orientation = "vertical"
        assert d.orientation == DividerOrientation.VERTICAL
        d.orientation = DividerOrientation.HORIZONTAL
        assert d.orientation == DividerOrientation.HORIZONTAL

    def test_enum_string_conversion(self):
        d = Divider(orientation="horizontal")
        assert d.orientation == DividerOrientation.HORIZONTAL
        d2 = Divider(orientation="vertical")
        assert d2.orientation == DividerOrientation.VERTICAL


class TestDividerPreferredSize:
    """测试 Divider 的 get_preferred_size 尺寸计算"""

    def test_horizontal_no_text_height(self):
        """水平无文字：高度 = margin_vertical*2 + line_width"""
        d = Divider()
        pw, ph = d.get_preferred_size()
        margin = d.margin_vertical  # 12px (无文字)
        assert ph == margin * 2 + d.line_width

    def test_horizontal_with_text_height(self):
        """水平有文字：高度 = margin_vertical*2 + title_padding*2 + font_height"""
        d = Divider(title="分割")
        pw, ph = d.get_preferred_size()
        margin = d.margin_vertical  # 8px (有文字)
        font_height = theme_manager.current_theme.font_size_base  # 14px
        title_padding = d.title_padding  # 4px
        assert ph == margin * 2 + title_padding * 2 + font_height

    def test_horizontal_margin_differs_by_text(self):
        """水平分割线：有文字时 margin 更小"""
        d_no_text = Divider()
        d_with_text = Divider(title="分割")
        assert d_with_text.margin_vertical < d_no_text.margin_vertical

    def test_vertical_no_text_width(self):
        """垂直无文字：宽度 = margin_horizontal*2 + line_width"""
        d = Divider(orientation=DividerOrientation.VERTICAL)
        pw, ph = d.get_preferred_size()
        margin = d.margin_horizontal  # 0px (无文字)
        assert pw == margin * 2 + d.line_width
        assert pw == 1  # 0 + 1 + 0

    def test_vertical_no_text_min_height(self):
        """垂直无文字：无界交叉轴退化高度 = line_height_base（可见占位线）"""
        d = Divider(orientation=DividerOrientation.VERTICAL)
        pw, ph = d.get_preferred_size()
        assert ph == theme_manager.current_theme.line_height_base
        assert ph > d.line_width

    def test_vertical_with_text_width(self):
        """垂直有文字：宽度 = margin_horizontal*2 + title_padding*2 + font_size"""
        d = Divider(orientation=DividerOrientation.VERTICAL, title="分割")
        pw, ph = d.get_preferred_size()
        margin = d.margin_horizontal  # 4px (有文字)
        font_size = theme_manager.current_theme.font_size_base  # 14px
        title_padding = d.title_padding  # 4px
        assert pw == margin * 2 + title_padding * 2 + font_size

    def test_vertical_with_text_min_height(self):
        """垂直有文字：min_height = 文字总高 + 上下各一段最小线长"""
        d = Divider(orientation=DividerOrientation.VERTICAL, title="分割")
        pw, ph = d.get_preferred_size()
        title_padding = d.title_padding  # 4px
        char_height = theme_manager.current_theme.font_size_base  # 14px（无测量时回退）
        text_height = title_padding * 2 + len("分割") * char_height
        assert ph == text_height + title_padding * 4  # 上下各留 title_padding*2 的线长
        assert ph > text_height


class TestDividerLayout:
    """测试 Divider 的 layout 行为"""

    def test_horizontal_fills_parent_width(self):
        """水平分割线宽度撑满父容器"""
        d = Divider()
        w, h = d.layout(BoxConstraints(0, 500, 0, 500))
        assert w == 500

    def test_horizontal_height_uses_preferred(self):
        """水平分割线高度使用首选值"""
        d = Divider()
        _, pref_h = d.get_preferred_size()
        w, h = d.layout(BoxConstraints(0, 500, 0, 500))
        assert h == pref_h

    def test_vertical_fills_parent_height_when_finite(self):
        """垂直分割线在有限高度约束下撑满父容器"""
        d = Divider(orientation=DividerOrientation.VERTICAL)
        w, h = d.layout(BoxConstraints(0, 500, 0, 200))
        assert h == 200

    def test_vertical_width_uses_preferred(self):
        """垂直分割线宽度使用首选值"""
        d = Divider(orientation=DividerOrientation.VERTICAL)
        pw, _ = d.get_preferred_size()
        w, h = d.layout(BoxConstraints(0, 500, 0, 200))
        assert w == pw

    def test_vertical_infinite_height_no_text(self):
        """垂直无文字分割线在无限高度约束下返回可见的占位高度"""
        d = Divider(orientation=DividerOrientation.VERTICAL)
        w, h = d.layout(BoxConstraints(0, 500, 0, float("inf")))
        assert w == 1  # margin=0 + line_width=1
        assert h == theme_manager.current_theme.line_height_base
        assert h > d.line_width  # 占位高度必须大于线宽，否则线不可见

    def test_vertical_infinite_height_with_text(self):
        """垂直有文字分割线在无限高度约束下使用文字最小高度"""
        d = Divider(orientation=DividerOrientation.VERTICAL, title="分割")
        _, pref_h = d.get_preferred_size()
        w, h = d.layout(BoxConstraints(0, 500, 0, float("inf")))
        assert h == pref_h

    def test_vertical_with_text_fills_parent_height(self):
        """垂直有文字分割线在有限高度约束下撑满（但不低于文字最小高度）"""
        d = Divider(orientation=DividerOrientation.VERTICAL, title="分割")
        _, pref_h = d.get_preferred_size()
        w, h = d.layout(BoxConstraints(0, 500, 0, 200))
        assert h == 200  # 撑满父容器
        assert h >= pref_h  # 不低于文字最小高度


class TestDividerVerticalVisibility:
    """回归：HBox 处于无界高度链路时垂直分割线必须仍绘制出线条"""

    def test_vertical_no_text_draws_line_in_unbounded_row(self):
        row = HBox(children=[Text(text="左"), Divider(orientation=DividerOrientation.VERTICAL), Text(text="右")])
        row.layout(BoxConstraints(0, 500, 0, float("inf")))

        divider = row._children[1]
        ctx = MagicMock()
        divider.render(ctx)

        assert ctx.draw_rectangle.call_count == 1
        rect = ctx.draw_rectangle.call_args.args[0]
        assert rect.height > divider.line_width

    def test_vertical_with_text_draws_top_and_bottom_lines(self):
        divider = Divider(orientation=DividerOrientation.VERTICAL, title="分割")
        divider.layout(BoxConstraints(0, 500, 0, float("inf")))

        ctx = MagicMock()
        divider.render(ctx)

        assert ctx.draw_rectangle.call_count == 2
        top_rect, bottom_rect = (call.args[0] for call in ctx.draw_rectangle.call_args_list)
        assert top_rect.height > 0
        assert bottom_rect.height > 0


class TestDividerSetBounds:
    """测试 Divider 的 set_bounds_internal 行为"""

    def test_vertical_stretches_to_parent_height(self):
        """垂直分割线在Row中自动撑满父容器高度"""
        row = HBox(
            children=[
                Text(text="左"),
                Divider(orientation=DividerOrientation.VERTICAL),
                Text(text="右"),
            ],
            spacing=4,
            padding=0,
        )
        row_w, row_h = row.layout(BoxConstraints(0, 500, 0, 500))

        divider = row._children[1]
        # 垂直分割线高度应该撑满Row内容区
        assert divider.height == row_h

    def test_horizontal_keeps_own_height(self):
        """水平分割线通过 layout 确定自身高度，set_bounds_internal 直接使用父组件给定值"""
        d = Divider()
        d.layout(BoxConstraints(0, 500, 0, 500))
        original_height = d.height
        d.set_bounds_internal(0, 0, 500, original_height)
        assert d.height == original_height
