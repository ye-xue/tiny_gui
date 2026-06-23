"""
Divider 组件 - 两阶段约束驱动布局（Flutter 风格）

交叉轴尺寸策略：
- 父容器（Row/Column）测量所有子组件后，用 tight 交叉轴约束 re-layout
- Divider 在 layout() 中直接根据约束填充交叉轴，无需 set_bounds_internal 覆盖

间距策略（参考 Ant Design）：
- 水平无文字：margin_vertical 较大（12px），内容仅 line_width
- 水平有文字：margin_vertical 较小（8px），文字本身占据空间，视觉上已提供间隔感
- 垂直无文字：margin_horizontal 较小（4px）
- 垂直有文字：margin_horizontal 较小（4px）
- text_padding：文字与线条之间的间距（类似 Ant Design 的 padding: 0 1em）
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ..enums import DividerDirection


class Divider(Component):
    """分割线组件 - Ant Design风格"""

    def __init__(
        self,
        text: str = "",
        direction: Union[DividerDirection, str] = DividerDirection.HORIZONTAL,
        dashed: bool = False,
        line_width: int = None,
        margin_vertical: int = None,
        margin_horizontal: int = None,
        text_padding: int = None,
        line_color: str = None,
        **kwargs,
    ):
        """
        Args:
            text: 分割线文字（空字符串表示无文字）
            direction: 分割线方向，可选值为 DividerDirection 枚举或字符串（horizontal/vertical）
            dashed: 是否为虚线
            line_width: 线条宽度（None 使用默认值 1px）
            margin_vertical: 上下间距（None 表示根据是否有文字自动选择）
            margin_horizontal: 左右间距（None 表示根据是否有文字自动选择）
            text_padding: 文字与线条之间的间距（None 使用默认值 4px）
            line_color: 自定义线条颜色（None 使用主题默认颜色）
        """
        super().__init__(**kwargs)

        self.text = text
        self.dashed = dashed
        self.direction = direction
        self.line_width = line_width
        self.margin_vertical = margin_vertical
        self.margin_horizontal = margin_horizontal
        self.text_padding = text_padding
        self.custom_line_color = line_color

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.request_layout()

    @property
    def dashed(self) -> bool:
        return self._dashed

    @dashed.setter
    def dashed(self, value: bool):
        self._dashed = value
        self.request_repaint()

    @property
    def direction(self) -> DividerDirection:
        return self._direction

    @direction.setter
    def direction(self, value: Union[DividerDirection, str]):
        self._direction = self.convert_enum(value, DividerDirection)
        self.request_layout()

    @property
    def line_width(self) -> int:
        if self._line_width is not None:
            return self._line_width
        return 1

    @line_width.setter
    def line_width(self, value: int):
        self._line_width = value
        self.request_repaint()

    @property
    def margin_vertical(self) -> int:
        """上下间距 - 有文字时更小，因为文字本身占据空间提供视觉间隔"""
        if self._margin_vertical is not None:
            return self._margin_vertical
        if self.text:
            return DesignTokens.spacing.SPACING_2  # 8px - 有文字
        return DesignTokens.spacing.SPACING_3  # 12px - 无文字

    @margin_vertical.setter
    def margin_vertical(self, value: int):
        self._margin_vertical = value
        self.request_layout()

    @property
    def margin_horizontal(self) -> int:
        """左右间距 - 无文字时不加margin，由Row的spacing控制间距；有文字时给文字留空间"""
        if self._margin_horizontal is not None:
            return self._margin_horizontal
        if self.text:
            return DesignTokens.spacing.SPACING_1  # 4px - 有文字时需要给文字留空间
        return 0  # 无文字时不加margin，由Row的spacing控制间距

    @margin_horizontal.setter
    def margin_horizontal(self, value: int):
        self._margin_horizontal = value
        self.request_layout()

    @property
    def text_padding(self) -> int:
        """文字与线条之间的间距（类似 Ant Design 的 padding: 0 1em）"""
        if self._text_padding is not None:
            return self._text_padding
        return DesignTokens.spacing.SPACING_1  # 4px

    @text_padding.setter
    def text_padding(self, value: int):
        self._text_padding = value
        self.request_layout()

    @property
    def custom_line_color(self) -> Optional[str]:
        return self._custom_line_color

    @custom_line_color.setter
    def custom_line_color(self, value: Optional[str]):
        self._custom_line_color = value
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[int, int]:
        """分割线首选大小 - 将 margin 和内容尺寸纳入计算"""
        if self._direction == DividerDirection.HORIZONTAL:
            # 水平分割线：宽度自适应，高度 = margin + 内容 + margin
            margin = self.margin_vertical
            if not self.text:
                content_height = self.line_width
            else:
                font_height = DesignTokens.typography.FONT_SIZE_XS
                content_height = self.text_padding * 2 + font_height
            height = margin * 2 + content_height
            return (200, height)
        else:
            # 垂直分割线：宽度 = margin + 内容 + margin，高度由父容器约束决定
            margin = self.margin_horizontal
            if not self.text:
                content_width = self.line_width
                min_height = 0  # 无文字时高度完全由父容器决定
            else:
                font_size = DesignTokens.typography.FONT_SIZE_XS
                content_width = self.text_padding * 2 + font_size
                # 有文字时计算最小高度：上下padding + 文字竖排高度
                char_height = font_size  # 近似字符高度
                min_height = self.text_padding * 2 + len(self.text) * char_height
            width = margin * 2 + content_width
            return (width, min_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        if self._direction == DividerDirection.HORIZONTAL:
            # 水平分割线：高度用首选值，宽度撑满父容器
            self.width = constraints.max_width if constraints.max_width != float("inf") else pref_w
            self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        else:
            # 垂直分割线：宽度用首选值
            self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
            if constraints.max_height != float("inf"):
                # 有有限高度约束：撑满父容器（但不低于文字所需最小高度）
                self.height = max(pref_h, constraints.max_height)
            elif pref_h > 0:
                # 无限高度约束但有文字：使用文字所需最小高度
                self.height = pref_h
            else:
                self.height = 1
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        """渲染分割线"""
        if self.custom_line_color:
            line_color_rgb = Color.from_hex(self.custom_line_color).to_rgb()
        else:
            line_color_rgb = Color.from_hex(DesignTokens.colors.border_base).to_rgb()
        line_color = Color.from_tuple(line_color_rgb)

        if self._direction == DividerDirection.HORIZONTAL:
            self._render_horizontal(context, line_color)
        else:
            self._render_vertical(context, line_color)

    def _render_horizontal(self, context: IGraphicsContext, line_color: Color):
        """渲染水平分割线

        布局结构（从上到下）：
        margin_vertical | content | margin_vertical

        无文字时 content = line_width，线条居中
        有文字时 content = text_padding + font_height + text_padding，文字居中，两侧画线
        """
        margin = self.margin_vertical
        content_y = self.y + margin
        content_height = self.height - margin * 2
        center_y = content_y + content_height // 2

        if not self.text:
            # 无文字：在内容区域中心画线
            if self.dashed:
                self._draw_dashed_line(
                    context,
                    int(self.x),
                    int(center_y),
                    int(self.x + self.width),
                    int(center_y),
                    line_color,
                    self.line_width,
                )
            else:
                rect = Rect(int(self.x), int(center_y - self.line_width // 2), int(self.width), self.line_width)
                context.draw_rectangle(rect, fill_color=line_color)
        else:
            # 有文字：文字居中，两侧画线
            font = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)
            text_width, text_height = context.measure_text(str(self.text), font)

            text_gap = self.text_padding
            total_text_width = text_width + text_gap * 2

            left_width = (self.width - total_text_width) / 2
            right_width = left_width

            # 绘制左侧线条
            if left_width > 0:
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(self.x),
                        int(center_y),
                        int(self.x + left_width),
                        int(center_y),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(int(self.x), int(center_y - self.line_width // 2), int(left_width), self.line_width)
                    context.draw_rectangle(rect, fill_color=line_color)

            # 绘制文字
            text_color_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
            text_color = Color.from_tuple(text_color_rgb)

            text_x = int(self.x + left_width + text_gap)
            text_y = int(center_y - text_height // 2)
            text_rect = Rect(text_x, text_y, int(text_width), int(text_height))
            context.draw_text(str(self.text), text_rect, font, text_color)

            # 绘制右侧线条
            if right_width > 0:
                right_x = self.x + left_width + total_text_width
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(right_x),
                        int(center_y),
                        int(self.x + self.width),
                        int(center_y),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(int(right_x), int(center_y - self.line_width // 2), int(right_width), self.line_width)
                    context.draw_rectangle(rect, fill_color=line_color)

    def _render_vertical(self, context: IGraphicsContext, line_color: Color):
        """渲染垂直分割线

        布局结构（从左到右）：
        margin_horizontal | content | margin_horizontal

        无文字时 content = line_width，线条居中
        有文字时 content = text_padding + char_width + text_padding，文字竖直居中，上下画线
        """
        margin = self.margin_horizontal
        content_x = self.x + margin
        content_width = self.width - margin * 2
        center_x = content_x + content_width // 2

        if not self.text:
            # 无文字：在内容区域中心画线
            if self.dashed:
                self._draw_dashed_line(
                    context,
                    int(center_x),
                    int(self.y),
                    int(center_x),
                    int(self.y + self.height),
                    line_color,
                    self.line_width,
                )
            else:
                rect = Rect(int(center_x - self.line_width // 2), int(self.y), self.line_width, int(self.height))
                context.draw_rectangle(rect, fill_color=line_color)
        else:
            # 有文字：文字竖直排列居中，上下画线
            font = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)
            char_width, char_height = context.measure_text("字", font)

            text_gap = self.text_padding
            total_text_height = len(self.text) * char_height + text_gap * 2

            top_height = (self.height - total_text_height) / 2
            bottom_height = top_height

            # 绘制上方线条
            if top_height > 0:
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(center_x),
                        int(self.y),
                        int(center_x),
                        int(self.y + top_height),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(int(center_x - self.line_width // 2), int(self.y), self.line_width, int(top_height))
                    context.draw_rectangle(rect, fill_color=line_color)

            # 绘制竖直排列的文字
            text_color_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
            text_color = Color.from_tuple(text_color_rgb)

            text_start_y = int(self.y + top_height + text_gap)
            for i, ch in enumerate(self.text):
                ch_x = int(center_x - char_width // 2)
                ch_y = int(text_start_y + i * char_height)
                text_rect = Rect(ch_x, ch_y, int(char_width), int(char_height))
                context.draw_text(str(ch), text_rect, font, text_color)

            # 绘制下方线条
            if bottom_height > 0:
                bottom_y = self.y + top_height + total_text_height
                if self.dashed:
                    self._draw_dashed_line(
                        context,
                        int(center_x),
                        int(bottom_y),
                        int(center_x),
                        int(self.y + self.height),
                        line_color,
                        self.line_width,
                    )
                else:
                    bottom_end_y = int(self.y + self.height)
                    rect = Rect(
                        int(center_x - self.line_width // 2),
                        int(bottom_y),
                        self.line_width,
                        bottom_end_y - int(bottom_y),
                    )
                    context.draw_rectangle(rect, fill_color=line_color)

    def _draw_dashed_line(
        self, context: IGraphicsContext, x1: int, y1: int, x2: int, y2: int, color: Color, width: int
    ):
        """绘制虚线"""
        dash_length = 5
        gap_length = 3

        if x1 == x2:
            # 垂直线
            length = abs(y2 - y1)
            steps = int(length / (dash_length + gap_length))
            for i in range(steps):
                start = y1 + i * (dash_length + gap_length)
                end = min(start + dash_length, y2)
                if start < y2:
                    rect = Rect(x1 - width // 2, start, width, end - start)
                    context.draw_rectangle(rect, fill_color=color)
        else:
            # 水平线
            length = abs(x2 - x1)
            steps = int(length / (dash_length + gap_length))
            for i in range(steps):
                start = x1 + i * (dash_length + gap_length)
                end = min(start + dash_length, x2)
                if start < x2:
                    rect = Rect(start, y1 - width // 2, end - start, width)
                    context.draw_rectangle(rect, fill_color=color)
