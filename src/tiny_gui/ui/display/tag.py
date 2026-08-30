"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Callable, Dict, Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, ComponentType
from .icon import Icon
from .icons import Close


class Tag(Component):
    """
    标签组件

    特性：
    - 支持多种类型（default/primary/success/warning/danger/info），
      DEFAULT 跟随 Element Plus：未指定类型的 tag 即主色调浅色样式
    - 三种视觉效果（对齐 EP effect）：
      默认 = light（bg=X_light9 / border=X_light8 / 文字=X）；
      light=True = plain（白底 / border=X_light5 / 文字=X）；
      dark=True = dark（实底 X / 白色文字）
    - 支持关闭按钮（悬停/按下显示类型色圆底 + 白色图标）
    - 支持自定义颜色

    用法：
        Tag(text="标签")
        Tag(text="成功", type=ComponentType.SUCCESS)
        Tag(text="可关闭", closable=True, on_close=lambda: print("closed"))
    """

    # ComponentType → 主题 token 前缀（DEFAULT 跟随 EP：未指定类型的 tag 即主色调）
    _TYPE_PREFIX = {
        ComponentType.DEFAULT: "primary",
        ComponentType.PRIMARY: "primary",
        ComponentType.SUCCESS: "success",
        ComponentType.WARNING: "warning",
        ComponentType.DANGER: "error",
        ComponentType.INFO: "info",
    }

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _text: str
    _type: ComponentType
    _size: ComponentSize
    _closable: bool
    _light: bool
    _dark: bool
    _font_size: Optional[int]
    _padding_x: Optional[int]
    _color: Optional[Color]
    _close_size: Optional[int]
    _close_icon: Optional[Icon]

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。

        DEFAULT 档字号 = font_size_base（与历史默认视觉一致）。
        """
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "height": t.tag_height_small,
                "font_size": t.font_size_sm,
                "padding_x": t.control_padding_horizontal_sm,
            },
            ComponentSize.DEFAULT: {
                "height": t.tag_height,
                "font_size": t.font_size_base,
                "padding_x": t.control_padding_horizontal,
            },
            ComponentSize.LARGE: {
                "height": t.tag_height_large,
                "font_size": t.font_size_lg,
                "padding_x": t.control_padding_horizontal_lg,
            },
        }

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self.request_layout()

    def _get_colors(self) -> dict:
        """按效果（默认=light / light=True=plain / dark=True=dark）从当前主题动态解析配色。

        语义：bg / border / text 三色；主题切换安全（render 时实时解析）。
        """
        theme = theme_manager.current_theme
        if self._color is not None:
            c = self._color
            if self._dark:
                return {"bg": c, "border": c, "text": theme.white}
            if self._light:
                return {"bg": theme.bg_container, "border": c.mix(theme.white, 0.5), "text": c}
            return {"bg": c.mix(theme.white, 0.9), "border": c.mix(theme.white, 0.8), "text": c}

        prefix = self._TYPE_PREFIX[self._type]
        base = getattr(theme, prefix)
        if self._dark:
            return {"bg": base, "border": base, "text": theme.white}
        if self._light:
            return {"bg": theme.bg_container, "border": getattr(theme, f"{prefix}_light5"), "text": base}
        return {
            "bg": getattr(theme, f"{prefix}_light9"),
            "border": getattr(theme, f"{prefix}_light8"),
            "text": base,
        }

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        if self._text == value:
            return
        self._text = value
        self.request_layout()

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value):
        converted = self.convert_enum(value, ComponentType)
        if self._type == converted:
            return
        self._type = converted
        self.request_repaint()

    @property
    def closable(self) -> bool:
        return self._closable

    @closable.setter
    def closable(self, value: bool):
        if self._closable == value:
            return
        self._closable = value
        if value:
            if not self._close_icon:
                # color=None：关闭图标颜色跟随主题（hover 时 render 中实时调整）
                self._close_icon = Close(size=self.effective_close_size, color=None)
                self._close_icon.parent = self
                self._children.append(self._close_icon)
        else:
            if self._close_icon:
                if self._close_icon in self._children:
                    self._children.remove(self._close_icon)
                self._close_icon = None
        self.request_layout()

    def __init__(
        self,
        text: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        closable: bool = False,
        on_close: Optional[Callable] = None,
        light: bool = False,
        dark: bool = False,
        font_size: Optional[int] = None,
        padding_x: Optional[int] = None,
        height: Optional[int] = None,
        close_size: Optional[int] = None,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            text: 标签文本
            type: 标签类型，可选值为 ComponentType 枚举或字符串（default/primary/success/warning/danger/info）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），
                决定高度/字号/水平内边距的默认值（来自主题三档 token）
            closable: 是否可关闭
            on_close: 关闭回调函数
            light: 是否为 plain 效果（白底 + X_light5 边框，对齐 EP plain）
            dark: 是否为实底效果（类型色底 + 白色文字，对齐 EP dark；优先于 light）
            font_size: 字体大小（None 使用 size 档位默认值）
            padding_x: 文字左右内边距（None 使用 size 档位默认值）
            height: 标签高度（None 使用 size 档位默认值，遵循 §17 effective_height）
            close_size: 关闭按钮大小
            color: 自定义文字颜色（None 使用 type 派生颜色）
        """
        # closable setter 访问 self._close_icon，必须前置初始化
        self._close_icon = None
        self._close_size = None
        # 各 setter 有相等性守卫（守卫会先读字段），必须前置初始化
        self._closable = False
        self._text = ""
        self._type = ComponentType.DEFAULT
        self._size = ComponentSize.DEFAULT
        self._light = False
        self._dark = False
        self._font_size = None
        self._padding_x = None
        self._color = None

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._on_close = on_close
        self._close_rect: Tuple[float, float, float, float] = (0, 0, 0, 0)
        self._close_pressed = False
        self._close_hovered = False

        # property 参数走 setter（close_size 必须先于 closable：closable setter 依赖 _close_size）
        self.close_size = close_size
        self.text = text
        self.type = self.convert_enum(type, ComponentType)
        self.size = self.convert_enum(size, ComponentSize)
        self.closable = closable
        self.light = light
        self.dark = dark
        self.font_size = font_size
        self.padding_x = padding_x
        # 使用基类 preferred_height 统一尺寸管理（替代与 Component.height 实例属性冲突的 _height）
        self.preferred_height = height
        self.color = color

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)

    @property
    def light(self) -> bool:
        return self._light

    @light.setter
    def light(self, value: bool):
        if self._light == value:
            return
        self._light = value
        self.request_repaint()

    @property
    def dark(self) -> bool:
        return self._dark

    @dark.setter
    def dark(self, value: bool):
        if self._dark == value:
            return
        self._dark = value
        self.request_repaint()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, val: Optional[Color]):
        if self._color == val:
            return
        self._color = val
        self.request_repaint()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, val: Optional[int]):
        if self._font_size == val:
            return
        self._font_size = val
        self.request_repaint()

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
    def close_size(self) -> Optional[int]:
        return self._close_size

    @close_size.setter
    def close_size(self, value: Optional[int]):
        if self._close_size == value:
            return
        self._close_size = value
        self.request_layout()

    @property
    def effective_close_size(self) -> int:
        """最终生效的关闭按钮大小（用户值优先于主题 tag_close_size）。"""
        if self._close_size is not None:
            return int(self._close_size)
        return theme_manager.current_theme.tag_close_size

    @property
    def effective_color(self) -> Color:
        if self._color is not None:
            return self._color
        colors = self._get_colors()
        return cast(Color, colors["text"])

    @property
    def effective_height(self) -> int:
        """最终生效的标签高度（用户值优先于 size 档位默认值）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return self._SIZE_CONFIG[self._size]["height"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于 size 档位默认值）。"""
        if self._padding_x is not None:
            return int(self._padding_x)
        return self._SIZE_CONFIG[self._size]["padding_x"]

    def _handle_close(self):
        if self._on_close is not None:
            self._on_close()
        self.visible = False

    def _get_local_pos(self, event) -> Tuple[float, float]:
        if hasattr(event, "mouse") and event.mouse:
            return (event.local_x, event.local_y)
        return (-1, -1)

    def _is_in_close_area(self, local_x: float, local_y: float) -> bool:
        cx, cy, cw, ch = self._close_rect
        return cx <= local_x <= cx + cw and cy <= local_y <= cy + ch

    def _handle_mouse_down(self, event):
        if not self._closable:
            return
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._close_pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if not self._closable or not self._close_pressed:
            return
        self._close_pressed = False
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._handle_close()
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if not self._closable:
            return
        local_x, local_y = self._get_local_pos(event)
        was_hovered = self._close_hovered
        self._close_hovered = self._is_in_close_area(local_x, local_y)
        if was_hovered != self._close_hovered:
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        font_size = self.effective_font_size
        padding_x = self.effective_padding_x
        text_width = estimate_text_width(self._text, font_size)
        w = text_width + padding_x * 2
        if self._closable:
            w += self.effective_close_size + 4
        return (w, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self._closable:
            close_s = self.effective_close_size
            close_x = self.width - self.effective_padding_x - close_s
            close_y = (self.height - close_s) // 2
            self._close_rect = (close_x, close_y, close_s, close_s)
            if self._close_icon:
                self._close_icon.layout(BoxConstraints.loose(close_s, close_s))
                self._close_icon.set_bounds_internal(close_x, close_y, close_s, close_s)

        return (self.width, self.height)

    def _get_close_hover_bg(self) -> Color:
        """EP 关闭钮悬停圆底：light/plain 效果 = 类型色，dark 效果 = X_light3。"""
        theme = theme_manager.current_theme
        if self._dark:
            if self._color is not None:
                return self._color.mix(theme.white, 0.3)
            return cast(Color, getattr(theme, f"{self._TYPE_PREFIX[self._type]}_light3"))
        return self.effective_color

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_color = colors["bg"]
        border_color = colors["border"]
        text_color = self.effective_color  # 用户 color 优先于 type 派生 text 色

        font_size = self.effective_font_size
        padding_x = self.effective_padding_x

        tag_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(
            tag_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=theme_manager.current_theme.border_radius_sm,
        )

        font = Font(size=font_size, weight=400)
        text_str = str(self._text)
        text_width, text_height = (
            context.measure_text(text_str, font)
            if hasattr(context, "measure_text")
            else (font_size * len(text_str), font_size)
        )

        close_space = self.effective_close_size + 4 if self._closable else 0
        available_width = self.width - padding_x * 2 - close_space
        text_x = padding_x + (available_width - text_width) // 2
        text_y = (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, text_color)

        if self._closable:
            if self._close_icon:
                theme = theme_manager.current_theme
                if self._close_pressed:
                    # EP 语义：按下 = 类型色圆底加深 + 白色图标
                    close_bg = self._get_close_hover_bg().mix(theme.black, 0.2)
                    icon_color = theme.white
                elif self._close_hovered:
                    # EP 语义：悬停 = 类型色圆底 + 白色图标
                    close_bg = self._get_close_hover_bg()
                    icon_color = theme.white
                else:
                    close_bg = None
                    icon_color = text_color
                if close_bg is not None:
                    cx, cy, cw, ch = self._close_rect
                    context.draw_rectangle(
                        Rect(cx, cy, cw, ch),
                        fill_color=close_bg,
                        border_color=None,
                        border_width=0,
                        radius=int(cw) // 2,
                    )
                self._close_icon.color = icon_color
                self._close_icon.paint(context)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
