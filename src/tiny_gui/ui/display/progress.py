"""
Progress 进度条组件
操作进度反馈，支持线性和环形两种模式
"""

from typing import Dict, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize


class Progress(Component):
    """
    进度条组件

    特性：
    - 支持线性进度条（默认）
    - 支持环形进度条
    - 支持不确定进度（动画）
    - 支持自定义颜色
    - 支持显示百分比文字

    用法：
        progress = Progress(value=60)
        progress = Progress(value=0.8, type="circle")
        progress = Progress(indeterminate=True)
    """

    # ── 声明式属性（reactive_attr）──
    size = reactive_attr(default=ComponentSize.DEFAULT, invalidates="layout", enum=ComponentSize)
    max_value: float = reactive_attr(default=100, invalidates="repaint")
    indeterminate = reactive_attr(default=False, invalidates="repaint")
    circle = reactive_attr(default=False, invalidates="layout")
    show_text = reactive_attr(default=False, invalidates="repaint")
    color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    track_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    stroke_width: Optional[int] = reactive_attr(default=None, invalidates="repaint")
    bar_height: Optional[int] = reactive_attr(default=None, invalidates="layout")
    circle_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    font_size: Optional[int] = reactive_attr(default=None, invalidates="repaint")

    # value 保留手写 property：setter 含范围钳制（0~100）逻辑
    _value: float

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（每次访问动态构建，遵循 §6 禁止导入时冻结）。"""
        t = theme_manager.current_theme
        return {
            ComponentSize.SMALL: {
                "bar_height": t.progress_bar_height_small,
                "circle_size": t.progress_circle_size_small,
            },
            ComponentSize.DEFAULT: {
                "bar_height": t.progress_bar_height,
                "circle_size": t.progress_circle_size,
            },
            ComponentSize.LARGE: {
                "bar_height": t.progress_bar_height_large,
                "circle_size": t.progress_circle_size_large,
            },
        }

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0, min(100, val))
        self.request_repaint()

    def __init__(
        self,
        value: float = 0,
        max_value: float = 100,
        indeterminate: bool = False,
        circle: bool = False,
        show_text: bool = False,
        color: Optional[Color] = None,
        track_color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        stroke_width: Optional[int] = None,
        bar_height: Optional[int] = None,
        circle_size: Optional[int] = None,
        font_size: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            value: 当前进度值
            max_value: 最大值
            indeterminate: 是否为不确定进度模式（动画）
            circle: 是否为环形进度条
            show_text: 是否显示百分比文字
            color: 进度条颜色（None 时使用主题主色）
            track_color: 轨道颜色（None 时使用主题 fill_secondary）
            stroke_width: 环形进度条的线条宽度（None 自动计算）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定条高/环形尺寸的默认值
            bar_height: 线性进度条高度（None 使用 size 档位默认值）
            circle_size: 环形进度条尺寸（None 使用 size 档位默认值）
            font_size: 百分比文字字体大小（None 使用 size 档位默认值）
        """
        super().__init__(**kwargs)

        self.value = value
        self.indeterminate = indeterminate
        self.circle = circle
        self.show_text = show_text
        self.color = color
        self.max_value = max_value
        self.track_color = track_color
        self.size = self.convert_enum(size, ComponentSize)
        self.stroke_width = stroke_width
        self.bar_height = bar_height
        self.circle_size = circle_size
        self.font_size = font_size
        self._anim_offset = 0.0
        self._animation_active = False

    @property
    def effective_color(self) -> Color:
        """最终生效的进度条颜色（用户值优先于默认主色）。"""
        if self.color is not None:
            return self.color
        return theme_manager.current_theme.primary

    @property
    def effective_track_color(self) -> Color:
        """最终生效的轨道颜色（用户值优先于默认值，antd 语义为 fill 系列）。"""
        if self.track_color is not None:
            return self.track_color
        return theme_manager.current_theme.fill_secondary

    @property
    def effective_bar_height(self) -> int:
        """最终生效的线性进度条高度（用户值优先于 size 档位默认值）。"""
        if self.bar_height is not None:
            return int(self.bar_height)
        return self._SIZE_CONFIG[self.size]["bar_height"]

    @property
    def effective_circle_size(self) -> int:
        """最终生效的环形进度条尺寸（用户值优先于 size 档位默认值）。"""
        if self.circle_size is not None:
            return int(self.circle_size)
        return self._SIZE_CONFIG[self.size]["circle_size"]

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于默认值）。"""
        if self.font_size is not None:
            return self.font_size
        return theme_manager.current_theme.font_size_base

    @property
    def percentage(self) -> float:
        if self.max_value <= 0:
            return 0
        return (self._value / self.max_value) * 100

    def mount(self):
        super().mount()
        if self.indeterminate:
            self._start_animation()

    def _start_animation(self):
        window = self.get_root_window()
        animation_manager = getattr(window, "animation_manager", None)
        if window is not None and animation_manager is not None:
            self._animation_active = True
            animation_manager.register(self)

    def _stop_animation(self):
        if self._animation_active:
            self._animation_active = False
            window = self.get_root_window()
            animation_manager = getattr(window, "animation_manager", None)
            if window is not None and animation_manager is not None:
                animation_manager.unregister(self)

    def on_animation_frame(self, frame):
        if not self._animation_active:
            return
        self._anim_offset += frame.delta_time * 100
        if self._anim_offset > 200:
            self._anim_offset = -50
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器），单层后端零额外开销。
        self.request_repaint()

    def is_animation_active(self) -> bool:
        return self._animation_active and self.visible

    def get_preferred_size(self) -> Tuple[float, float]:
        if self.circle:
            s = self.effective_circle_size
            return (s, s)
        else:
            w = 200
            h = self.effective_bar_height
            if self.show_text:
                h = max(h, self.effective_font_size + 4)
            return (w, h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.circle:
            self._render_circle(context)
        else:
            self._render_bar(context)

    def _render_bar(self, context: IGraphicsContext):
        bar_h = self.effective_bar_height
        # 局部坐标：原点 (0,0) 已由 render() 的 translate 应用
        bar_y = (self.height - bar_h) / 2

        track_rect = Rect(0, bar_y, self.width, bar_h)
        r = bar_h / 2
        context.draw_rectangle(
            track_rect,
            fill_color=self.effective_track_color,
            border_color=None,
            radius=r,
        )

        if self.indeterminate:
            bar_width = self.width * 0.3
            offset = self._anim_offset % (self.width + bar_width) - bar_width
            fill_rect = Rect(offset, bar_y, bar_width, bar_h)
            context.draw_rectangle(
                fill_rect,
                fill_color=self.effective_color,
                border_color=None,
                radius=r,
            )
        else:
            pct = self.percentage / 100
            fill_width = max(0, self.width * pct)
            if fill_width > 0:
                fill_rect = Rect(0, bar_y, fill_width, bar_h)
                context.draw_rectangle(
                    fill_rect,
                    fill_color=self.effective_color,
                    border_color=None,
                    radius=r,
                )

        if self.show_text and not self.indeterminate:
            pct_text = f"{self.percentage:.0f}%"
            font = Font(size=self.effective_font_size, weight=400)
            text_color = theme_manager.current_theme.text

            tw, th = (
                context.measure_text(pct_text, font)
                if hasattr(context, "measure_text")
                else (len(pct_text) * 8, self.effective_font_size)
            )
            text_x = self.width + 8
            text_y = (self.height - th) / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(pct_text, text_rect, font, text_color)

    def _render_circle(self, context: IGraphicsContext):
        size = self.effective_circle_size
        stroke = self.stroke_width or max(4, size // 10)
        # 局部坐标：圆心即 (size/2, size/2)
        cx = size / 2
        cy = size / 2
        radius = (size - stroke) / 2

        track_rect = Rect(0, 0, size, size)
        context.draw_ellipse(
            track_rect,
            fill_color=self.effective_track_color,
        )

        if not self.indeterminate:
            pct = self.percentage / 100
            start_angle = -90
            sweep_angle = 360 * pct

            arc_rect = Rect(cx - radius, cy - radius, radius * 2, radius * 2)
            context.draw_arc(
                arc_rect,
                start_angle,
                sweep_angle,
                self.effective_color,
                stroke,
            )

        if self.show_text and not self.indeterminate:
            pct_text = f"{self.percentage:.0f}%"
            font = Font(size=max(10, size // 5), weight=700)
            text_color = theme_manager.current_theme.text

            tw, th = (
                context.measure_text(pct_text, font)
                if hasattr(context, "measure_text")
                else (len(pct_text) * 8, size // 5)
            )
            text_x = cx - tw / 2
            text_y = cy - th / 2
            text_rect = Rect(text_x, text_y, tw, th)
            context.draw_text(pct_text, text_rect, font, text_color)
