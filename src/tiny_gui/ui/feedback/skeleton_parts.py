"""Skeleton 子组件与配置对象。

对齐 AntD ``Skeleton.Button / Avatar / Input / Image / Node``；配置对象
（``SkeletonTitleConfig`` / ``SkeletonParagraphConfig`` / ``SkeletonAvatarConfig``）
既接受 dataclass 实例也接受 dict（键校验，未知键抛 ``ValueError``）。

颜色 / 尺寸全部在 layout / render 时从主题与 ``skeleton_metrics`` 动态读取；
``active`` 脉冲动画由 ``AnimationController`` 驱动，逐帧 ``request_repaint``
（AGENTS §8.4 / §8.5）。
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping, Optional, Tuple, Union

from ...core import Color, Rect
from ...core.animation import (
    AnimationController,
    CurvedAnimation,
    EaseInOutCurve,
)
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._metrics import avatar_metrics, control_metrics, skeleton_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import AvatarShape, ButtonShape, ComponentSize

_RATIO_MAX = 1.0
_IMAGE_SIDE = 96.0
_NODE_DEFAULT_SIDE = 100.0


# ==================== 配置对象 ====================


@dataclass(frozen=True)
class SkeletonTitleConfig:
    """标题占位配置（``width`` <= 1 视为比例，> 1 视为像素）。"""

    width: float = 0.38
    height: Optional[float] = None


@dataclass(frozen=True)
class SkeletonParagraphConfig:
    """段落占位配置（``last_row_width`` 语义同标题 ``width``）。"""

    rows: int = 3
    row_height: Optional[float] = None
    row_gap: Optional[float] = None
    last_row_width: float = 0.61


@dataclass(frozen=True)
class SkeletonAvatarConfig:
    """头像占位配置（``size=None`` 时回退 ``skeleton_metrics()["avatar_size"]``）。"""

    size: Optional[float] = None
    shape: str = "circle"


def _require_number(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Skeleton {name} 必须是数值，收到 {type(value).__name__}: {value!r}")
    number = float(value)
    if number < 0:
        raise ValueError(f"Skeleton {name} 必须 >= 0，收到 {number!r}")
    return number


def _require_rows(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Skeleton paragraph.rows 必须是 >= 0 的整数，收到 {value!r}")
    return int(value)


def normalize_title(value: Any) -> Optional[SkeletonTitleConfig]:
    """``bool | dict | SkeletonTitleConfig | None`` → 配置对象（False/None → None）。"""
    if value is None or value is False:
        return None
    if value is True:
        return SkeletonTitleConfig()
    if isinstance(value, SkeletonTitleConfig):
        cfg = value
    elif isinstance(value, Mapping):
        unknown = set(value) - {"width", "height"}
        if unknown:
            raise ValueError(f"Unknown Skeleton title key(s): {sorted(unknown)}")
        cfg = SkeletonTitleConfig(**value)
    else:
        raise ValueError(
            "Skeleton.title 只接受 bool / dict / SkeletonTitleConfig，"
            f"收到 {type(value).__name__}"
        )
    _require_number("title.width", cfg.width)
    if cfg.height is not None:
        _require_number("title.height", cfg.height)
    return cfg


def normalize_paragraph(value: Any) -> Optional[SkeletonParagraphConfig]:
    """``bool | dict | SkeletonParagraphConfig | None`` → 配置对象（False/None → None）。"""
    if value is None or value is False:
        return None
    if value is True:
        return SkeletonParagraphConfig()
    if isinstance(value, SkeletonParagraphConfig):
        cfg = value
    elif isinstance(value, Mapping):
        unknown = set(value) - {"rows", "row_height", "row_gap", "last_row_width"}
        if unknown:
            raise ValueError(f"Unknown Skeleton paragraph key(s): {sorted(unknown)}")
        cfg = SkeletonParagraphConfig(**value)
    else:
        raise ValueError(
            "Skeleton.paragraph 只接受 bool / dict / SkeletonParagraphConfig，"
            f"收到 {type(value).__name__}"
        )
    _require_rows(cfg.rows)
    if cfg.row_height is not None:
        _require_number("paragraph.row_height", cfg.row_height)
    if cfg.row_gap is not None:
        _require_number("paragraph.row_gap", cfg.row_gap)
    _require_number("paragraph.last_row_width", cfg.last_row_width)
    return cfg


def normalize_avatar(value: Any) -> Optional[SkeletonAvatarConfig]:
    """``bool | dict | SkeletonAvatarConfig | None`` → 配置对象（False/None → None）。"""
    if value is None or value is False:
        return None
    if value is True:
        return SkeletonAvatarConfig()
    if isinstance(value, SkeletonAvatarConfig):
        cfg = value
    elif isinstance(value, Mapping):
        unknown = set(value) - {"size", "shape"}
        if unknown:
            raise ValueError(f"Unknown Skeleton avatar key(s): {sorted(unknown)}")
        cfg = SkeletonAvatarConfig(**value)
    else:
        raise ValueError(
            "Skeleton.avatar 只接受 bool / dict / SkeletonAvatarConfig，"
            f"收到 {type(value).__name__}"
        )
    if cfg.size is not None:
        _require_number("avatar.size", cfg.size)
    if cfg.shape not in ("circle", "square"):
        raise ValueError(f"Skeleton avatar.shape 只接受 circle / square，收到 {cfg.shape!r}")
    return cfg


def resolve_block_width(spec: float, available: float) -> float:
    """把 0-1 比例或像素值解析为实际宽度（受可用宽度夹取）。"""
    if spec <= _RATIO_MAX:
        return max(0.0, available * spec)
    return max(0.0, min(spec, available)) if available > 0 else max(0.0, spec)


# ==================== 脉冲动画共享实现 ====================


class _SkeletonPulse:
    """``active`` 脉冲动画：透明度 1.0 ↔ 0.4，周期 1.4s 往返。"""

    _PULSE_DURATION = 1.4
    _PULSE_MIN_OPACITY = 0.4

    if TYPE_CHECKING:  # 由 Component 提供（mixin 与 Component 组合使用）

        def get_root_window(self) -> Any: ...

        def request_repaint(self) -> None: ...

    def _init_pulse_state(self) -> None:
        self._pulse_ctrl: Optional[AnimationController] = None
        self._pulse_curve: Optional[CurvedAnimation] = None
        self._pulse_attached = False

    def _pulse_attach(self) -> None:
        if self._pulse_attached:
            return
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            return
        if self._pulse_ctrl is None:
            ctrl = AnimationController(duration=self._PULSE_DURATION)
            self._pulse_curve = CurvedAnimation(ctrl, EaseInOutCurve())
            ctrl.add_listener(self._on_pulse_frame)
            self._pulse_ctrl = ctrl
        self._pulse_ctrl.repeat(times=0, auto_reverse=True)
        self._pulse_ctrl.forward()
        am.register(self._pulse_ctrl)
        self._pulse_attached = True

    def _pulse_detach(self) -> None:
        if not self._pulse_attached:
            return
        self._pulse_attached = False
        ctrl = self._pulse_ctrl
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if ctrl is not None:
            ctrl.stop()
            if am is not None:
                am.unregister(ctrl)

    def _on_pulse_frame(self) -> None:
        """逐帧声明失效：分层渲染下脏标记只能由组件主动上报（AGENTS §8.5）。"""
        self.request_repaint()

    def _pulse_alpha(self) -> float:
        if not self._pulse_attached or self._pulse_curve is None:
            return 1.0
        return self._PULSE_MIN_OPACITY + (1.0 - self._PULSE_MIN_OPACITY) * float(
            self._pulse_curve.value
        )

    def _pulse_color(self, color: Color) -> Color:
        alpha = self._pulse_alpha()
        if alpha >= 1.0:
            return color
        return color.with_alpha(int(round(255 * alpha)))


# ==================== 子组件基类 ====================


class _SkeletonPart(_SkeletonPulse, Component):
    """骨架占位子组件基类：纯展示（不参与命中），支持 ``active`` 脉冲。"""

    def __init__(self, active: bool = False, **kwargs):
        super().__init__(**kwargs)
        self._init_pulse_state()
        self._active = False
        self.active = active

    @property
    def active(self) -> bool:
        return self._active

    @active.setter
    def active(self, value: bool):
        value = bool(value)
        if self._active == value:
            return
        self._active = value
        if value:
            self._pulse_attach()
        else:
            self._pulse_detach()
        self.request_repaint()

    def on_mount(self):
        if self._active:
            self._pulse_attach()

    def on_unmount(self):
        self._pulse_detach()
        super().on_unmount()

    def find_component_at(self, x: float, y: float):
        return None

    def _block_color(self, token: str = "fill") -> Color:
        return self._pulse_color(getattr(theme_manager.current_theme, token))

    def _draw_block(
        self,
        context: IGraphicsContext,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        radius: Optional[float] = None,
        token: str = "fill",
    ) -> None:
        if w <= 0 or h <= 0:
            return
        if radius is None:
            radius = min(skeleton_metrics()["block_radius"], h / 2)
        context.draw_rectangle(
            Rect(x, y, w, h),
            fill_color=self._block_color(token),
            radius=radius,
        )


class SkeletonButton(_SkeletonPart):
    """按钮占位：高度跟随 ``size`` 档位，``block=True`` 撑满可用宽度。"""

    block = reactive_attr(default=False, invalidates="layout")
    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)
    shape = reactive_attr(default=ButtonShape.DEFAULT, invalidates="repaint", enum=ButtonShape)

    def __init__(
        self,
        active: bool = False,
        block: bool = False,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        shape: Union[ButtonShape, str] = ButtonShape.DEFAULT,
        **kwargs,
    ):
        super().__init__(active=active, **kwargs)
        self.block = block
        self.size = self.convert_enum(size, ComponentSize)
        self.shape = self.convert_enum(shape, ButtonShape)

    def _measure(self, available_width: float) -> Tuple[float, float]:
        height = float(control_metrics(self.size)["height"])
        if self.shape == ButtonShape.CIRCLE:
            return height, height
        if self.block and available_width > 0:
            return available_width, height
        return height * 2, height

    def get_preferred_size(self) -> Tuple[float, float]:
        return self._measure(_NODE_DEFAULT_SIDE * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        w, h = self._measure(constraints.max_width)
        self.width, self.height = constraints.constrain(w, h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.shape == ButtonShape.CIRCLE:
            radius = self.height / 2
        elif self.shape == ButtonShape.ROUND:
            radius = self.height / 2
        else:
            radius = None
        self._draw_block(context, 0, 0, self.width, self.height, radius=radius)


class SkeletonAvatar(_SkeletonPart):
    """头像占位：``size`` 接受三档枚举 / 数值。"""

    shape = reactive_attr(default=AvatarShape.CIRCLE, invalidates="repaint", enum=AvatarShape)

    def __init__(
        self,
        active: bool = False,
        size: Union[ComponentSize, str, int, float] = ComponentSize.MEDIUM,
        shape: Union[AvatarShape, str] = AvatarShape.CIRCLE,
        **kwargs,
    ):
        super().__init__(active=active, **kwargs)
        # size setter 的相等守卫读取 _size_value，super 后、setter 前初始化
        self._size_value: Union[ComponentSize, float] = ComponentSize.MEDIUM
        if isinstance(size, (int, float)) and not isinstance(size, bool):
            self.size = float(size)
        else:
            self.size = self.convert_enum(size, ComponentSize)
        self.shape = self.convert_enum(shape, AvatarShape)

    @property
    def size(self) -> Union[ComponentSize, float]:
        return self._size_value

    @size.setter
    def size(self, value: Union[ComponentSize, str, int, float]):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if value <= 0:
                raise ValueError(f"SkeletonAvatar.size 必须 > 0，收到 {value!r}")
            converted: Union[ComponentSize, float] = float(value)
        else:
            converted = self.convert_enum(value, ComponentSize)
        if self._size_value == converted:
            return
        self._size_value = converted
        self.request_layout()

    def effective_size(self) -> float:
        if isinstance(self._size_value, ComponentSize):
            return float(avatar_metrics(self._size_value)["size"])
        return float(self._size_value)

    def get_preferred_size(self) -> Tuple[float, float]:
        side = self.effective_size()
        return side, side

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        side = self.effective_size()
        self.width, self.height = constraints.constrain(side, side)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.shape == AvatarShape.CIRCLE:
            radius = self.height / 2
        else:
            radius = None
        self._draw_block(context, 0, 0, self.width, self.height, radius=radius)


class SkeletonInput(_SkeletonPart):
    """输入框占位。"""

    size = reactive_attr(default=ComponentSize.MEDIUM, invalidates="layout", enum=ComponentSize)

    def __init__(
        self,
        active: bool = False,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        **kwargs,
    ):
        super().__init__(active=active, **kwargs)
        self.size = self.convert_enum(size, ComponentSize)

    def get_preferred_size(self) -> Tuple[float, float]:
        height = float(control_metrics(self.size)["height"])
        return height * 4, height

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        height = float(control_metrics(self.size)["height"])
        width = height * 4
        if constraints.max_width < width:
            width = constraints.max_width
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._draw_block(context, 0, 0, self.width, self.height)


class SkeletonImage(_SkeletonPart):
    """图片占位：96x96 圆角块。"""

    def get_preferred_size(self) -> Tuple[float, float]:
        return _IMAGE_SIDE, _IMAGE_SIDE

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(_IMAGE_SIDE, _IMAGE_SIDE)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._draw_block(context, 0, 0, self.width, self.height)


class SkeletonNode(_SkeletonPart):
    """自定义节点占位：在占位块上叠加 ``child``（如图标）。

    ``width`` / ``height`` 是构造参数；属性访问用 ``node_width`` / ``node_height``
    （基类 ``width`` / ``height`` 是布局结果，不得同名覆盖）。
    """

    node_width = reactive_attr(default=_NODE_DEFAULT_SIDE, invalidates="layout")
    node_height = reactive_attr(default=_NODE_DEFAULT_SIDE, invalidates="layout")

    def __init__(
        self,
        child: Optional[Component] = None,
        active: bool = False,
        width: Optional[float] = None,
        height: Optional[float] = None,
        **kwargs,
    ):
        super().__init__(active=active, **kwargs)
        self._child = child
        self.node_width = float(width) if width is not None else _NODE_DEFAULT_SIDE
        self.node_height = float(height) if height is not None else _NODE_DEFAULT_SIDE
        if self.node_width <= 0 or self.node_height <= 0:
            raise ValueError("SkeletonNode.width / height 必须 > 0")
        if child is not None:
            self.add_child(child)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    def get_preferred_size(self) -> Tuple[float, float]:
        return self.node_width, self.node_height

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(self.node_width, self.node_height)
        if self._child is not None:
            inner = BoxConstraints(0, self.width, 0, self.height)
            child_w, child_h = self._child.layout(inner)
            self._child.set_bounds_internal(
                (self.width - child_w) / 2, (self.height - child_h) / 2, child_w, child_h
            )
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._draw_block(context, 0, 0, self.width, self.height, token="bg_container")
        if self._child is not None:
            self._child.paint(context)


__all__ = [
    "SkeletonTitleConfig",
    "SkeletonParagraphConfig",
    "SkeletonAvatarConfig",
    "SkeletonButton",
    "SkeletonAvatar",
    "SkeletonInput",
    "SkeletonImage",
    "SkeletonNode",
    "normalize_title",
    "normalize_paragraph",
    "normalize_avatar",
    "resolve_block_width",
]
