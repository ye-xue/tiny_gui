"""
Timeline 时间线组件
按时间顺序展示事件流
"""

from typing import List, Optional, Tuple, Union

from ...core import Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentType


class TimelineItem:
    """时间线项"""

    def __init__(
        self,
        title: str,
        content: str = "",
        timestamp: str = "",
        type: Union[ComponentType, str] = ComponentType.PRIMARY,
    ):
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

    def _get_type_color(self, item_type: ComponentType):
        """按类型从当前主题动态解析节点颜色（主题切换安全）。"""
        color_map = {
            ComponentType.PRIMARY: theme_manager.current_theme.primary,
            ComponentType.SUCCESS: theme_manager.current_theme.success,
            ComponentType.WARNING: theme_manager.current_theme.warning,
            ComponentType.DANGER: theme_manager.current_theme.error,
            ComponentType.INFO: theme_manager.current_theme.info,
            ComponentType.DEFAULT: theme_manager.current_theme.primary,
        }
        return color_map.get(item_type, theme_manager.current_theme.primary)

    def __init__(self, items: Optional[List[TimelineItem]] = None, show_timestamp: bool = True, **kwargs):
        """
        Args:
            items: 时间线项列表（TimelineItem 列表）
            show_timestamp: 是否显示时间戳
        """
        super().__init__(**kwargs)

        self.items = items or []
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
        h = theme_manager.current_theme.font_size_base + 8
        if item.content:
            h += theme_manager.current_theme.font_size_sm + 4
        if self._show_timestamp and item.timestamp:
            h += theme_manager.current_theme.font_size_xs + 4
        return max(h, 50)

    def get_preferred_size(self) -> Tuple[float, float]:
        total_h = 0.0
        for i, item in enumerate(self._items):
            total_h += self._get_item_height(item)
            if i < len(self._items) - 1:
                total_h += 8
        return (300.0, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        dot_r = 6
        left_margin = 20
        # 局部坐标：line_x 即 left_margin，y 起始为 0
        line_x = left_margin
        y = 0

        font_title = Font(size=theme_manager.current_theme.font_size_base, weight=600)
        font_content = Font(size=theme_manager.current_theme.font_size_sm, weight=400)
        font_time = Font(size=theme_manager.current_theme.font_size_xs, weight=400)

        # ✅ theme_manager.current_theme.X 现在直接返回 Color 实例，无需 to_rgb/from_tuple 往返
        border_color = theme_manager.current_theme.border_secondary
        title_color = theme_manager.current_theme.text
        content_color = theme_manager.current_theme.text_secondary
        time_color = theme_manager.current_theme.text_tertiary

        for i, item in enumerate(self._items):
            item_type = self.convert_enum(item.type, ComponentType)
            # 动态解析节点颜色（当前主题）
            dot_color = self._get_type_color(item_type)

            dot_rect = Rect(line_x - dot_r, y + 2, dot_r * 2, dot_r * 2)
            context.draw_ellipse(dot_rect, fill_color=dot_color)

            if i < len(self._items) - 1:
                item_h = self._get_item_height(item) + 8
                context.draw_line(line_x, y + dot_r * 2 + 2, line_x, y + item_h, border_color, 2)

            content_x = line_x + dot_r + 12
            content_w = self.width - left_margin - dot_r - 12

            title_rect = Rect(content_x, y, content_w, theme_manager.current_theme.font_size_base)
            context.draw_text(item.title, title_rect, font_title, title_color)
            y += theme_manager.current_theme.font_size_base + 4

            if item.content:
                content_rect = Rect(content_x, y, content_w, theme_manager.current_theme.font_size_sm)
                context.draw_text(item.content, content_rect, font_content, content_color)
                y += theme_manager.current_theme.font_size_sm + 4

            if self._show_timestamp and item.timestamp:
                time_rect = Rect(content_x, y, content_w, theme_manager.current_theme.font_size_xs)
                context.draw_text(item.timestamp, time_rect, font_time, time_color)
                y += theme_manager.current_theme.font_size_xs + 4

            y += 8

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
