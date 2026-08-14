"""
AnimatedProps — 属性驱动隐式动画组件

包裹任意组件（效果组件或其他组件），在属性目标值变化时自动执行动画，
逐帧把插值结果写入子组件对应属性。子组件的 property setter 自行决定
失效方式（request_repaint / request_layout），本组件不做任何假设
（符合组件自治原则）。

用法：
    anim = AnimatedProps(
        opacity=0.2, rotation=360,              # 目标属性 kwargs（初始快照，不触发动画）
        duration=1.2, curve=Curves.ease_in_out,
        child=Opacity(opacity=1.0, child=box),
    )
    anim.update(opacity=0.8, rotation=0)        # 从当前插值动画到新目标

支持的目标值类型：
    - 数值（int/float）→ Tween
    - Color / 十六进制颜色字符串 / rgb 元组 → ColorTween
    - 数值 tuple/list → 逐分量 Tween（如 alignment、padding）

说明：
    - 构造时的目标 kwargs 为初始快照，直接赋给子组件，不触发动画
    - update() 对目标变化的属性，从当前插值重建 Tween 并启动动画
    - 动画期间 AnimationManager 帧循环驱动持续重绘，无需手动 request_repaint
"""

from typing import Any, Dict, Optional, Tuple

from ...core import Color
from ...core.animation import (
    Animation,
    AnimationController,
    ColorTween,
    CurvedAnimation,
    EaseOutCurve,
    Tween,
)
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..layouts.align import Alignment


class _TupleTween(Tween):
    """数值元组逐分量插值（alignment / padding 等场景）。"""

    def lerp(self, t: float) -> Tuple[float, ...]:
        t = max(0, min(1, t))
        return tuple(b + (e - b) * t for b, e in zip(self.begin, self.end))


class _AlignmentTween(Tween):
    """Alignment (x, y) 逐分量插值，返回 Alignment 实例（AnimatedAlign 迁移场景）。"""

    def lerp(self, t: float) -> Alignment:
        t = max(0, min(1, t))
        x = self.begin.x + (self.end.x - self.begin.x) * t
        y = self.begin.y + (self.end.y - self.begin.y) * t
        return Alignment(x, y)


