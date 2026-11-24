"""
Badge 徽标组件
出现在图标或文字右上角的徽标数字
"""

from typing import Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._metrics import badge_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import BadgeStatus


class Badge(Component):
    """
    徽标组件

    特性：
    - 支持数字徽标
    - 支持小红点模式
    - 支持自定义颜色
    - 自动定位在子组件右上角
    - 数字超过阈值显示 "99+"

    用法：
        Badge(count=5, child=Text(text="消息"))
        Badge(dot=True, child=Text(text="通知"))
        Badge(count=100, overflow_count=99, child=Text(text="邮件"))
    """

    # ── 声明式属性（reactive_attr）──
    dot = reactive_attr(default=False, invalidates="repaint")
    hidden = reactive_attr(default=False, invalidates="repaint")
    _status: Optional[BadgeStatus]
    _status_text: str

    # count/overflow_count 保留手写 property：count 仅接受数值，overflow_count 为正整数
    _count: int
    _overflow_count: int

    @property
    def status(self) -> Optional[BadgeStatus]:
        """状态点模式（success / processing / default / error / warning）。"""
        return self._status

    @status.setter
    def status(self, value: Optional[Union[BadgeStatus, str]]):
        converted = self.convert_enum(value, BadgeStatus) if value is not None else None
        if self._status == converted:
            return
        self._status = converted
        self.request_layout()
        self.request_repaint()

    @property
    def count(self) -> int:
        return self._count

    @count.setter
    def count(self, value: int):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"Badge.count 仅支持数值，收到 {type(value).__name__}")
        value = int(value)
        if self._count == value:
            return
        self._count = value
        self.request_repaint()

    @property
    def overflow_count(self) -> int:
        return self._overflow_count

    @overflow_count.setter
    def overflow_count(self, value: int):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"Badge.overflow_count 必须是 >= 0 的整数，收到 {value!r}")
        if self._overflow_count == value:
            return
        self._overflow_count = value
        self.request_repaint()
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    font_size: Optional[int] = reactive_attr(default=None, invalidates="repaint")

    def __init__(
        self,
        count: int = 0,
        overflow_count: int = 99,
        dot: bool = False,
        hidden: bool = False,
        child: Optional[Component] = None,
        color: Optional[Color] = None,
        font_size: Optional[int] = None,
        status: Optional[Union[BadgeStatus, str]] = None,
        text: str = "",
        **kwargs,
    ):
        """
        Args:
            count: 徽标显示的数字
            overflow_count: 溢出阈值，超过时显示 "N+"
            dot: 是否显示为小红点模式
            hidden: 是否隐藏徽标
            child: 子组件
            color: 徽标颜色，None 时使用主题 error（antd colorError）
            font_size: 字体大小（None 时使用主题 font_size_sm）
            status: 状态点模式（success / processing / default / error / warning）
            text: 状态点文本
        """
        super().__init__(**kwargs)

        self._count = 0
        self._overflow_count = 99
        self._status = None
        # 手写 property 的存储字段必须先于首次赋值初始化（setter 会读取）
        self._child = None
        self._status_text = ""
        self.color = color
        self.font_size = font_size
        self.count = count
        self.overflow_count = overflow_count
        self.dot = dot
        self.hidden = hidden
        self.status = self.convert_enum(status, BadgeStatus) if status is not None else None
        self.status_text = text
        self.child = child

    @property
    def child(self) -> Optional[Component]:
        """被包裹的子组件（运行期可替换 / 置 None，走组件树挂载卸载）。"""
        return self._child

    @child.setter
    def child(self, value: Optional[Component]):
        if self._child is value:
            return
        old = self._child
        if old is not None and old in self._children:
            self.remove_child(old)
        self._child = value
        if value is not None and value not in self._children:
            self.add_child(value)
        self.request_layout()

    @property
    def status_text(self) -> str:
        """状态点文本（status 模式下显示）。"""
        return self._status_text

    @status_text.setter
    def status_text(self, value: Optional[str]):
        text = "" if value is None else str(value)
        if self._status_text == text:
            return
        self._status_text = text
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        return self.color if self.color is not None else theme_manager.current_theme.error

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于主题 font_size_sm）。"""
        if self.font_size is not None:
            return self.font_size
        return theme_manager.current_theme.font_size_sm

    def _get_display_text(self) -> str:
        if self.dot:
            return ""
        if self.count > self.overflow_count:
            return f"{self.overflow_count}+"
        return str(self.count)

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._child:
            return cast(Tuple[float, float], self._child.get_preferred_size())
        if self._status is not None:
            font_size = self.effective_font_size
            text_w = len(self.status_text) * font_size * 0.7 if self.status_text else 0
            return (float(6 + (6 + text_w if self.status_text else 0)), float(font_size + 6))
        side = self.effective_font_size + 8
        return (side, side)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._child:
            child_constraints = BoxConstraints(
                min_width=constraints.min_width,
                max_width=constraints.max_width,
                min_height=constraints.min_height,
                max_height=constraints.max_height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            # 包装器尺寸跟随子组件，但出口仍统一受父约束钳制
            self.width, self.height = constraints.constrain(child_w, child_h)
        else:
            if self._status is not None:
                self.width, self.height = self.get_preferred_size()
                self.width, self.height = constraints.constrain(self.width, self.height)
            else:
                side = float(self.effective_font_size + 8)
                self.width, self.height = constraints.constrain(side, side)
        return (self.width, self.height)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：布局矩形 ∪ 数字角标矩形（角标从右上角溢出布局矩形）。

        角标宽高由文本测量决定；此处用 `字符数 × 字号` 作为保守上界，避免
        在 render 之外调用 context.measure_text（视口剔除必须零渲染上下文依赖）。
        """
        if self.hidden or self.dot or self.count <= 0:
            return super().paint_bounds()
        text = self._get_display_text()
        font_size = self.effective_font_size
        badge_h = float(font_size + 4)
        badge_w = float(max(len(text) * font_size + 8, badge_h))
        # 角标矩形：cx = w - badge_w/2 → [w - badge_w/2, w + badge_w/2]
        #           cy = -badge_h/2 + 2 → [-badge_h/2 + 2, badge_h/2 + 2]
        x0 = min(0.0, self.width - badge_w / 2)
        y0 = min(0.0, -badge_h / 2 + 2)
        x1 = max(float(self.width), self.width + badge_w / 2)
        y1 = max(float(self.height), badge_h / 2 + 2)
        return (x0, y0, x1 - x0, y1 - y0)

    def render(self, context: IGraphicsContext):
        if self._child:
            self._child.paint(context)

        if self._status is not None:
            self._render_status(context)
            return

        if not self.hidden and (self.dot or self.count > 0):
            self._render_badge(context)

    def _render_status(self, context: IGraphicsContext):
        assert self._status is not None
        t = theme_manager.current_theme
        color = {
            BadgeStatus.SUCCESS: t.success,
            BadgeStatus.PROCESSING: t.primary,
            BadgeStatus.DEFAULT: t.text_quaternary,
            BadgeStatus.ERROR: t.error,
            BadgeStatus.WARNING: t.warning,
        }.get(self._status, t.text_quaternary)
        font_size = self.effective_font_size
        dot_size = float(badge_metrics()["dot_size"])
        gap = float(theme_manager.current_theme.spacing_xs)
        cy = self.height / 2
        context.draw_rectangle(
            Rect(0, cy - dot_size / 2, dot_size, dot_size), fill_color=color, radius=dot_size / 2
        )
        if self.status_text:
            font = Font(size=font_size, weight=400)
            _, text_h = context.measure_text(self.status_text, font)
            context.draw_text(
                self.status_text,
                Rect(dot_size + gap, (self.height - text_h) / 2, self.width - dot_size - gap, text_h),
                font,
                t.text,
            )

    def _render_badge(self, context: IGraphicsContext):
        badge_color = self.effective_color

        if self.dot:
            dot_size = badge_metrics()["dot_size"]
            cx = self.width - dot_size / 2
            cy = dot_size / 2
            dot_rect = Rect(cx - dot_size / 2, cy - dot_size / 2, dot_size, dot_size)
            context.draw_ellipse(
                dot_rect,
                fill_color=badge_color,
                border_color=None,
            )
        else:
            text = self._get_display_text()
            font_size = self.effective_font_size
            font = Font(size=font_size, weight=700)

            tw, th = (
                context.measure_text(text, font)
                if hasattr(context, "measure_text")
                else (len(text) * 7, font_size)
            )
            badge_h = max(th + 4, font_size + 4)
            badge_w = max(tw + 8, badge_h)

            cx = self.width - badge_w / 2
            cy = -badge_h / 2 + 2

            badge_rect = Rect(cx, cy, badge_w, badge_h)
            context.draw_ellipse(
                badge_rect,
                fill_color=badge_color,
                border_color=None,
            )

            text_color = theme_manager.current_theme.white
            text_rect = Rect(cx + (badge_w - tw) / 2, cy + (badge_h - th) / 2, tw, th)
            context.draw_text(text, text_rect, font, text_color)
