"""
Tag 标签组件
用于标记和分类，支持关闭、自定义颜色
"""

from typing import Callable, Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._component_tokens import tag_close_hover_bg, tag_colors
from .._metrics import tag_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ButtonColor, ComponentSize, TagVariant
from .icon import Icon
from .icons import Close


class Tag(Component):
    """
    标签组件

    特性：
    - 支持多种类型（default/primary/success/warning/error/info），
      DEFAULT 跟随主色调：未指定类型的 tag 即主色浅色样式
    - 三种视觉效果（对齐 EP effect；颜色由 ``tag_colors`` 统一解析）：
      默认 = light（X_bg / X_border / X）；light=True = plain（白底 / 浅边框 / X）；
      dark=True = dark（实底 X / 白色文字）
    - 支持关闭按钮（悬停/按下显示类型色圆底 + 白色图标）
    - 支持自定义颜色

    用法：
        Tag(text="标签")
        Tag(text="成功", type=ComponentType.SUCCESS)
        Tag(text="可关闭", closable=True, on_close=lambda: print("closed"))
    """

    # ── 声明式属性（reactive_attr）：相等守卫/枚举转换/失效通知由 descriptor 承担 ──
    text = reactive_attr(default="", invalidates="layout")
    variant = reactive_attr(default=TagVariant.FILLED, invalidates="repaint", enum=TagVariant)
    color_token = reactive_attr(default=None, invalidates="repaint")
    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)
    font_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    padding_x: Optional[int] = reactive_attr(default=None, invalidates="layout")
    close_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    checkable = reactive_attr(default=False, invalidates="repaint")
    checked = reactive_attr(default=False, invalidates="repaint")

    # closable 保留手写 property：setter 含关闭图标条件构造的特殊逻辑
    _closable: bool
    _close_icon: Optional[Icon]
    _custom_color: Optional[Color]

    @property
    def color(self) -> Optional[object]:
        return self._custom_color if self._custom_color is not None else self.color_token

    @color.setter
    def color(self, value):
        if isinstance(value, str) and value.strip().startswith("#"):
            value = Color.from_hex(value)
        custom = value if isinstance(value, Color) else None
        token = None if custom is not None else (None if value is None else self.convert_enum(value, ButtonColor))
        if self._custom_color == custom and self.color_token == token:
            return
        self._custom_color = custom
        self.color_token = token
        self.request_repaint()

    @property
    def on_close(self) -> Optional[Callable]:
        """关闭回调（接收 Event；``event.prevent_default()`` 可阻止关闭）。"""
        return self._on_close

    @on_close.setter
    def on_close(self, value: Optional[Callable]):
        self._on_close = value

    @property
    def on_change(self) -> Optional[Callable[[bool], None]]:
        """可选中标签的选中态变化回调（接收 bool；可运行时替换/置 None）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[bool], None]]):
        self._on_change = value

    def _get_colors(self) -> dict:
        """解析 color × variant 配色（主题切换安全：render 时实时解析）。"""
        colors = tag_colors(
            theme_manager.current_theme,
            self.color_token,
            self.variant.value,
            custom_color=self._custom_color,
        )
        return {"bg": colors.bg, "border": colors.border, "text": colors.text}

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
                self.add_child(self._close_icon)
        else:
            if self._close_icon:
                self.remove_child(self._close_icon)
                self._close_icon = None
        self.request_layout()

    def __init__(
        self,
        text: str = "",
        color: Optional[Union[Color, ButtonColor, str]] = None,
        variant: Union[TagVariant, str] = TagVariant.FILLED,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        closable: bool = False,
        on_close: Optional[Callable] = None,
        font_size: Optional[int] = None,
        padding_x: Optional[int] = None,
        height: Optional[int] = None,
        close_size: Optional[int] = None,
        checkable: bool = False,
        checked: bool = False,
        on_change: Optional[Callable[[bool], None]] = None,
        **kwargs,
    ):
        """
        Args:
            text: 标签文本
            color: 语义颜色（default/primary/danger/success/warning/info）或具体 Color/十六进制；
                None 为中性标签
            variant: 外观（filled/outlined/solid，默认 filled）
            size: 组件尺寸（small/medium/large），决定高度/字号/水平内边距的默认值
            closable: 是否可关闭
            on_close: 关闭回调函数（接收 Event；prevent_default 可阻止关闭）
            font_size: 字体大小（None 使用 size 档位默认值）
            padding_x: 文字左右内边距（None 使用 size 档位默认值）
            height: 标签高度（None 使用 size 档位默认值，遵循 §17 effective_height）
            close_size: 关闭按钮大小
        """
        super().__init__(**kwargs)

        # closable setter 访问 _closable / _close_icon，setter 调用前初始化（±setter 有守卫/图标逻辑）
        self._closable = False
        self._close_icon = None

        # 纯内部状态（无 property）
        self._on_close = on_close
        self._custom_color = None
        self._close_rect: Tuple[float, float, float, float] = (0, 0, 0, 0)
        self._close_pressed = False
        self._close_hovered = False
        self._on_change = on_change

        # property 参数走 descriptor setter（close_size 先于 closable：closable setter 依赖它）
        self.close_size = close_size
        self.text = text
        self.variant = self.convert_enum(variant, TagVariant)
        self.size = self.convert_enum(size, ComponentSize)
        self.closable = closable
        self.font_size = font_size
        self.padding_x = padding_x
        # 使用基类 preferred_height 统一尺寸管理（替代与 Component.height 实例属性冲突的 _height）
        self.preferred_height = height
        self.color = color

        self.checkable = checkable
        self.checked = checked
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_CLICK, self._handle_check_click)

    @property
    def effective_close_size(self) -> int:
        """最终生效的关闭按钮大小（用户值优先于 size 档位默认值）。"""
        if self.close_size is not None:
            return int(self.close_size)
        return tag_metrics(self.size)["close_size"]

    @property
    def effective_color(self) -> Color:
        colors = self._get_colors()
        return cast(Color, colors["text"])

    @property
    def effective_height(self) -> int:
        """最终生效的标签高度（用户值优先于 size 档位默认值）。"""
        if self.preferred_height is not None:
            return int(self.preferred_height)
        return tag_metrics(self.size)["height"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self.font_size is not None:
            return int(self.font_size)
        return tag_metrics(self.size)["font_size"]

    @property
    def effective_padding_x(self) -> int:
        """最终生效的水平内边距（用户值优先于 size 档位默认值）。"""
        if self.padding_x is not None:
            return int(self.padding_x)
        return tag_metrics(self.size)["padding_x"]

    def _handle_close(self, event=None):
        if self._on_close is not None:
            self._on_close(event)
        if event is not None and event.is_handled:
            return
        self.visible = False

    def _get_local_pos(self, event) -> Tuple[float, float]:
        if hasattr(event, "mouse") and event.mouse:
            return (event.local_x, event.local_y)
        return (-1, -1)

    def _close_hit_rect(self) -> Tuple[float, float, float, float]:
        """命中矩形：视觉 10×10 外扩 2px（§18 视觉 / 命中分离）。"""
        cx, cy, cw, ch = self._close_rect
        return (cx - 2, cy - 2, cw + 4, ch + 4)

    def _is_in_close_area(self, local_x: float, local_y: float) -> bool:
        cx, cy, cw, ch = self._close_hit_rect()
        return cx <= local_x <= cx + cw and cy <= local_y <= cy + ch

    def _handle_mouse_down(self, event):
        if self.disabled or not self.closable:
            return
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._close_pressed = True
            self.request_repaint()

    def _handle_mouse_up(self, event):
        if self.disabled or not self.closable or not self._close_pressed:
            return
        self._close_pressed = False
        local_x, local_y = self._get_local_pos(event)
        if self._is_in_close_area(local_x, local_y):
            self._handle_close(event)
        self.request_repaint()

    def _handle_mouse_move(self, event):
        if self.disabled:
            if self._close_hovered:
                self._close_hovered = False
                self.request_repaint()
            return
        if not self.closable:
            return
        local_x, local_y = self._get_local_pos(event)
        was_hovered = self._close_hovered
        self._close_hovered = self._is_in_close_area(local_x, local_y)
        if was_hovered != self._close_hovered:
            self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        font_size = self.effective_font_size
        padding_x = self.effective_padding_x
        text_width = estimate_text_width(self.text, font_size)
        # 有绘制上下文时用实测宽度（render 用 measure_text，估算宽字会压住关闭图标）
        with self.measure_context() as context:
            if context is not None and self.text:
                measured, _ = context.measure_text(self.text, Font(size=font_size, weight=400))
                text_width = float(measured)
        w = text_width + padding_x * 2
        if self.closable:
            w += self.effective_close_size + theme_manager.current_theme.spacing_xxs
        return (w, self.effective_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        if self.closable:
            close_s = self.effective_close_size
            close_x = self.width - self.effective_padding_x - close_s
            close_y = (self.height - close_s) // 2
            self._close_rect = (close_x, close_y, close_s, close_s)
            if self._close_icon:
                # close 图标在构造期以当时 metrics 尺寸创建（B3-11）：layout 时重读，
                # 否则 components 覆盖 / 跨主题后内部 Svg 仍按旧尺寸缩放。
                self._close_icon.size = close_s
                self._close_icon.layout(BoxConstraints.loose(close_s, close_s))
                self._close_icon.set_bounds_internal(close_x, close_y, close_s, close_s)

        return (self.width, self.height)

    def _handle_check_click(self, event):
        if self.disabled or not self.checkable:
            return
        # 关闭区点击已由关闭流程消费：不得再触发选中态切换
        if self.closable:
            local_x, local_y = self._get_local_pos(event)
            if self._is_in_close_area(local_x, local_y):
                return
        self.checked = not self.checked
        if self._on_change is not None:
            self._on_change(self.checked)

    def _get_close_hover_bg(self) -> Color:
        """关闭钮悬停圆底（light/plain 为类型色，dark 为深一档变体）。"""
        return tag_close_hover_bg(
            theme_manager.current_theme,
            self.color_token,
            self.variant.value,
            custom_color=self._custom_color,
        )

    def render(self, context: IGraphicsContext):
        colors = self._get_colors()
        bg_color = colors["bg"]
        border_color = colors["border"]
        text_color = self.effective_color
        theme = theme_manager.current_theme
        if self.checkable and self.checked:
            # 选中态走 solid 语义的 resolver：尊重 color / custom_color，
            # 不再硬编码 theme.primary / white。
            solid = tag_colors(
                theme, self.color_token, "solid", custom_color=self._custom_color
            )
            bg_color = solid.bg
            border_color = solid.border
            text_color = solid.text

        font_size = self.effective_font_size
        padding_x = self.effective_padding_x

        tag_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(
            tag_rect,
            fill_color=bg_color,
            border_color=border_color,
            border_width=1,
            radius=theme.border_radius_sm,
        )

        font = Font(size=font_size, weight=400)
        text_str = str(self.text)
        text_width, text_height = (
            context.measure_text(text_str, font)
            if hasattr(context, "measure_text")
            else (font_size * len(text_str), font_size)
        )

        close_space = self.effective_close_size + theme.spacing_xxs if self.closable else 0
        available_width = self.width - padding_x * 2 - close_space
        text_x = padding_x + (available_width - text_width) // 2
        text_y = (self.height - text_height) // 2
        text_rect = Rect(text_x, text_y, text_width, text_height)
        context.draw_text(text_str, text_rect, font, text_color)

        if self.closable:
            if self._close_icon:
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


class CheckableTag(Tag):
    """可选中标签（对齐 Ant Design ``Tag.CheckableTag``）。"""

    def __init__(self, text: str = "", checked: bool = False, on_change=None, **kwargs):
        super().__init__(text=text, checked=checked, checkable=True, on_change=on_change, **kwargs)
