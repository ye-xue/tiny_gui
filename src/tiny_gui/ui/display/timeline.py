"""
Timeline 时间线组件
按时间顺序展示事件流
"""

from typing import Optional, Callable, List, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...theme import DesignTokens
from ..enums import ComponentType
from ..core import Component


class TimelineItem:
    """时间线项
    """

    def __init__(self, title: str, content: str = "", timestamp: str = "", type: Union[ComponentType, str] = ComponentType.PRIMARY):
        """
        Args:
            title: 标题
            content: 内容描述
            timestamp: 时间戳文本
            type: 节点颜色类型，可选值为 ComponentType 枚举或字符串（primary/success/warning/danger/info/default）
        """
        self.title = title
        self.content = content
        self.timestamp = timestamp
        self._type = Component.convert_enum(type, ComponentType)

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value):
        self._type = Component.convert_enum(value, ComponentType)


class Timeline(Component):
    """
    时间线组件

    特性：
    - 支持自定义节点颜色/类型
    - 支持时间戳显示
    - 支持标题和内容

    用法：
        Timeline(items=[
            TimelineItem("创建项目", "初始化项目结构", "2024-01-01"),
            TimelineItem("开发功能", "完成核心模块", "2024-01-15", type=ComponentType.SUCCESS),
            TimelineItem("发布上线", "v1.0 正式发布", "2024-02-01", type=ComponentType.DANGER),
        ])
    """

    _TYPE_COLOR_MAP = {
        ComponentType.PRIMARY: DesignTokens.colors.primary,
        ComponentType.SUCCESS: DesignTokens.colors.success,
        ComponentType.WARNING: DesignTokens.colors.warning,
        ComponentType.DANGER: DesignTokens.colors.danger,
        ComponentType.INFO: DesignTokens.colors.info,
        ComponentType.DEFAULT: DesignTokens.colors.text_secondary,
    }

    def __init__(
        self,
        items: List[TimelineItem] = None,
        show_timestamp: bool = True,
        **kwargs
    ):
        """
        Args:
            items: 时间线项列表（TimelineItem 列表）
            show_timestamp: 是否显示时间戳
        """
        super().__init__(**kwargs)

        self.items = items
        self.show_timestamp = show_timestamp

    @property
    def show_timestamp(self) -> bool:
        return self._show_timestamp

    @show_timestamp.setter
    def show_timestamp(self, value: bool):
        self._show_timestamp = value
        self.request_layout()

    @property
    def items(self) -> List[TimelineItem]:
        return self._items

    @items.setter
    def items(self, value: List[TimelineItem]):
        self._items = value or []
        self.request_layout()

    def _get_item_height(self, item: TimelineItem) -> float:
        h = DesignTokens.typography.FONT_SIZE_BASE + 8
        if item.content:
            h += DesignTokens.typography.FONT_SIZE_SM + 4
        if self._show_timestamp and item.timestamp:
            h += DesignTokens.typography.FONT_SIZE_XS + 4
        return max(h, 50)

    def get_preferred_size(self) -> Tuple[float, float]:
        total_h = 0
        for i, item in enumerate(self._items):
            total_h += self._get_item_height(item)
            if i < len(self._items) - 1:
                total_h += 8
        return (300, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        dot_r = 6
        left_margin = 20
        line_x = self.x + left_margin
        y = self.y

        font_title = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=600)
        font_content = Font(size=DesignTokens.typography.FONT_SIZE_SM, weight=400)
        font_time = Font(size=DesignTokens.typography.FONT_SIZE_XS, weight=400)

        primary_rgb = Color.from_hex(DesignTokens.colors.primary).to_rgb()
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        title_rgb = Color.from_hex(DesignTokens.colors.text_primary).to_rgb()
        content_rgb = Color.from_hex(DesignTokens.colors.text_regular).to_rgb()
        time_rgb = Color.from_hex(DesignTokens.colors.text_secondary).to_rgb()

        for i, item in enumerate(self._items):
            item_type = self.convert_enum(item.type, ComponentType)
            dot_color_hex = self._TYPE_COLOR_MAP.get(item_type, DesignTokens.colors.primary)
            dot_rgb = Color.from_hex(dot_color_hex).to_rgb()
            dot_color = Color.from_tuple(dot_rgb)

            dot_rect = Rect(line_x - dot_r, y + 2, dot_r * 2, dot_r * 2)
            context.draw_ellipse(dot_rect, fill_color=dot_color)

            if i < len(self._items) - 1:
                item_h = self._get_item_height(item) + 8
                context.draw_line(line_x, y + dot_r * 2 + 2, line_x, y + item_h,
                                  Color.from_tuple(border_rgb), 2)

            content_x = line_x + dot_r + 12
            content_w = self.width - left_margin - dot_r - 12

            title_rect = Rect(content_x, y, content_w, DesignTokens.typography.FONT_SIZE_BASE)
            context.draw_text(item.title, title_rect, font_title, Color.from_tuple(title_rgb))
            y += DesignTokens.typography.FONT_SIZE_BASE + 4

            if item.content:
                content_rect = Rect(content_x, y, content_w, DesignTokens.typography.FONT_SIZE_SM)
                context.draw_text(item.content, content_rect, font_content, Color.from_tuple(content_rgb))
                y += DesignTokens.typography.FONT_SIZE_SM + 4

            if self._show_timestamp and item.timestamp:
                time_rect = Rect(content_x, y, content_w, DesignTokens.typography.FONT_SIZE_XS)
                context.draw_text(item.timestamp, time_rect, font_time, Color.from_tuple(time_rgb))
                y += DesignTokens.typography.FONT_SIZE_XS + 4

            y += 8

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