class AnimatedProps(Component):
    """
    属性驱动隐式动画组件

    包裹任意组件，在属性目标值变化时自动执行动画过渡。
    子组件对动画零感知——它只看到每帧被更新的属性值。

    用法：
        AnimatedProps(opacity=0.5, duration=0.3, child=box)
        anim.update(opacity=0.9)   # 动画过渡到新目标
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        duration: float = 0.3,
        curve=None,
        **kwargs,
    ):
        """
        Args:
            child: 被动画的子组件（动画目标属性写入到它身上）
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            **kwargs: 目标属性 —— 键为 child 上的属性名，值为动画目标
                （数值 / Color / 颜色字符串 / rgb 元组 / 数值元组）。
                id / key / on_* 视为基类参数，其余全部视为动画目标属性。
        """
        # 分离基类参数与动画目标属性（基类 __init__ 对未知 kwargs 抛错）
        base_kwargs = {k: v for k, v in kwargs.items() if k in ("id", "key") or k.startswith("on_")}
        targets = {k: v for k, v in kwargs.items() if k not in base_kwargs}

        # ── 阶段 1：前置字段（update/setter 依赖）
        self._child = child
        self._targets: Dict[str, Any] = {}
        self._anim_map: Dict[str, Animation] = {}
        self._registered = False

        if child is not None:
            for name, value in targets.items():
                self._validate_target(name, value)
                self._make_tween(name, value, value)  # 构造时即校验目标类型
                setattr(child, name, value)
                self._targets[name] = value
        elif targets:
            raise ValueError("AnimatedProps 的动画目标属性需要非 None 的 child")

        # ── 阶段 2：基类初始化
        super().__init__(**base_kwargs)

        # ── 阶段 3：内部状态
        self._duration = duration
        self._curve = curve if curve is not None else EaseOutCurve()
        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        # 初始置为已完成，避免首帧误触发动画
        self._controller._elapsed = self._controller._duration
        # listener 挂在 controller 上（每帧无条件通知），而非各 Animation
        # （Animation 仅值变化时通知，完成帧可能因缓存值相同而静默）
        self._controller.add_listener(self._on_animation_changed)

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    # ==================== 属性 ====================

    @property
    def duration(self) -> float:
        return self._duration

    @duration.setter
    def duration(self, value: float):
        self._duration = value
        self._controller.duration = value

    @property
    def targets(self) -> Dict[str, Any]:
        """当前目标值（只读视图，修改请调用 update()）。"""
        return dict(self._targets)

    # ==================== 动画目标管理 ====================

    def update(self, **targets):
        """
        从当前插值动画到新目标值。

        对每个目标变化的属性：
        1. 正在动画中 → 以当前插值为 begin 重建 Tween
        2. 静态值 → 以子组件当前属性值为 begin 重建 Tween
        然后 reset + forward 启动动画（多属性共享同一 controller）。

        Args:
            **targets: 属性名 → 新目标值

        Raises:
            ValueError: 目标属性不存在、类型不支持、或子组件为空
        """
        if self._child is None:
            raise ValueError("AnimatedProps 没有子组件，无法更新动画目标")

        changed = False
        for name, end in targets.items():
            self._validate_target(name, end)
            if name in self._targets and end == self._targets[name]:
                continue  # 目标未变化，跳过
            if name in self._anim_map:
                current = self._anim_map[name].value
                self._anim_map[name].dispose()
            else:
                current = getattr(self._child, name)
            tween = self._make_tween(name, current, end)
            anim = tween.animate(self._curved)
            self._anim_map[name] = anim
            self._targets[name] = end
            changed = True

        if changed:
            self._controller.reset()
            self._controller.forward()
            self._ensure_animation_registered()

    def _validate_target(self, name: str, value: Any):
        if self._child is None or not hasattr(self._child, name):
            raise ValueError(
                f"AnimatedProps 目标属性 '{name}' 在子组件上不存在: {type(self._child).__name__}"
            )
        if isinstance(value, bool):
            raise ValueError(f"AnimatedProps 不支持 bool 类型的动画目标: {name}")

    def _make_tween(self, name: str, begin: Any, end: Any) -> Tween:
        """根据目标值类型创建对应 Tween。"""
        if isinstance(end, bool):
            raise ValueError(f"AnimatedProps 不支持 bool 类型的动画目标: {name}")
        if isinstance(end, Alignment):
            return _AlignmentTween(begin, end)
        if isinstance(end, (tuple, list)):
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in end):
                raise ValueError(f"AnimatedProps 的元组目标仅支持数值分量: {name}")
            return _TupleTween(tuple(begin), tuple(end))
        if isinstance(end, (Color, str)):
            try:
                return ColorTween(begin, end)
            except ValueError:
                raise ValueError(
                    f"AnimatedProps 不支持非颜色字符串的目标（无法插值）: {name}={end!r}"
                )
        if isinstance(end, (int, float)):
            return Tween(begin, end)
        raise ValueError(
            f"AnimatedProps 不支持的目标类型 {type(end).__name__}（仅支持数值/Color/颜色字符串/数值元组）: {name}"
        )

    # ==================== 帧回调 ====================

    def _on_animation_changed(self):
        """每帧把各属性插值写入子组件，失效由子组件 setter 自行处理。

        挂在 controller 上，controller 每次推进（forward 首帧 + 每帧 + 完成帧）
        都会无条件通知，确保完成帧的终值也能写入子组件。
        """
        if self._child is None:
            return
        for name, anim in self._anim_map.items():
            setattr(self._child, name, anim.value)

    # ==================== 生命周期 ====================

    def mount(self):
        super().mount()
        self._ensure_animation_registered()

    def unmount(self):
        self._controller.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _ensure_animation_registered(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._controller)
            self._registered = True

    def _unregister_animation(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.unregister(self._controller)
        self._registered = False

    # ==================== 布局与渲染 ====================

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self.width, self.height = constraints.constrain(pw, ph)
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self.width,
                min_height=0,
                max_height=self.height,
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)

    def render(self, ctx: IGraphicsContext):
        if self._child:
            self._child.paint(ctx)
