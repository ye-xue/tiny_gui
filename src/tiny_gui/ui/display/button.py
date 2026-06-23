"""
Button 组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Callable, Any, Union
import math
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType
from ...core.logger import logger


class Button(Component):
    """按钮组件 - Element Plus风格（普通按钮）"""

    DEFAULT_HEIGHT = DesignTokens.size.HEIGHT_DEFAULT
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE
    DEFAULT_PADDING_X = DesignTokens.spacing.SPACING_3

    # type → 主题色映射（effective_color 的回退源）
    _TYPE_COLOR_MAP = {
        ComponentType.DEFAULT: DesignTokens.colors.bg_white,
        ComponentType.PRIMARY: DesignTokens.colors.primary,
        ComponentType.SUCCESS: DesignTokens.colors.success,
        ComponentType.WARNING: DesignTokens.colors.warning,
        ComponentType.DANGER: DesignTokens.colors.danger,
        ComponentType.INFO: DesignTokens.colors.info,
    }

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self.request_layout()  # 文本变化需要重新布局（已包含重绘）

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value: ComponentType):
        self._type = self.convert_enum(value, ComponentType)
        self.request_repaint()

    @property
    def padding_x(self) -> Optional[int]:
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value):
        self._padding_x = value
        self.request_layout()

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于默认值）。"""
        if self._padding_x is not None:
            return self._padding_x
        return self.DEFAULT_PADDING_X

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value):
        self._font_size = value
        self.request_layout()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于默认值）。"""
        if self._font_size is not None:
            return self._font_size
        return self.DEFAULT_FONT_SIZE

    @property
    def effective_height(self) -> int:
        """最终生效的按钮高度（用户值优先于默认值，遵循 §17）。"""
        if self._height is not None:
            return self._height
        return self.DEFAULT_HEIGHT

    @property
    def color(self) -> Optional[str]:
        """用户显式指定的主色；None 表示按 type 派生。"""
        return self._color

    @color.setter
    def color(self, value: Optional[str]):
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> str:
        """最终生效的主题色（用户值优先于 type 派生值）。"""
        if self._color is not None:
            return self._color
        return self._TYPE_COLOR_MAP.get(self._type, DesignTokens.colors.primary)

    @property
    def border_radius(self) -> int:
        """用户设置的边框圆角半径（纯 getter，无副作用）。"""
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: int):
        self._border_radius = value
        self.request_repaint()

    @property
    def effective_border_radius(self) -> int:
        """最终生效的边框圆角（round 优先于用户设置的 border_radius，遵循 §17）。"""
        if self.round:
            return self.DEFAULT_HEIGHT // 2
        return self._border_radius

    @property
    def only_text(self) -> bool:
        return self._only_text

    @only_text.setter
    def only_text(self, value: bool):
        self._only_text = value
        self.request_repaint()

    @property
    def round(self) -> bool:
        return self._round

    @round.setter
    def round(self, value: bool):
        self._round = value
        self.request_repaint()

    @property
    def plain(self) -> bool:
        return self._plain

    @plain.setter
    def plain(self, value: bool):
        self._plain = value
        self.request_repaint()

    def __init__(
        self,
        text: str = "Button",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        enabled: bool = True,
        only_text: bool = False,
        round: bool = False,
        plain: bool = False,
        padding_x: int = None,
        font_size: int = None,
        height: int = None,
        border_radius: int = DesignTokens.border_radius.RADIUS_BUTTON,
        color: str = None,
        on_click: Callable = None,
        **kwargs,
    ):
        """
        Args:
            text: 按钮文本
            type: 按钮类型，可选值为 ComponentType 枚举或字符串（default/primary/success/warning/danger/info）
            enabled: 是否启用
            only_text: 是否仅显示文本（无背景和边框）
            round: 是否圆角按钮
            plain: 是否为朴素按钮（浅色背景）
            padding_x: 文字左右内边距（None 使用默认 SPACING_3）
            font_size: 字体大小（None 使用默认 FONT_SIZE_BASE）
            height: 按钮高度（None 使用默认 HEIGHT_DEFAULT，遵循 §17 effective_height）
            border_radius: 边框圆角半径（round=True 时被覆盖为 DEFAULT_HEIGHT//2）
            color: 主色覆盖（None 时按 type 派生）
            on_click: 点击回调函数
        """
        self._pressed = False
        self._hovered = False

        super().__init__(on_click=on_click, **kwargs)

        self.text = text
        self.type = type
        self.enabled = enabled
        self._color = color
        # §17: height 与基类 Component.height（实例属性）冲突，直接赋值私有字段
        self._height = height
        self.padding_x = padding_x
        self.font_size = font_size
        self.border_radius = border_radius
        self.only_text = only_text
        self.round = round
        self.plain = plain

        # 注册鼠标移入事件
        self.on(EventType.MOUSE_ENTER, lambda e: self._handle_mouse_enter(e))
        # 注册鼠标移出事件
        self.on(EventType.MOUSE_LEAVE, lambda e: self._handle_mouse_leave(e))

        # 注册点击视觉反馈
        if self.on_click:
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))

    def _handle_mouse_enter(self, event):
        """处理鼠标移入事件"""
        if self.enabled:
            # ✅ 启用状态：显示手型光标
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()
        else:
            # ✅ 禁用状态：显示禁止光标
            self.set_cursor(CursorType.NO)

    def _handle_mouse_leave(self, event):
        """处理鼠标移出事件"""
        self._hovered = False
        self._pressed = False
        self.set_cursor(CursorType.ARROW)  # 恢复默认箭头光标
        self.request_repaint()

    def _handle_mouse_down(self, event):
        """处理鼠标按下事件"""
        if hasattr(event, "mouse") and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled:
                self._pressed = True
                self.request_repaint()

    def _handle_mouse_up(self, event):
        """处理鼠标释放事件"""
        if hasattr(event, "mouse") and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled and self._pressed:
                # ✅ 点击按钮时清除焦点
                window = self.get_root_window()
                if window is not None:
                    window.focus_manager.clear_focus()

                self._pressed = False
                self.request_repaint()
            elif self._pressed:
                # 鼠标在按钮外释放，也清除 pressed
                self._pressed = False
                self.request_repaint()

    def get_preferred_size(self) -> Tuple[int, int]:
        text_width = self._measure_text_width()
        font_size = self.effective_font_size
        padding_x = self.effective_padding_x

        if self.only_text:
            button_width = text_width
            button_height = font_size + 4
            return (button_width, button_height)

        button_width = text_width + padding_x * 2

        min_width = int(self.DEFAULT_HEIGHT * 1.5)
        button_width = max(button_width, min_width)

        button_height = self.effective_height

        return (button_width, button_height)

    def _measure_text_width(self) -> int:
        """使用平台渲染器直接测量文本宽度，失败时回退到估算"""
        text_str = str(self.text)
        if not text_str:
            return 0

        font_size = self.effective_font_size
        window = self.get_root_window()
        if window and hasattr(window, "renderer") and window.hwnd:
            try:
                font = Font(size=font_size, weight=400)
                measured_width, _ = window.renderer.measure_text(text_str, font)
                return int(measured_width)
            except Exception:
                logger.warning("Button 文本测量失败，回退到估算", exc_info=True)

        chinese_chars = sum(1 for c in text_str if "\u4e00" <= c <= "\u9fff")
        other_chars = len(text_str) - chinese_chars
        return int(chinese_chars * font_size + other_chars * (font_size * 0.6))

    def layout(self, constraints) -> Tuple[int, int]:
        """
        重写布局方法，确保按钮宽度由内容决定，不受父容器过度拉伸

        Args:
            constraints: 父级传递的约束

        Returns:
            (width, height) - 按钮的实际尺寸
        """
        # 获取首选大小（基于内容和最小宽度）
        pref_width, pref_height = self.get_preferred_size()

        # ✅ 关键修复：按钮宽度取首选宽度和约束最小宽度的最大值
        # 但不超过约束最大宽度
        final_width = max(constraints.min_width, min(pref_width, constraints.max_width))
        final_height = max(constraints.min_height, min(pref_height, constraints.max_height))

        self.width = int(final_width)
        self.height = int(final_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        """渲染按钮 - 全部使用逻辑像素，渲染层自动转换"""
        # ✅ §17: 通过 effective_color 统一获取主题色（用户 color 优先于 type 派生）
        color_hex = self.effective_color

        # ✅ 纯文本按钮模式：无边框、无背景，default类型默认黑色文字，悬停时显示info色
        if self.only_text:
            if not self.enabled:
                bg_color = None
                text_color_hex = DesignTokens.colors.text_disabled
                border_color_hex = None
            elif self._pressed:
                # 按下状态：default类型使用info颜色，其他类型使用主题色
                text_color_hex = (
                    DesignTokens.colors.info
                    if self.type == ComponentType.DEFAULT
                    else DesignTokens.colors.get_darker_color(color_hex, 0.7)
                )
                bg_color = None
                border_color_hex = None
            elif self._hovered:
                # 悬停状态：default类型使用info颜色，其他类型使用深色主题色
                text_color_hex = (
                    DesignTokens.colors.info
                    if self.type == ComponentType.DEFAULT
                    else DesignTokens.colors.get_darker_color(color_hex, 0.85)
                )
                bg_color = None
                border_color_hex = None
            else:
                # 正常状态：default类型黑色文字，其他类型主题色
                text_color_hex = DesignTokens.colors.text_regular if self.type == ComponentType.DEFAULT else color_hex
                bg_color = None
                border_color_hex = None
        # ✅ 朴素按钮模式：浅色背景，default类型默认黑色文字，悬停时显示info色
        elif self.plain:
            if not self.enabled:
                bg_color = Color.from_hex(DesignTokens.colors.bg_disabled).to_rgb()
                text_color_hex = DesignTokens.colors.text_disabled
                border_color_hex = DesignTokens.colors.border_disabled
            elif self._pressed:
                # 按下状态：default类型使用info文字，其他类型使用主题色
                bg_color = Color.from_hex(color_hex).to_rgb()
                text_color_hex = DesignTokens.colors.info if self.type == ComponentType.DEFAULT else color_hex
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            elif self._hovered:
                # 悬停状态：default类型使用info文字，其他类型使用白色/主题色
                bg_color = Color.from_hex(color_hex).to_rgb()
                text_color_hex = (
                    DesignTokens.colors.info if self.type == ComponentType.DEFAULT else DesignTokens.colors.white
                )
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            else:
                # 正常状态：default类型黑色文字，其他类型主题色
                base_rgb = Color.from_hex(color_hex).to_rgb()
                # 混合白色和主题色，生成浅色背景（60%白色 + 40%主题色）
                lighter_rgb = tuple(int(c * 0.4 + 255 * 0.6) for c in base_rgb)
                bg_color = lighter_rgb
                text_color_hex = DesignTokens.colors.text_regular if self.type == ComponentType.DEFAULT else color_hex
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
        else:
            # 普通按钮模式：有背景和边框
            if not self.enabled:
                bg_color = Color.from_hex(DesignTokens.colors.bg_disabled).to_rgb()
                text_color_hex = DesignTokens.colors.text_disabled
                border_color_hex = DesignTokens.colors.border_disabled
            elif self._pressed:
                # 按下状态：使用深色版本（通过降低亮度模拟）
                # ✅ 对于 DEFAULT 类型（白色背景），使用变暗的白色
                if self.type == ComponentType.DEFAULT:
                    bg_color = Color.from_hex(
                        DesignTokens.colors.get_darker_color(color_hex, 0.92)
                    ).to_rgb()  # 稍微变暗
                else:
                    bg_color = Color.from_hex(
                        DesignTokens.colors.get_darker_color(color_hex)
                    ).to_rgb()  # 使用设计令牌中的 PRESSED_DARKEN_FACTOR
                text_color_hex = (
                    DesignTokens.colors.white
                    if self.type != ComponentType.DEFAULT
                    else DesignTokens.colors.text_regular
                )
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            elif self._hovered:
                # 悬停状态：使用浅色版本（通过提高亮度模拟）
                # ✅ 对于 DEFAULT 类型（白色背景），使用变暗的白色（因为白色无法更亮）
                if self.type == ComponentType.DEFAULT:
                    bg_color = Color.from_hex(
                        DesignTokens.colors.get_darker_color(color_hex, 0.96)
                    ).to_rgb()  # 轻微变暗，产生浅灰色效果
                else:
                    bg_color = Color.from_hex(
                        DesignTokens.colors.get_lighter_color(color_hex)
                    ).to_rgb()  # 使用设计令牌中的 HOVER_LIGHTEN_FACTOR
                text_color_hex = (
                    DesignTokens.colors.white
                    if self.type != ComponentType.DEFAULT
                    else DesignTokens.colors.text_regular
                )
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            else:
                # 正常状态
                bg_color = Color.from_hex(color_hex).to_rgb()
                text_color_hex = (
                    DesignTokens.colors.white
                    if self.type != ComponentType.DEFAULT
                    else DesignTokens.colors.text_regular
                )
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base

        # 创建矩形和颜色对象
        rect = Rect(self.x, self.y, self.width, self.height)

        # ✅ 绘制按钮背景（仅当有背景色时）
        if bg_color is not None:
            fill_color = Color.from_tuple(bg_color)

            # ✅ 纯文本按钮模式：不绘制边框
            if self.only_text:
                context.draw_rectangle(
                    rect,
                    fill_color=fill_color,
                    border_color=None,  # 无边框
                    border_width=0,  # 边框宽度为0
                    radius=self.effective_border_radius,
                )
            else:
                # 普通按钮：绘制边框
                border_color = Color.from_hex(border_color_hex).to_rgb() if border_color_hex else None
                border = Color.from_tuple(border_color) if border_color else None

                context.draw_rectangle(
                    rect,
                    fill_color=fill_color,
                    border_color=border,
                    border_width=1,
                    radius=self.effective_border_radius,  # ✅ §17: 使用 effective 统一出口
                )
        # else: 纯文本按钮在正常状态下不绘制背景和边框

        # 绘制文本
        text_str = str(self.text)
        font_size = self.effective_font_size
        font = Font(size=font_size, weight=400)
        text_color_obj = Color.from_hex(text_color_hex)

        text_width, text_height = (
            context.measure_text(text_str, font)
            if hasattr(context, "measure_text")
            else (font_size * len(text_str), font_size)
        )

        # ✅ 绘制文本（居中）
        text_x = self.x + (self.width - text_width) // 2
        text_y = self.y + (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, text_color_obj)
