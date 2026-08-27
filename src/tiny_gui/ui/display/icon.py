"""
Icon 图标组件
支持文本图标（emoji/unicode）和 SVG 图标（通过 Svg 子组件）
"""

from typing import List, Optional, Tuple

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from .svg import Svg


class Icon(Component):
    """
    图标组件

    特性：
    - 支持文本图标（emoji / unicode 字符）
    - 支持 SVG 图标（通过 Svg 子组件或 svg 参数快捷方式）
    - 支持自定义颜色和大小
    - SVG 渲染委托给 Svg 子组件

    用法：
        # 文本图标
        Icon(text="🏠", size=24, color="#333333")

        # SVG 图标（快捷方式，自动创建 Svg 子组件）
        Icon(svg='<svg viewBox="64 64 896 896"><path d="M946.5..."/></svg>', size=24, color="#333333")

        # SVG 图标（通过子组件，更灵活）
        Icon(size=24, color="#333333", children=[
            Svg(svg='<svg viewBox="64 64 896 896"><path d="M946.5..."/></svg>')
        ])

        # 通过图标库按类名导入
        from tiny_gui.ui.display.icons import Home
        icon = Home(size=24, color="#333333")
    """

    def __init__(
        self,
        text: str = "",
        svg: str = "",
        size: float = 16,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            text: 文本图标内容（emoji/unicode 字符，与 svg 二选一）
            svg: SVG 内容字符串（快捷方式，自动创建 Svg 子组件）
            size: 图标大小
            color: 图标颜色（None 时使用主题 text，对齐 antd colorText）
        """
        # color/text setter 通过 _get_svg_widget 访问 self._svg_widget，必须前置初始化
        self._svg_widget: Optional[Svg] = None
        # color setter 有相等性守卫，需前置初始化默认值
        self._color = None

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._pressed = False

        # property 参数走 setter
        self.text = text
        self.icon_size = size
        self.color = color

        # svg 参数快捷方式：自动创建 Svg 子组件
        if svg:
            self._svg_widget = Svg(svg=svg, color=color)
            self.add_child(self._svg_widget)
        else:
            self._svg_widget = None

        if self.on_click:
            self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
            self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    # ==================== 内部辅助 ====================

    def _get_svg_widget(self) -> Optional[Svg]:
        """获取关联的 Svg 子组件"""
        if self._svg_widget is not None:
            return self._svg_widget
        for child in self._children:
            if isinstance(child, Svg):
                return child
        return None
    # ==================== 事件处理 ====================

    def _handle_mouse_enter(self, event):
        self.set_cursor(CursorType.HAND)
        self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._pressed = False
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if hasattr(event, "mouse") and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y):
                self._pressed = True
                self.request_repaint()

    def _handle_mouse_up(self, event):
        if hasattr(event, "mouse") and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y) and self._pressed:
                self._pressed = False
                self.request_repaint()
            elif self._pressed:
                self._pressed = False
                self.request_repaint()

    # ==================== 属性 ====================

    @property
    def text(self) -> str:
        return str(self._text)

    @text.setter
    def text(self, value):
        if getattr(self, "_text", None) != value:
            self._text = value
            if value and len(value) > 2:
                logger.warning(
                    f"Icon: text='{value}' 包含多个字符，建议使用单字符 emoji 或 SVG 图标。"
                    f"多文字图标会自动缩小字体以适配边界，但显示效果可能不佳。"
                )
            self.request_repaint()

    @property
    def svg(self) -> str:
        w = self._get_svg_widget()
        return w.svg if w else ""
    @svg.setter
    def svg(self, value):
        w = self._get_svg_widget()
        if w:
            w.svg = value
        elif value:
            self._svg_widget = Svg(svg=value, color=self._color)
            self.add_child(self._svg_widget)
        self.request_repaint()

    @property
    def icon_size(self) -> float:
        return self._icon_size

    @icon_size.setter
    def icon_size(self, value: float):
        if getattr(self, "_icon_size", None) != value:
            self._icon_size = value
            self.request_layout()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value):
        new_color = value
        if getattr(self, "_color", None) != new_color:
            self._color = new_color
            w = self._get_svg_widget()
            if w:
                w.color = new_color
            self.request_repaint()

    _color: Optional[Color]

    @property
    def effective_color(self) -> Color:
        """最终生效的颜色（未指定时使用主题 text，对齐 antd colorText）。"""
        if self._color is not None:
            return self._color
        return theme_manager.current_theme.text

    # ==================== SVG 委托属性 ====================

    @property
    def paths(self) -> List[str]:
        w = self._get_svg_widget()
        return w.paths if w else []

    @property
    def view_box_x(self) -> float:
        w = self._get_svg_widget()
        return w.view_box_x if w else 0.0

    @property
    def view_box_y(self) -> float:
        w = self._get_svg_widget()
        return w.view_box_y if w else 0.0

    @property
    def view_box_size(self) -> float:
        """SVG 视口尺寸（取宽高的最大值，用于等比缩放计算）"""
        w = self._get_svg_widget()
        if w is None:
            return Svg.DEFAULT_VIEW_BOX
        return max(w.view_box_width, w.view_box_height)

    @property
    def _stroke_width(self):
        w = self._get_svg_widget()
        return w._stroke_width if w else None

    @property
    def _stroke_linecap(self):
        w = self._get_svg_widget()
        return w._stroke_linecap if w else "round"

    @property
    def _stroke_linejoin(self):
        w = self._get_svg_widget()
        return w._stroke_linejoin if w else "round"

    # ==================== 布局与渲染 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        return (self._icon_size, self._icon_size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = max(constraints.min_width, min(self._icon_size, constraints.max_width))
        self.height = max(constraints.min_height, min(self._icon_size, constraints.max_height))

        # 布局 Svg 子组件
        for child in self._children:
            if isinstance(child, Svg):
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=self.width,
                    min_height=0,
                    max_height=self.height,
                )
                child.layout(child_constraints)
                # ✅ §19 子组件布局完整性：必须用 set_bounds_internal 设置完整
                # 位置和尺寸（含居中偏移），由 update_absolute_position() 计算绝对坐标。
                offset_x = (self.width - child.width) / 2
                offset_y = (self.height - child.height) / 2
                child.set_bounds_internal(offset_x, offset_y, child.width, child.height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._text:
            self._render_text_icon(context, self.effective_color)
        else:
            # 渲染 Svg 子组件
            for child in self._children:
                if isinstance(child, Svg):
                    child.paint(context)

    def _render_text_icon(self, context: IGraphicsContext, color: Color):
        font_size = int(self._icon_size)
        font = Font(size=font_size, weight=400)

        # 测量文本宽度，自动缩小字体以适配图标边界
        text_w, text_h = context.measure_text(self._text, font)
        if text_w > self.width and text_w > 0:
            font_size = max(6, int(font_size * self.width / text_w))
            font = Font(size=font_size, weight=400)

        # 垂直居中（局部坐标：原点即组件左上角）
        actual_h = font_size
        y_offset = (self.height - actual_h) / 2
        rect = Rect(0, y_offset, self.width, actual_h)
        context.draw_text(self._text, rect, font, color)

    # ==================== 兼容方法（委托给 Svg）====================

    def _preparse_paths(self) -> List[List[Tuple]]:
        w = self._get_svg_widget()
        return w._preparse_paths() if w else []

    def _cache_id(self) -> tuple:
        w = self._get_svg_widget()
        if w:
            return ("bmp", hash(w.svg), self._icon_size, self.effective_color)
        return ("bmp", 0, self._icon_size, self.effective_color)

    @staticmethod
    def _tokenize(data: str) -> List[str]:
        return Svg._tokenize(data)

    # ==================== 命中测试 ====================

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._visible:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
