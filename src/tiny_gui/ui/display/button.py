"""
Button 组件 - 基于设计令牌系统
"""

from typing import Callable, Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.logger import logger
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import Component
from ..enums import ComponentSize, ComponentType


class Button(Component):
    """按钮组件 - Element Plus 风格状态色（类型 × 常规/悬停/点击/禁用）"""

    # ComponentType → 主题 token 前缀（DEFAULT 走 default_* 系列，不在此表）
    _TYPE_PREFIX = {
        ComponentType.PRIMARY: "primary",
        ComponentType.SUCCESS: "success",
        ComponentType.WARNING: "warning",
        ComponentType.ERROR: "error",
        ComponentType.INFO: "info",
    }

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _text: str
    _type: ComponentType
    _size: ComponentSize
    _padding_x: Optional[int]
    _font_size: Optional[int]
    _color: Optional[Color]
    _border_radius: Optional[int]
    _only_text: bool
    _round: bool
    _plain: bool
    _text_size: Optional[Tuple[int, int]]

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "height": t.height_small,
                "font_size": t.font_size_sm,
                "padding_x": t.control_padding_horizontal_sm,
            },
            ComponentSize.DEFAULT: {
                "height": t.height_default,
                "font_size": t.font_size_base,
                "padding_x": t.control_padding_horizontal,
            },
            ComponentSize.LARGE: {
                "height": t.height_large,
                "font_size": t.font_size_lg,
                "padding_x": t.control_padding_horizontal_lg,
            },
        }

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于 size 档位默认值）。"""
        if self._padding_x is not None:
            return int(self._padding_x)
        return self._SIZE_CONFIG[self._size]["padding_x"]

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        if self._text == value:
            return
        self._text = value
        self._text_size = None
        self.request_layout()  # 文本变化需要重新布局（已包含重绘）

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value: ComponentType):
        converted = self.convert_enum(value, ComponentType)
        if self._type == converted:
            return
        self._type = converted
        self.request_repaint()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self._text_size = None
        self.request_layout()

    @property
    def padding_x(self) -> Optional[int]:
        return self._padding_x

    @padding_x.setter
    def padding_x(self, value: Optional[int]):
        if self._padding_x == value:
            return
        self._padding_x = value
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        if self._font_size == value:
            return
        self._font_size = value
        self._text_size = None
        self.request_layout()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def effective_height(self) -> int:
        """最终生效的按钮高度（用户值优先于 size 档位默认值，遵循 §17）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return self._SIZE_CONFIG[self._size]["height"]

    @property
    def color(self) -> Optional[Color]:
        """用户显式指定的主色；None 表示按 type 派生。"""
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if self._color == value:
            return
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """最终生效的主题色（用户值优先于 type 派生值，动态解析当前主题）。"""
        if self._color is not None:
            return self._color
        color_map = {
            ComponentType.DEFAULT: theme_manager.current_theme.bg_container,
            ComponentType.PRIMARY: theme_manager.current_theme.primary,
            ComponentType.SUCCESS: theme_manager.current_theme.success,
            ComponentType.WARNING: theme_manager.current_theme.warning,
            ComponentType.ERROR: theme_manager.current_theme.error,
            ComponentType.INFO: theme_manager.current_theme.info,
        }
        return color_map.get(self._type, theme_manager.current_theme.primary)

    @property
    def border_radius(self) -> Optional[int]:
        """用户设置的边框圆角半径（纯 getter，无副作用）。"""
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: Optional[int]):
        if self._border_radius == value:
            return
        self._border_radius = value
        self.request_repaint()

    @property
    def effective_border_radius(self) -> int:
        """最终生效的边框圆角（round 优先于用户设置的 border_radius，遵循 §17）。"""
        if self.round:
            return self.effective_height // 2
        if self._border_radius is not None:
            return self._border_radius
        return theme_manager.current_theme.border_radius

    @property
    def only_text(self) -> bool:
        return self._only_text

    @only_text.setter
    def only_text(self, value: bool):
        if self._only_text == value:
            return
        self._only_text = value
        self.request_repaint()

    @property
    def round(self) -> bool:
        return self._round

    @round.setter
    def round(self, value: bool):
        if self._round == value:
            return
        self._round = value
        self.request_repaint()

    @property
    def plain(self) -> bool:
        return self._plain

    @plain.setter
    def plain(self, value: bool):
        if self._plain == value:
            return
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
        padding_x: Optional[int] = None,
        font_size: Optional[int] = None,
        height: Optional[int] = None,
        border_radius: Optional[int] = None,
        color: Optional[Color] = None,
        on_click: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            text: 按钮文本
            type: 按钮类型，可选值为 ComponentType 枚举或字符串（default/primary/success/warning/error/info）
            size: 组件尺寸（ComponentSize.SMALL/DEFAULT/LARGE 或字符串 small/default/large），
                决定高度/字号/水平内边距的默认值（来自主题三档 token）
            enabled: 是否启用
            only_text: 是否仅显示文本（无背景和边框）
            round: 是否圆角按钮
            plain: 是否为朴素按钮（浅色背景）
            padding_x: 文字左右内边距（None 使用 size 档位默认值）
            font_size: 字体大小（None 使用 size 档位默认值）
            height: 按钮高度（None 使用 size 档位默认值，遵循 §17 effective_height）
            border_radius: 边框圆角半径（None 时使用主题 border_radius；round=True 时被覆盖为 effective_height//2）
            color: 主色覆盖（None 时按 type 派生）
            on_click: 点击回调函数
        """
        super().__init__(on_click=on_click, **kwargs)

        # 纯内部状态（无 property）
        self._pressed = False
        self._hovered = False
        self._text_size = None  # 布局阶段缓存的文本尺寸（render 只读）
        # 以下 setter 均有相等性守卫，需前置初始化（守卫会先读字段）
        self._border_radius = None
        self._text = ""
        self._type = ComponentType.DEFAULT
        self._size = ComponentSize.DEFAULT
        self._padding_x = None
        self._font_size = None
        self._color = None
        self._only_text = False
        self._round = False
        self._plain = False

        # property 参数走 setter（init 阶段 request_repaint/request_layout 有 _is_mounted 守卫，是 no-op）
        self.text = text
        self.type = self.convert_enum(type, ComponentType)
        self.size = self.convert_enum(size, ComponentSize)
        self.enabled = enabled
        self.color = color
        # 使用基类 preferred_height 统一尺寸管理（替代与 Component.height 实例属性冲突的 _height）
        self.preferred_height = height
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

        # 注册按压视觉反馈（对齐 EP：所有按钮按压均有 :active 反馈，与是否绑定 on_click 无关）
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
        return self._preferred_from_text_width(text_width)

    def _preferred_from_text_width(self, text_width: int) -> Tuple[int, int]:
        """由文本宽度推导按钮首选尺寸（get_preferred_size 与 layout 共用）"""
        font_size = self.effective_font_size
        padding_x = self.effective_padding_x

        if self.only_text:
            return (text_width, font_size + 4)

        button_width = text_width + padding_x * 2

        # 最小宽度随 size 档位缩放（DEFAULT 档 = height_default * 1.5，与历史行为一致）
        min_width = int(self.effective_height * 1.5)
        button_width = max(button_width, min_width)

        return (button_width, self.effective_height)

    def _measure_text_size(self) -> Tuple[int, int]:
        """测量文本 (宽, 高)：有渲染上下文时精确测量，否则估算（不抛异常）"""
        text_str = str(self.text)
        font_size = self.effective_font_size
        if not text_str:
            return (0, font_size)

        with self.measure_context() as mctx:
            if mctx:
                try:
                    font = Font(size=font_size, weight=400)
                    measured_width, measured_height = mctx.measure_text(text_str, font)
                    return (int(measured_width), int(measured_height))
                except Exception:
                    logger.warning("Button 文本测量失败，回退到估算", exc_info=True)

        return (int(estimate_text_width(text_str, font_size)), font_size)

    def _measure_text_width(self) -> int:
        """使用平台渲染器直接测量文本宽度，失败时回退到估算"""
        return self._measure_text_size()[0]

    def layout(self, constraints) -> Tuple[int, int]:
        """
        重写布局方法，确保按钮宽度由内容决定，不受父容器过度拉伸

        Args:
            constraints: 父级传递的约束

        Returns:
            (width, height) - 按钮的实际尺寸
        """
        # 布局阶段测量文本并缓存（render 只读缓存，不再逐帧平台测量）
        self._text_size = self._measure_text_size()

        # 获取首选大小（基于内容和最小宽度）
        pref_width, pref_height = self._preferred_from_text_width(self._text_size[0])

        # ✅ 关键修复：按钮宽度取首选宽度和约束最小宽度的最大值
        # 但不超过约束最大宽度
        final_width = max(constraints.min_width, min(pref_width, constraints.max_width))
        final_height = max(constraints.min_height, min(pref_height, constraints.max_height))

        self.width = int(final_width)
        self.height = int(final_height)

        return (self.width, self.height)

    def _get_variant_colors(self):
        """返回类型色变体 (base, light3, light5, light8, light9, dark2)。

        语义色类型读取主题 EP 状态 token（X_light3 等）；自定义 color 按 EP
        比例现算（light-N 向白混 N/10，dark2 向黑混 20%）；DEFAULT 返回 None。
        """
        theme = theme_manager.current_theme
        if self._color is not None:
            base = self._color
            return (
                base,
                base.mix(theme.white, 0.3),
                base.mix(theme.white, 0.5),
                base.mix(theme.white, 0.8),
                base.mix(theme.white, 0.9),
                base.mix(theme.black, 0.2),
            )
        prefix = self._TYPE_PREFIX.get(self._type)
        if prefix is None:
            return None
        return (
            getattr(theme, prefix),
            getattr(theme, f"{prefix}_light3"),
            getattr(theme, f"{prefix}_light5"),
            getattr(theme, f"{prefix}_light8"),
            getattr(theme, f"{prefix}_light9"),
            getattr(theme, f"{prefix}_dark2"),
        )

    def _get_state_colors(self):
        """按 EP 状态矩阵解析当前状态颜色 (bg, border, text)，bg/border 可为 None。

        状态优先级：disabled > pressed(active) > hovered > normal。
        only_text 为 EP is-text 语义：文字色恒为类型色，悬停/按下仅显示灰色底。
        """
        theme = theme_manager.current_theme
        if not self.enabled:
            state = "disabled"
        elif self._pressed:
            state = "active"
        elif self._hovered:
            state = "hover"
        else:
            state = "normal"

        is_default = self._type == ComponentType.DEFAULT
        variant = self._get_variant_colors()

        if self.only_text:
            if state == "disabled":
                return (None, None, theme.text_disabled)
            text = theme.default_color if is_default else variant[0]
            if state == "active":
                return (theme.fill_secondary, None, text)
            if state == "hover":
                return (theme.fill_tertiary, None, text)
            return (None, None, text)

        if self.plain:
            if is_default:
                # EP 无类型 plain：悬停白底 + 主色边框/文字，按下 light9 底
                colors = {
                    "normal": (theme.default_bg, theme.default_border, theme.default_color),
                    "hover": (theme.default_bg, theme.primary, theme.primary),
                    "active": (theme.default_active_bg, theme.default_active_border, theme.default_active_color),
                    "disabled": (theme.default_disabled_bg, theme.default_disabled_border, theme.default_disabled_color),
                }
            else:
                base, light3, light5, light8, light9, dark2 = variant
                colors = {
                    "normal": (light9, light5, base),
                    "hover": (base, base, theme.white),
                    "active": (dark2, dark2, theme.white),
                    "disabled": (light9, light8, light5),
                }
            return colors[state]

        if is_default:
            colors = {
                "normal": (theme.default_bg, theme.default_border, theme.default_color),
                "hover": (theme.default_hover_bg, theme.default_hover_border, theme.default_hover_color),
                "active": (theme.default_active_bg, theme.default_active_border, theme.default_active_color),
                "disabled": (theme.default_disabled_bg, theme.default_disabled_border, theme.default_disabled_color),
            }
        else:
            base, light3, light5, light8, light9, dark2 = variant
            colors = {
                "normal": (base, base, theme.white),
                "hover": (light3, light3, theme.white),
                "active": (dark2, dark2, theme.white),
                "disabled": (light5, light5, theme.white),
            }
        return colors[state]

    def render(self, context: IGraphicsContext):
        """渲染按钮 - 全部使用逻辑像素，渲染层自动转换"""
        bg_color, border_color, text_color = self._get_state_colors()

        # 创建矩形（局部坐标：原点即组件左上角）
        rect = Rect(0, 0, self.width, self.height)

        # 绘制按钮背景（仅当有背景色时）
        if bg_color is not None:
            if self.only_text:
                # 纯文本按钮：悬停/按下显示灰色圆角底，无边框
                context.draw_rectangle(
                    rect,
                    fill_color=bg_color,
                    border_color=None,
                    border_width=0,
                    radius=self.effective_border_radius,
                )
            else:
                # 普通按钮：绘制边框
                context.draw_rectangle(
                    rect,
                    fill_color=bg_color,
                    border_color=border_color,
                    border_width=1,
                    radius=self.effective_border_radius,  # ✅ §17: 使用 effective 统一出口
                )

        # 绘制文本（尺寸来自布局缓存；未经过布局时用估算，render 不做平台测量）
        text_str = str(self.text)
        font_size = self.effective_font_size
        font = Font(size=font_size, weight=400)

        if self._text_size is not None:
            text_width, text_height = self._text_size
        else:
            text_width, text_height = int(estimate_text_width(text_str, font_size)), font_size

        # ✅ 绘制文本（居中，局部坐标）
        text_x = (self.width - text_width) // 2
        text_y = (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, text_color)
