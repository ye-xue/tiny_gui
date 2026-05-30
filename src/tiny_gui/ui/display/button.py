"""
Button 组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Callable, Any, Union
import math
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import ComponentType, ComponentSize


class Button(Component):
    """按钮组件 - Element Plus风格（普通按钮）"""

    _SIZE_CONFIG = {
        ComponentSize.SMALL: {
            'height': DesignTokens.size.HEIGHT_SMALL,
            'font_size': DesignTokens.typography.FONT_SIZE_SM,
            'padding_x': DesignTokens.spacing.SPACING_2
        },
        ComponentSize.DEFAULT: {
            'height': DesignTokens.size.HEIGHT_DEFAULT,
            'font_size': DesignTokens.typography.FONT_SIZE_BASE,
            'padding_x': DesignTokens.spacing.SPACING_3
        },
        ComponentSize.LARGE: {
            'height': DesignTokens.size.HEIGHT_LARGE,
            'font_size': DesignTokens.typography.FONT_SIZE_MD,
            'padding_x': DesignTokens.spacing.SPACING_4
        }
    }

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value: ComponentType):
        self._type = self.convert_enum(value, ComponentType)

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: ComponentSize):
        self._size = self.convert_enum(value, ComponentSize)

    @property
    def effective_height(self) -> int:
        if self._height is not None:
            return self._height
        return self._SIZE_CONFIG[self._size]['height']

    @property
    def height(self) -> Optional[int]:
        return self._height

    @height.setter
    def height(self, value):
        self._height = value

    @property
    def effective_padding_x(self) -> int:
        if self._padding_x is not None:
            return self._padding_x
        return self._SIZE_CONFIG[self._size]['padding_x']

    @property
    def padding_x(self) -> Optional[int]:
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value):
        self._padding_x = value

    @property
    def effective_font_size(self) -> int:
        if self._font_size is not None:
            return self._font_size
        return self._SIZE_CONFIG[self._size]['font_size']

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value):
        self._font_size = value

    @property
    def border_radius(self) -> int:
        if self.round:
            self._border_radius = self.effective_height // 2

        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: int):
        self._border_radius = value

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
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        enabled: bool = True,
        only_text: bool = False,
        round: bool = False,
        plain: bool = False,
        height: int = None,
        padding_x: int = None,
        font_size: int = None,
        border_radius: int = DesignTokens.border_radius.RADIUS_BUTTON,
        on_click: Callable = None,
        **kwargs
    ):
        self._pressed = False
        self._hovered = False

        super().__init__(on_click=on_click, **kwargs)

        self.text = text
        self.type = type
        self.size = size
        self.enabled = enabled
        self.height = height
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

        # ✅ 注册点击事件 - 支持基类的 on_click 属性
        if self.on_click:
            self._click_callback = self.on_click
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
        if hasattr(event, 'mouse') and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled:
                self._pressed = True
                self.request_repaint()

    def _handle_mouse_up(self, event):
        """处理鼠标释放事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled and self._pressed:
                # ✅ 点击按钮时清除焦点
                window = self.get_root_window()
                if window and hasattr(window, 'focus_manager'):
                    window.focus_manager.clear_focus()

                # 执行回调
                if hasattr(self, '_click_callback'):
                    try:
                        self._click_callback()
                    except Exception as e:
                        print(f"Callback error: {e}")
                        import traceback
                        traceback.print_exc()
                # 清除 pressed 状态
                self._pressed = False
                self.request_repaint()
            elif self._pressed:
                # 鼠标在按钮外释放，也清除 pressed
                self._pressed = False
                self.request_repaint()

    def get_preferred_size(self) -> Tuple[int, int]:
        """按钮首选大小（逻辑像素）"""
        text_width = self._measure_text_width()

        button_width = text_width + self.effective_padding_x * 2

        min_width = int(self.effective_height * 1.5)
        button_width = max(button_width, min_width)

        button_height = self.effective_height

        return (button_width, button_height)

    def _measure_text_width(self) -> int:
        """使用平台渲染器直接测量文本宽度，失败时回退到估算"""
        text_str = str(self.text)
        if not text_str:
            return 0

        window = self.get_root_window()
        if window and hasattr(window, 'renderer') and window.hwnd:
            try:
                font = Font(size=self.effective_font_size, weight=400)
                measured_width, _ = window.renderer.measure_text(text_str, font)
                return int(measured_width)
            except Exception:
                pass

        chinese_chars = sum(1 for c in text_str if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text_str) - chinese_chars
        return int(chinese_chars * self.effective_font_size + other_chars * (self.effective_font_size * 0.6))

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
        final_width = max(constraints.min_width, min(
            pref_width, constraints.max_width))
        final_height = max(constraints.min_height, min(
            pref_height, constraints.max_height))

        # ✅ 保持基础高度，不被布局覆盖（对圆形按钮很重要）
        if not hasattr(self, '_base_height'):
            self._base_height = self.effective_height

        # 设置实际位置和大小
        self.width = int(final_width)
        self.height = int(final_height)

        return (self.width, self.height)

    def set_bounds_internal(self, x: int, y: int, width: int, height: int):
        """
        重写内部设置方法，防止父容器过度拉伸按钮宽度

        Args:
            x: X坐标
            y: Y坐标
            width: 宽度（可能被父容器拉伸）
            height: 高度
        """
        # ✅ 获取首选大小
        pref_width, pref_height = self.get_preferred_size()

        # ✅ 使用首选宽度，但接受父容器的位置和高度
        self.x = x
        self.y = y
        self.width = pref_width  # 使用首选宽度，不被拉伸
        # ✅ 保持高度一致
        self.height = pref_height

    def render(self, context: IGraphicsContext):
        """渲染按钮 - 全部使用逻辑像素，渲染层自动转换"""
        # ✅ 根据按钮类型获取颜色
        # 使用 Enum 作为键，直接映射到对应的颜色属性
        color_map = {
            ComponentType.DEFAULT: DesignTokens.colors.bg_white,
            ComponentType.PRIMARY: DesignTokens.colors.primary,
            ComponentType.SUCCESS: DesignTokens.colors.success,
            ComponentType.WARNING: DesignTokens.colors.warning,
            ComponentType.DANGER: DesignTokens.colors.danger,
            ComponentType.INFO: DesignTokens.colors.info,
        }

        color_hex = color_map.get(
            self.type, DesignTokens.colors.primary)

        # ✅ 纯文本按钮模式：无边框、无背景，default类型默认黑色文字，悬停时显示info色
        if self.only_text:
            if not self.enabled:
                # 禁用状态：灰色文字，无背景
                bg_color = None  # 无背景
                text_color_hex = DesignTokens.colors.info_bg
                border_color_hex = None  # 无边框
            elif self._pressed:
                # 按下状态：default类型使用info颜色，其他类型使用主题色
                text_color_hex = DesignTokens.colors.info if self.type == ComponentType.DEFAULT else DesignTokens.colors.get_darker_color(
                    color_hex, 0.7)
                bg_color = None
                border_color_hex = None
            elif self._hovered:
                # 悬停状态：default类型使用info颜色，其他类型使用深色主题色
                text_color_hex = DesignTokens.colors.info if self.type == ComponentType.DEFAULT else DesignTokens.colors.get_darker_color(
                    color_hex, 0.85)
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
                # 禁用状态：浅灰背景 + 深灰文字
                bg_color = (240, 240, 240)
                text_color_hex = DesignTokens.colors.text_secondary
                border_color_hex = DesignTokens.colors.border_lighter
            elif self._pressed:
                # 按下状态：default类型使用info文字，其他类型使用主题色
                bg_color = DesignTokens.colors.to_rgb(color_hex)
                text_color_hex = DesignTokens.colors.info if self.type == ComponentType.DEFAULT else color_hex
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            elif self._hovered:
                # 悬停状态：default类型使用info文字，其他类型使用白色/主题色
                bg_color = DesignTokens.colors.to_rgb(color_hex)
                text_color_hex = DesignTokens.colors.info if self.type == ComponentType.DEFAULT else DesignTokens.colors.white
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            else:
                # 正常状态：default类型黑色文字，其他类型主题色
                base_rgb = DesignTokens.colors.to_rgb(color_hex)
                # 混合白色和主题色，生成浅色背景（60%白色 + 40%主题色）
                lighter_rgb = tuple(int(c * 0.4 + 255 * 0.6) for c in base_rgb)
                bg_color = lighter_rgb
                text_color_hex = DesignTokens.colors.text_regular if self.type == ComponentType.DEFAULT else color_hex
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
        else:
            # 普通按钮模式：有背景和边框
            if not self.enabled:
                # 禁用状态：使用浅灰背景 + 深灰文字，确保对比度
                bg_color = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
                text_color_hex = DesignTokens.colors.text_secondary  # 深灰色文字
                border_color_hex = DesignTokens.colors.border_lighter
            elif self._pressed:
                # 按下状态：使用深色版本（通过降低亮度模拟）
                # ✅ 对于 DEFAULT 类型（白色背景），使用变暗的白色
                if self.type == ComponentType.DEFAULT:
                    bg_color = DesignTokens.colors.to_rgb(DesignTokens.colors.get_darker_color(
                        color_hex, 0.92))  # 稍微变暗
                else:
                    bg_color = DesignTokens.colors.to_rgb(DesignTokens.colors.get_darker_color(
                        color_hex))  # 使用设计令牌中的 PRESSED_DARKEN_FACTOR
                text_color_hex = DesignTokens.colors.white if self.type != ComponentType.DEFAULT else DesignTokens.colors.text_regular
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            elif self._hovered:
                # 悬停状态：使用浅色版本（通过提高亮度模拟）
                # ✅ 对于 DEFAULT 类型（白色背景），使用变暗的白色（因为白色无法更亮）
                if self.type == ComponentType.DEFAULT:
                    bg_color = DesignTokens.colors.to_rgb(DesignTokens.colors.get_darker_color(
                        color_hex, 0.96))  # 轻微变暗，产生浅灰色效果
                else:
                    bg_color = DesignTokens.colors.to_rgb(DesignTokens.colors.get_lighter_color(
                        color_hex))  # 使用设计令牌中的 HOVER_LIGHTEN_FACTOR
                text_color_hex = DesignTokens.colors.white if self.type != ComponentType.DEFAULT else DesignTokens.colors.text_regular
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base
            else:
                # 正常状态
                bg_color = DesignTokens.colors.to_rgb(color_hex)
                text_color_hex = DesignTokens.colors.white if self.type != ComponentType.DEFAULT else DesignTokens.colors.text_regular
                border_color_hex = color_hex if self.type != ComponentType.DEFAULT else DesignTokens.colors.border_base

        # 文本颜色 - 使用主题颜色
        text_color = DesignTokens.colors.to_rgb(text_color_hex)

        # 创建矩形和颜色对象
        rect = Rect(self._absolute_x, self._absolute_y, self.width, self.height)

        # ✅ 绘制按钮背景（仅当有背景色时）
        if bg_color is not None:
            fill_color = Color.from_tuple(bg_color)

            # ✅ 纯文本按钮模式：不绘制边框
            if self.only_text:
                context.draw_rectangle(
                    rect,
                    fill_color=fill_color,
                    border_color=None,  # 无边框
                    border_width=0,     # 边框宽度为0
                    radius=self.border_radius
                )
            else:
                # 普通按钮：绘制边框
                border_color = DesignTokens.colors.to_rgb(
                    border_color_hex) if border_color_hex else None
                border = Color.from_tuple(
                    border_color) if border_color else None

                context.draw_rectangle(
                    rect,
                    fill_color=fill_color,
                    border_color=border,
                    border_width=1,
                    radius=self.border_radius  # ✅ 使用实例属性
                )
        # else: 纯文本按钮在正常状态下不绘制背景和边框

        # 绘制文本
        text_str = str(self.text)
        font = Font(size=self.effective_font_size, weight=400)
        text_color_obj = Color.from_tuple(text_color)

        text_width, text_height = context.measure_text(text_str, font) if hasattr(
            context, 'measure_text') else (self.effective_font_size * len(text_str), self.effective_font_size)

        # ✅ 绘制文本（居中）
        text_x = self._absolute_x + (self.width - text_width) // 2
        text_y = self._absolute_y + (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(
            text_str,
            text_rect,
            font,
            text_color_obj
        )
