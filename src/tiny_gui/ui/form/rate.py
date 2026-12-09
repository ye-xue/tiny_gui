"""
Rate 评分组件
用于评分场景
"""

import builtins
import math
from typing import Callable, List, Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._color import ColorLike
from .._focus_ring import FocusableMixin, focus_ring_bounds
from .._hit_area import contains_hit, expand_hit_rect
from .._metrics import rate_metrics, resolve_component_tokens
from ..attributes import color_attr, reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize
from ..motion import MotionValue, lerp_color

# antd Rate hover 星 `transform: scale(1.1)` + 颜色 0.2s（motionDurationMid）；
# 缩放为绘制期变换（围绕星中心），命中仍沿用原布局矩形。
_HOVER_SCALE = 1.1
# 缩放外扩的保守边界比例（scale 1.1 → 每侧 (1.1-1)/2 个星尺寸）
_HOVER_SCALE_OVERHANG = (_HOVER_SCALE - 1.0) / 2.0


class Rate(FocusableMixin, Component):
    """
    评分组件

    特性：
    - 支持半星
    - 支持自定义图标字符
    - 支持最大分值
    - 支持只读模式
    - 支持自定义颜色
    - 可聚焦（FocusManager 注册）并绘制统一焦点环；键盘 ←/→ 调整评分（antd Rate 语义）

    用法：
        Rate(value=3, on_change=lambda v: print(v))
        Rate(value=3.5, allow_half=True, count=10)
    """

    # ── 声明式属性（reactive_attr）──
    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)
    allow_half = reactive_attr(default=False, invalidates="repaint")
    read_only = reactive_attr(default=False, invalidates="repaint")
    color: Optional[Color] = color_attr(default=None)
    void_color: Optional[Color] = color_attr(default=None)
    star_size: Optional[int] = reactive_attr(default=None, invalidates="layout")
    gap: Optional[int] = reactive_attr(default=None, invalidates="layout")
    # character 保留手写 property：图标字符参与 render 文本绘制；旧实现另有未使用的
    # icon reactive_attr（与 character 重复），已删除。
    _character: str

    @property
    def character(self) -> str:
        """评分图标字符（默认 ★）。"""
        return self._character

    @character.setter
    def character(self, value: str):
        text = "★" if value is None else str(value)
        if getattr(self, "_character", None) == text:
            return
        self._character = text
        self.request_repaint()

    # value / count 保留手写 property：setter 含范围钳制（value → [0, count]，count → >= 1）
    _value: float
    # 绘制期过渡进度（星色 / hover 缩放）：逐帧只 request_repaint，绝不触发布局。
    _hover_scale: MotionValue
    _star_motions: List[MotionValue]
    _motion_values: List[MotionValue]

    @property
    def effective_star_size(self) -> int:
        """星星尺寸（用户值优先于 size 档位默认值）。"""
        if self.star_size is not None:
            return int(self.star_size)
        return rate_metrics(self.size)["star_size"]

    @property
    def effective_gap(self) -> int:
        """星星间距（用户值优先于 size 档位默认值）。"""
        if self.gap is not None:
            return int(self.gap)
        return rate_metrics(self.size)["gap"]

    @property
    def value(self) -> float:
        return self._value

    @value.setter
    def value(self, val: float):
        self._value = max(0, min(val, self._max))
        self._sync_motion_targets()
        self.request_repaint()

    @property
    def count(self) -> int:
        return self._max

    @count.setter
    def count(self, value: int):
        self._max = builtins.max(1, int(value))
        self._rebuild_star_motions()
        self.request_layout()

    @property
    def on_change(self) -> Optional[Callable[[float], None]]:
        """评分变化回调（仅用户操作触发；可运行时替换/置 None）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[float], None]]):
        self._on_change = value

    def __init__(
        self,
        value: float = 0,
        count: int = 5,
        allow_half: bool = False,
        read_only: bool = False,
        disabled: bool = False,
        color: Optional[ColorLike] = None,
        void_color: Optional[ColorLike] = None,
        character: str = "★",
        on_change: Optional[Callable[[float], None]] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        star_size: Optional[int] = None,
        gap: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            value: 当前评分值
            count: 最大分值（星星数量）
            allow_half: 是否允许半星
            read_only: 是否只读
            disabled: 是否禁用
            color: 星星颜色（None 时使用主题预设色板 yellow6，antd starColor）
            void_color: 未选中星星颜色（None 时使用主题 fill_secondary，antd starBg）
            character: 星星图标字符
            on_change: 评分变化回调，参数为当前评分值
            size: 组件尺寸（ComponentSize 或字符串 small/medium/large），决定星星尺寸/间距的默认值
            star_size: 星星尺寸（None 使用 size 档位默认值）
            gap: 星星间距（None 使用 size 档位默认值）
        """
        super().__init__(**kwargs)

        # 焦点：注册 FocusManager + 焦点态重绘（FocusableMixin，on_mount 注册）
        self._init_focusable()

        # 纯内部状态（无 property）
        self._hovered_value: float = -1
        self._on_change = on_change
        # value / count setter 在首次赋值前会读取这些字段（依赖字段先初始化）
        self._value = 0.0
        self._max = 5
        # 绘制期过渡进度（antd Rate：hover 星 scale(1.1) + 颜色 0.2s 过渡）；
        # 降级（未挂载 / 无 animation_manager / 动效关闭）由 MotionValue 直接落终值。
        self._hover_scale = MotionValue(self, initial=0.0, duration="base", curve="default")
        self._star_motions: List[MotionValue] = []
        self._motion_values: List[MotionValue] = [self._hover_scale]

        # property/descriptor 参数走 setter
        self.disabled = disabled
        self.count = count
        self.allow_half = allow_half
        self.read_only = read_only
        self.value = value
        self.color = color  # type: ignore[assignment]
        self.size = self.convert_enum(size, ComponentSize)
        self.star_size = star_size
        self.gap = gap
        self.void_color = void_color  # type: ignore[assignment]
        self.character = character

        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        # 始终注册点击：read_only 在运行时切换也必须立即生效（R07）
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        # 键盘激活：←/→ 调整评分（antd Rate 语义）
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    @property
    def effective_color(self) -> Color:
        """最终生效的星星颜色（用户值优先于组件 token ``star``）。"""
        if self.color is not None:
            return self.color
        return cast(Color, resolve_component_tokens("Rate", self.size)["star"])

    @property
    def effective_void_color(self) -> Color:
        """最终生效的未选中星星颜色（用户值优先于组件 token ``star_void``）。"""
        if self.void_color is not None:
            return self.void_color
        return cast(Color, resolve_component_tokens("Rate", self.size)["star_void"])

    # ==================== 动效：hover 缩放 / 星色过渡（绘制期） ====================

    @property
    def _active_value(self) -> float:
        """当前渲染依据的分值（read_only 忽略 hover，与历史 render 语义同源）。"""
        if self.read_only:
            return self._value
        if self._hovered_value >= 0:
            return self._hovered_value
        return self._value

    def _star_is_active(self, index: int, active_value: float) -> bool:
        """第 index 颗星是否应显示选中色（半星视为激活，靠裁剪表达填充一半）。"""
        whole = int(active_value)
        if index < whole:
            return True
        return index == whole and active_value > whole and self.allow_half

    def _rebuild_star_motions(self) -> None:
        """按 count 重建每颗星的颜色过渡进度（count 变化时释放旧进度）。"""
        for motion in self._star_motions:
            motion.dispose()
        active_value = getattr(self, "_value", 0.0)
        self._star_motions = [
            MotionValue(
                self,
                initial=1.0 if self._star_is_active(index, active_value) else 0.0,
                duration="base",
                curve="default",
            )
            for index in range(self._max)
        ]
        self._motion_values = [self._hover_scale] + self._star_motions

    def _hovered_star_index(self) -> int:
        """指针悬停星索引（-1 = 无悬停）；半星落在该星的后半侧仍算同一颗。"""
        if self._hovered_value < 0:
            return -1
        index = int(math.ceil(self._hovered_value)) - 1
        return min(self._max - 1, builtins.max(0, index))

    def _sync_motion_targets(self) -> None:
        """把当前 hover / 分值 / 只读态同步为过渡目标（render 首行调用）。"""
        active_value = self._active_value
        for index, motion in enumerate(self._star_motions):
            motion.set_target(1.0 if self._star_is_active(index, active_value) else 0.0)
        hovering = self.enabled and not self.read_only and self._hovered_star_index() >= 0
        self._hover_scale.set_target(1.0 if hovering else 0.0)

    def on_unmount(self):
        """卸载时停表并注销 controller（保留 MotionValue 实例以便再次挂载复用）。"""
        for motion in self._motion_values:
            motion.snap_to(motion.target)
        super().on_unmount()

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：hover 缩放外扩 + 焦点环外扩合并（只影响绘制，不扩大命中）。

        分层渲染按该边界归因脏区：漏掉缩放会在悬停首末帧留下残影，漏掉焦点环
        会在聚焦首末帧留下残影（AGENTS §18）。
        """
        overhang = _HOVER_SCALE_OVERHANG * float(self.effective_star_size)
        ring_x, ring_y, ring_w, ring_h = focus_ring_bounds(self.width, self.height)
        left = min(-overhang, ring_x)
        top = min(-overhang, ring_y)
        right = max(self.width + overhang, ring_x + ring_w)
        bottom = max(self.height + overhang, ring_y + ring_h)
        return (left, top, right - left, bottom - top)

    def _value_from_x(self, local_x: float) -> float:
        step_w = self.effective_star_size + self.effective_gap
        for i in range(self._max):
            star_x = i * step_w
            if local_x < star_x + step_w:
                if self.allow_half:
                    if local_x < star_x + step_w / 2:
                        return i + 0.5
                    else:
                        return i + 1
                else:
                    return i + 1
        return float(self._max)

    def _handle_mouse_enter(self, event):
        if self.enabled:
            if self.read_only:
                self.set_cursor(CursorType.NO)
            else:
                self.set_cursor(CursorType.HAND)
        else:
            self.set_cursor(CursorType.NO)

    def _handle_mouse_move(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x = event.local_x
        new_val = self._value_from_x(local_x)
        if new_val != self._hovered_value:
            self._hovered_value = new_val
            if self.read_only:
                self.set_cursor(CursorType.NO)
            else:
                self.set_cursor(CursorType.HAND)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_value != -1:
            self._hovered_value = -1
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return
        self.request_focus()
        if self.read_only:
            return
        self._set_user_value(self._value_from_x(event.local_x))

    def _handle_key_down(self, event):
        """键盘激活：←/→ 按半星步长调整评分（禁用 / 只读不响应；事件不外溢）。"""
        if not self.enabled or self.read_only or event.target is not self:
            return
        key = getattr(event, "key", None)
        name = key.key_name if key is not None else ""
        step = 0.5 if self.allow_half else 1.0
        if name == "ArrowLeft":
            self._set_user_value(self._value - step)
            event.stop_propagation()
        elif name == "ArrowRight":
            self._set_user_value(self._value + step)
            event.stop_propagation()

    def _set_user_value(self, new_value: float) -> None:
        """用户操作改值（鼠标 / 键盘共用）：钳制到 [0, count] 后触发既有 on_change。"""
        clamped = max(0.0, min(float(new_value), float(self._max)))
        if clamped == self._value:
            return
        self._value = clamped
        if self._on_change is not None:
            self._on_change(clamped)
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        step_w = self.effective_star_size + self.effective_gap
        w = self._max * step_w - self.effective_gap
        return (w, float(self.effective_star_size))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._sync_motion_targets()
        active_val = self._active_value
        step_w = self.effective_star_size + self.effective_gap
        star_size = self.effective_star_size

        # antd 禁用态只禁用交互，不改变星色（填充星保留主色，分值仍可辨识）
        active_color = self.effective_color
        void_color = self.effective_void_color

        font = Font(size=star_size, weight=theme_manager.current_theme.font_weight_normal)
        # hover 星 scale(1.1) 由 _hover_scale 进度驱动（绘制期变换，围绕星中心）
        hovered_index = self._hovered_star_index() if self.enabled and not self.read_only else -1
        hover_scale = 1.0 + (_HOVER_SCALE - 1.0) * max(
            0.0, min(1.0, self._hover_scale.value)
        )

        for i in range(self._max):
            # 局部坐标：星星起始 x = i*step_w，y = 0
            star_x = i * step_w
            star_y = 0
            star_rect = Rect(star_x, star_y, star_size, star_size)
            # 星色过渡：0 = 未选中色，1 = 选中色（0.2s，由每颗星的 MotionValue 驱动）
            progress = 0.0
            if i < len(self._star_motions):
                progress = max(0.0, min(1.0, self._star_motions[i].value))
            star_color = lerp_color(void_color, active_color, progress)

            scaled = hovered_index == i and abs(hover_scale - 1.0) > 1e-6
            if scaled:
                center_x = star_x + star_size / 2.0
                center_y = star_y + star_size / 2.0
                context.save()
                context.translate(center_x, center_y)
                context.scale(hover_scale, hover_scale)
                context.translate(-center_x, -center_y)
            try:
                if i < int(active_val):
                    context.draw_text(self.character, star_rect, font, star_color)
                elif i == int(active_val) and active_val > int(active_val) and self.allow_half:
                    # 半星：底色保持未选中色，左半裁剪叠加过渡后的选中色
                    context.draw_text(self.character, star_rect, font, void_color)

                    context.save_clip()
                    context.clip_rect(star_x, star_y, star_size / 2, star_size)
                    context.draw_text(self.character, star_rect, font, star_color)
                    context.restore_clip()
                else:
                    context.draw_text(self.character, star_rect, font, star_color)
            finally:
                if scaled:
                    context.restore()

        # focus-visible：统一焦点环（2px 10% 外环 + 1px primary 边框；未聚焦零绘制）
        tokens = resolve_component_tokens("Rate", self.size)
        self.paint_focus_ring(
            context,
            Rect(0, 0, self.width, self.height),
            radius=float(tokens["border_radius"]),
            border_width=float(tokens["border_width"]),
        )

    def find_component_at(self, x: float, y: float):
        """命中：热区外扩到最小 24×24（视觉 / 布局不变，AGENTS §18）。"""
        if not self.visible:
            return None
        if contains_hit(expand_hit_rect(0.0, 0.0, self.width, self.height), x, y):
            return self
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.enabled:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return contains_hit(
            expand_hit_rect(0.0, 0.0, self.width, self.height),
            window_mouse_x - abs_x,
            window_mouse_y - abs_y,
        )
