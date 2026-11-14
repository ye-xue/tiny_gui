"""
Divider 组件 - 约束驱动布局（Flutter 风格）

交叉轴尺寸策略：
- Divider 自行根据 layout 约束决定尺寸，不依赖父容器二次 re-layout
- 有限交叉轴约束：垂直分割线撑满可用高度；无限约束：使用首选占位尺寸

间距策略（参考 Ant Design）：
- 水平无文字：margin_vertical 较大（12px），内容仅 line_width
- 水平有文字：margin_vertical 较小（8px），文字本身占据空间，视觉上已提供间隔感
- 垂直无文字：margin_horizontal 较小（4px）
- 垂直有文字：margin_horizontal 较小（4px）
- text_padding：文字与线条之间的间距（类似 Ant Design 的 padding: 0 1em）
"""

from typing import Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.logger import logger
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import DividerOrientation, DividerVariant


class Divider(Component):
    """分割线组件 - Ant Design风格"""

    # ── 声明式属性（reactive_attr）──
    variant = reactive_attr(default=DividerVariant.SOLID, invalidates="repaint", enum=DividerVariant)
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")

    def __init__(
        self,
        title: str = "",
        orientation: Union[DividerOrientation, str] = DividerOrientation.HORIZONTAL,
        variant: Union[DividerVariant, str] = DividerVariant.SOLID,
        line_width: Optional[int] = None,
        margin_vertical: Optional[int] = None,
        margin_horizontal: Optional[int] = None,
        title_padding: Optional[int] = None,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            title: 居中标题文字（空字符串表示无文字）
            orientation: 分割线方向（horizontal/vertical）
            variant: 线型（solid/dashed）
            line_width: 线条宽度（None 使用默认值 1px）
            margin_vertical: 上下间距（None 表示根据是否有标题自动选择）
            margin_horizontal: 左右间距（None 表示根据是否有标题自动选择）
            title_padding: 标题与线条之间的间距（None 使用默认值 4px）
            color: 线条颜色（None 使用主题默认颜色）
        """
        super().__init__(**kwargs)

        self.title = title
        self.orientation = self.convert_enum(orientation, DividerOrientation)
        self.variant = self.convert_enum(variant, DividerVariant)
        self._line_width = line_width
        self._margin_vertical = margin_vertical
        self._margin_horizontal = margin_horizontal
        self._text_padding = title_padding
        self.color = color
        # 布局阶段缓存的文字测量结果（render 只读缓存，不逐帧测量平台）
        self._text_metrics: Optional[Tuple[float, float]] = None

    @property
    def title(self) -> str:
        return self._text

    @title.setter
    def title(self, value: str):
        self._text = value
        self._text_metrics = None
        self.request_layout()

    @property
    def orientation(self) -> DividerOrientation:
        return self._direction

    @orientation.setter
    def orientation(self, value: Union[DividerOrientation, str]):
        self._direction = self.convert_enum(value, DividerOrientation)
        self._text_metrics = None
        self.request_layout()

    @property
    def _is_dashed(self) -> bool:
        return self.variant is DividerVariant.DASHED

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
        if self.title:
            return 8  # 8px - 有文字
        return 12  # 12px - 无文字

    @margin_vertical.setter
    def margin_vertical(self, value: int):
        self._margin_vertical = value
        self.request_layout()

    @property
    def margin_horizontal(self) -> int:
        """左右间距 - 无文字时不加margin，由Row的spacing控制间距；有文字时给文字留空间"""
        if self._margin_horizontal is not None:
            return self._margin_horizontal
        if self.title:
            return 4  # 4px - 有文字时需要给文字留空间
        return 0  # 无文字时不加margin，由Row的spacing控制间距

    @margin_horizontal.setter
    def margin_horizontal(self, value: int):
        self._margin_horizontal = value
        self.request_layout()

    @property
    def title_padding(self) -> int:
        """标题与线条之间的间距（类似 Ant Design 的 padding: 0 1em）"""
        if self._text_padding is not None:
            return self._text_padding
        return 4  # 4px

    @title_padding.setter
    def title_padding(self, value: int):
        self._text_padding = value
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        """分割线首选大小 - 将 margin 和内容尺寸纳入计算"""
        if self._direction == DividerOrientation.HORIZONTAL:
            # 水平分割线：宽度自适应，高度 = margin + 内容 + margin
            margin = self.margin_vertical
            if not self.title:
                content_height = self.line_width
            else:
                font_height = theme_manager.current_theme.font_size_base
                content_height = self.title_padding * 2 + font_height
            height = margin * 2 + content_height
            return (200.0, float(height))
        else:
            # 垂直分割线：宽度 = margin + 内容 + margin
            margin = self.margin_horizontal
            if not self.title:
                content_width = float(self.line_width)
                # 交叉轴无界时退化为此占位高度（antd 垂直分割线约 1em 的语义）
                min_height = float(theme_manager.current_theme.line_height_base)
            else:
                if self._text_metrics is not None:
                    char_width, char_height = self._text_metrics
                else:
                    font_size = float(theme_manager.current_theme.font_size_base)
                    char_width = char_height = font_size
                content_width = float(self.title_padding * 2) + char_width
                text_height = len(self.title) * char_height + self.title_padding * 2
                # 文字上下各留一段最小线长；默认高度恰等于文字总高时线条长度为 0
                min_line_length = float(self.title_padding * 2)
                min_height = text_height + min_line_length * 2
            width = float(margin * 2) + content_width
            return (width, min_height)

    def _measure_text_metrics(self):
        """布局阶段测量文字并缓存；render 只读缓存（无渲染上下文时估算）"""
        font_size = theme_manager.current_theme.font_size_base
        if not self.title:
            self._text_metrics = None
            return

        with self.measure_context() as renderer:
            if renderer:
                try:
                    font = Font(size=font_size, weight=400)
                    if self._direction == DividerOrientation.HORIZONTAL:
                        mw, mh = renderer.measure_text(str(self.title), font)
                    else:
                        mw, mh = renderer.measure_text("字", font)
                    self._text_metrics = (float(mw), float(mh))
                    return
                except Exception:
                    logger.warning("Divider 文字测量失败，回退到估算", exc_info=True)

        if self._direction == DividerOrientation.HORIZONTAL:
            self._text_metrics = (float(estimate_text_width(str(self.title), font_size)), float(font_size))
        else:
            self._text_metrics = (float(font_size), float(font_size))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self._measure_text_metrics()
        pref_w, pref_h = self.get_preferred_size()
        if self._direction == DividerOrientation.HORIZONTAL:
            # 水平分割线：高度用首选值，宽度撑满父容器
            width = constraints.max_width if constraints.max_width != float("inf") else pref_w
            height = pref_h
        else:
            # 垂直分割线：宽度用首选值，高度撑满父容器（有限约束时）
            width = pref_w
            if constraints.max_height != float("inf"):
                # 有限交叉轴：撑满父容器（不超最大约束，不低于首选高度）
                height = max(pref_h, constraints.max_height)
            else:
                # 无界交叉轴（如 HBox 处于无界高度链路）：使用首选占位高度
                height = pref_h
        # 出口统一 clamp 到约束范围（layout 返回值必须落在父约束内）
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        """渲染分割线"""
        # antd Divider 使用 colorSplit (即 border) 级颜色
        line_color = self.color if self.color is not None else theme_manager.current_theme.border

        if self._direction == DividerOrientation.HORIZONTAL:
            self._render_horizontal(context, line_color)
        else:
            self._render_vertical(context, line_color)

    def _render_horizontal(self, context: IGraphicsContext, line_color: Color):
        """渲染水平分割线

        布局结构（从上到下，均使用局部坐标，原点为组件左上角）：
        margin_vertical | content | margin_vertical

        无文字时 content = line_width，线条居中
        有文字时 content = text_padding + font_height + text_padding，文字居中，两侧画线
        """
        margin = self.margin_vertical
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        content_y = margin
        content_height = self.height - margin * 2
        center_y = content_y + content_height // 2

        if not self.title:
            # 无文字：在内容区域中心画线
            if self._is_dashed:
                self._draw_dashed_line(
                    context,
                    0,
                    int(center_y),
                    int(self.width),
                    int(center_y),
                    line_color,
                    self.line_width,
                )
            else:
                rect = Rect(0, int(center_y - self.line_width // 2), int(self.width), self.line_width)
                context.draw_rectangle(rect, fill_color=line_color)
        else:
            # 有文字：文字居中，两侧画线（尺寸来自布局缓存，render 不测量）
            font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
            if self._text_metrics is not None:
                text_width, text_height = self._text_metrics
            else:
                text_width = float(estimate_text_width(str(self.title), theme_manager.current_theme.font_size_base))
                text_height = float(theme_manager.current_theme.font_size_base)

            text_gap = self.title_padding
            total_text_width = text_width + text_gap * 2

            left_width = (self.width - total_text_width) / 2
            right_width = left_width

            # 绘制左侧线条
            if left_width > 0:
                if self._is_dashed:
                    self._draw_dashed_line(
                        context,
                        0,
                        int(center_y),
                        int(left_width),
                        int(center_y),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(0, int(center_y - self.line_width // 2), int(left_width), self.line_width)
                    context.draw_rectangle(rect, fill_color=line_color)

            # 绘制文字
            text_color = theme_manager.current_theme.text

            text_x = int(left_width + text_gap)
            text_y = int(center_y - text_height // 2)
            text_rect = Rect(text_x, text_y, int(text_width), int(text_height))
            context.draw_text(str(self.title), text_rect, font, text_color)

            # 绘制右侧线条
            if right_width > 0:
                right_x = left_width + total_text_width
                if self._is_dashed:
                    self._draw_dashed_line(
                        context,
                        int(right_x),
                        int(center_y),
                        int(self.width),
                        int(center_y),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(int(right_x), int(center_y - self.line_width // 2), int(right_width), self.line_width)
                    context.draw_rectangle(rect, fill_color=line_color)

    def _render_vertical(self, context: IGraphicsContext, line_color: Color):
        """渲染垂直分割线

        布局结构（从左到右，均使用局部坐标，原点为组件左上角）：
        margin_horizontal | content | margin_horizontal

        无文字时 content = line_width，线条居中
        有文字时 content = text_padding + char_width + text_padding，文字竖直居中，上下画线
        """
        margin = self.margin_horizontal
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        content_x = margin
        content_width = self.width - margin * 2
        center_x = content_x + content_width // 2

        if not self.title:
            # 无文字：在内容区域中心画线
            if self._is_dashed:
                self._draw_dashed_line(
                    context,
                    int(center_x),
                    0,
                    int(center_x),
                    int(self.height),
                    line_color,
                    self.line_width,
                )
            else:
                rect = Rect(int(center_x - self.line_width // 2), 0, self.line_width, int(self.height))
                context.draw_rectangle(rect, fill_color=line_color)
        else:
            # 有文字：文字竖直排列居中，上下画线（尺寸来自布局缓存，render 不测量）
            font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
            if self._text_metrics is not None:
                char_width, char_height = self._text_metrics
            else:
                char_width = float(theme_manager.current_theme.font_size_base)
                char_height = float(theme_manager.current_theme.font_size_base)

            text_gap = self.title_padding
            total_text_height = len(self.title) * char_height + text_gap * 2

            top_height = (self.height - total_text_height) / 2
            bottom_height = top_height

            # 绘制上方线条
            if top_height > 0:
                if self._is_dashed:
                    self._draw_dashed_line(
                        context,
                        int(center_x),
                        0,
                        int(center_x),
                        int(top_height),
                        line_color,
                        self.line_width,
                    )
                else:
                    rect = Rect(int(center_x - self.line_width // 2), 0, self.line_width, int(top_height))
                    context.draw_rectangle(rect, fill_color=line_color)

            # 绘制竖直排列的文字
            text_color = theme_manager.current_theme.text

            text_start_y = int(top_height + text_gap)
            for i, ch in enumerate(self.title):
                ch_x = int(center_x - char_width // 2)
                ch_y = int(text_start_y + i * char_height)
                text_rect = Rect(ch_x, ch_y, int(char_width), int(char_height))
                context.draw_text(str(ch), text_rect, font, text_color)

            # 绘制下方线条
            if bottom_height > 0:
                bottom_y = top_height + total_text_height
                if self._is_dashed:
                    self._draw_dashed_line(
                        context,
                        int(center_x),
                        int(bottom_y),
                        int(center_x),
                        int(self.height),
                        line_color,
                        self.line_width,
                    )
                else:
                    bottom_end_y = int(self.height)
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
