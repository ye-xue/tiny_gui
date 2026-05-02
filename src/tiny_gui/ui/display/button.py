"""
Button 组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Callable, Any, Union
from enum import Enum
from ..core import Component, BoxConstraints
from ...platform import PlatformRenderer, PlatformWindowManager
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens, ComponentType, ComponentSize
from .text import Text
from ..feedback.loading import Spinner  # ✅ 导入Spinner组件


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
        self._type = self.convert_enum(
            value, ComponentType, ComponentType.DEFAULT)

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: ComponentSize):
        self._size = self.convert_enum(
            value, ComponentSize, ComponentSize.DEFAULT)

    @property
    def height(self) -> int:
        if self._height is None:
            return self._SIZE_CONFIG[self.size]['height']
        return self._height

    @height.setter
    def height(self, value: int):
        self._height = value

    @property
    def padding_x(self) -> int:
        if self._padding_x is None:
            return self._SIZE_CONFIG[self.size]['padding_x']
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value: int):
        self._padding_x = value

    @property
    def font_size(self) -> int:
        if self._font_size is None:
            return self._SIZE_CONFIG[self.size]['font_size']
        return self._font_size

    @font_size.setter
    def font_size(self, value: int):
        self._font_size = value

    @property
    def border_radius(self) -> int:
        if self.round:
            self._border_radius = self.height // 2

        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: int):
        self._border_radius = value

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value

    @property
    def loading(self) -> bool:
        return self._loading

    @loading.setter
    def loading(self, value: bool):
        # ✅ 检查是否已初始化，避免在__init__中访问未定义的属性
        old_loading = getattr(self, '_loading', False)
        self._loading = value
        
        # ✅ 控制 Spinner 组件的可见性和动画
        if hasattr(self, '_spinner'):
            self._spinner.visible = value
            # ✅ 手动启动/停止 Spinner 动画
            if value:
                self._spinner.start_animation()
            else:
                self._spinner.stop_animation()
        
        # ✅ loading状态变化时，触发重新布局（因为宽度可能改变）
        if old_loading != value:
            self.mark_layout_dirty()
        
        self._trigger_repaint()

    def __init__(
        self,
        text: str = "Button",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        on_click: Callable = None,
        # ✅ 按钮尺寸（使用设计令牌）
        # small, default, large
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        # 启用/禁用状态
        enabled: bool = True,
        # 纯文本按钮（无边框、无背景，仅悬停时文字变色）
        only_text: bool = False,
        # 圆形按钮（两边为半圆）
        round: bool = False,
        # 朴素按钮（浅色背景，悬停时显示正常背景色）
        plain: bool = False,
        # ✅ 所有主题参数都可以自定义（优先级高于size）
        height: int = None,
        padding_x: int = None,
        font_size: int = None,
        border_radius: int = DesignTokens.border_radius.RADIUS_BUTTON,
        # 加载状态
        loading: bool = False,
    ):
        super().__init__(
            text=text,
            type=type,
            size=size,
            enabled=enabled,
            height=height,
            padding_x=padding_x,
            font_size=font_size,
            border_radius=border_radius,
            loading=loading,
        )

        self.only_text = only_text
        self.round = round
        self.plain = plain
        self._pressed = False # 按下状态
        self._hovered = False # 悬停状态

        # ✅ 创建内部 Text 组件来渲染文字
        self._text_component = Text(
            text=text,
            type="default",
            font_size=self.font_size,
            bold=False,
            selectable=False,
        )
        
        # ✅ 创建 Spinner 组件（用于loading状态）
        self._spinner = Spinner(
            size=self.font_size,  # spinner大小与文字高度一致
            color=None,  # 颜色将在render时动态设置
            line_width=2
        )
        # ✅ 设置 Spinner 的 parent 为 Button，这样 get_root_window() 才能找到窗口
        self._spinner.parent = self
        
        # ✅ 如果初始为loading状态，启动动画
        if loading:
            self._spinner.visible = True
            self._spinner.start_animation()
        else:
            self._spinner.visible = False

        # 注册鼠标移入事件
        self.on(EventType.MOUSE_ENTER, lambda e: self._handle_mouse_enter(e))
        # 注册鼠标移出事件
        self.on(EventType.MOUSE_LEAVE, lambda e: self._handle_mouse_leave(e))

        # 注册点击事件 - MOUSE_DOWN 设置 pressed，MOUSE_UP 清除并执行回调
        if on_click:
            self._click_callback = on_click
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
    
    def on_mount(self):
        """组件挂载时检查并启动 Spinner 动画"""
        # ✅ 如果 Spinner 标记为需要启动但之前窗口未准备好，现在重新启动
        if hasattr(self, '_spinner') and self._loading and self._spinner._animation_active and self._spinner._timer_id is None:
            self._spinner.start_animation()

    def _handle_mouse_enter(self, event):
        """处理鼠标移入事件"""
        if self.loading:
            # ✅ loading状态：显示等待光标
            self.set_cursor(CursorType.WAIT)
        elif self.enabled:
            # ✅ 启用且非loading状态：显示手型光标
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self._trigger_repaint()
        else:
            # ✅ 禁用状态：显示禁止光标
            self.set_cursor(CursorType.NO)

    def _handle_mouse_leave(self, event):
        """处理鼠标移出事件"""
        # ✅ loading状态下不改变hovered状态
        if not self.loading:
            self._hovered = False
            self._pressed = False
        self.set_cursor(CursorType.ARROW)  # 恢复默认箭头光标
        self._trigger_repaint()

    def _handle_mouse_down(self, event):
        """处理鼠标按下事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled and not self.loading:
                self._pressed = True
                self._trigger_repaint()

    def _handle_mouse_up(self, event):
        """处理鼠标释放事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 使用 hit_test 进行命中测试（使用窗口坐标）
            if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled and not self.loading and self._pressed:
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
                self._trigger_repaint()
            elif self._pressed:
                # 鼠标在按钮外释放，也清除 pressed
                self._pressed = False
                self._trigger_repaint()

    def get_preferred_size(self) -> Tuple[int, int]:
        """按钮首选大小（逻辑像素）"""
        # 使用内部 Text 组件测量文本大小
        text_width, text_height = self._text_component.get_preferred_size()

        # ✅ 如果处于loading状态，需要额外的空间显示spinner
        if self.loading:
            # spinner宽度等于文字高度 + 小间距
            spinner_width = text_height + 4
            total_text_width = text_width + spinner_width
        else:
            total_text_width = text_width

        # ✅ 添加左右边距（逻辑像素）
        button_width = total_text_width + self.padding_x * 2

        # ✅ 最小宽度：至少为高度的1.5倍，确保按钮不会太窄
        min_width = int(self.height * 1.5)
        button_width = max(button_width, min_width)

        # ✅ 使用实例高度（逻辑像素）
        button_height = self.height

        return (button_width, button_height)

    def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[int, int]:
        """
        使用图形上下文精确测量按钮大小 - 返回逻辑像素

        Args:
            context: 图形上下文

        Returns:
            (宽度, 高度) 逻辑像素
        """
        # ✅ 先测量内部 Text 组件（返回逻辑像素）
        self._text_component.measure_with_context(context)

        # 获取精确的文本尺寸（逻辑像素）
        text_width, text_height = self._text_component.get_preferred_size()

        # ✅ 如果处于loading状态，需要额外的空间显示spinner
        if self.loading:
            # spinner宽度等于文字高度 + 小间距
            spinner_width = text_height + 4
            total_text_width = text_width + spinner_width
        else:
            total_text_width = text_width

        # ✅ 添加边距（逻辑像素）
        button_width = total_text_width + self.padding_x * 2

        # ✅ 最小宽度：至少为高度的1.5倍，确保按钮不会太窄
        min_width = int(self.height * 1.5)
        button_width = max(button_width, min_width)

        # ✅ 按钮高度（逻辑像素）
        button_height = self.height

        return (button_width, button_height)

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
            self._base_height = self.height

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
        font = Font(size=self.font_size, weight=400)
        text_color_obj = Color.from_tuple(text_color)

        # 测量文本大小以精确居中
        text_width, text_height = context.measure_text(text_str, font) if hasattr(
            context, 'measure_text') else (self.font_size * len(text_str), self.font_size)

        # ✅ 计算spinner宽度（与文字高度一致 + 小间距）
        spinner_width = text_height + 4
        
        # ✅ 如果处于loading状态，在文字前面显示加载动画
        if self.loading:
            # 计算文本和spinner的总宽度
            total_width = spinner_width + text_width
            
            # 计算居中起始位置
            start_x = self.x + (self.width - total_width) // 2
            center_y = self.y + (self.height - text_height) // 2
            
            # ✅ 设置 Spinner 的位置和颜色
            self._spinner.set_bounds(
                start_x,
                self.y + (self.height - text_height) // 2,
                text_height,  # spinner大小等于文字高度
                text_height
            )
            # ✅ 使用文字颜色作为spinner颜色
            self._spinner.color = text_color_hex
            
            # ✅ 渲染 Spinner 组件
            self._spinner.render(context)
            
            # 绘制文本（在spinner右侧）
            text_x = start_x + spinner_width
            text_rect = Rect(text_x, center_y, text_width, text_height)
            context.draw_text(
                text_str,
                text_rect,
                font,
                text_color_obj
            )
        else:
            # 正常状态下绘制文本（居中）
            text_x = self.x + (self.width - text_width) // 2
            text_y = self.y + (self.height - text_height) // 2
            text_rect = Rect(text_x, text_y, text_width, text_height)
            context.draw_text(
                text_str,
                text_rect,
                font,
                text_color_obj
            )
