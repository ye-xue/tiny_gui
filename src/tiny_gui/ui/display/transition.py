"""
Transition 过渡动画组件（已废弃）

.. deprecated::
    ``FadeTransition`` / ``ScaleTransition`` / ``SlideTransition`` 已废弃，
    新代码统一使用 ``AnimatedProps`` 组合实现（见 docs/GUIDE_animation.md §2.1）：

    - FadeTransition  → ``AnimatedProps(opacity=...) + Opacity``
    - ScaleTransition → ``AnimatedProps(scale_x/scale_y=...) + Transform``
    - SlideTransition → ``AnimatedProps(dx/dy=...) + Transform``

    示例：
        fade = AnimatedProps(opacity=0.0, duration=0.3, child=Opacity(opacity=0.0, child=box))
        fade.update(opacity=1.0)   # 淡入；fade.update(opacity=0.0) 淡出

    保留仅为兼容旧代码：构造时发出 DeprecationWarning。
"""

import warnings
from typing import Optional

from ...core.animation import (
    AnimationController,
    CurvedAnimation,
    EaseOutCurve,
    Tween,
)
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class FadeTransition(Component):
    """
    淡入淡出过渡组件（已废弃）

    .. deprecated::
        请使用 ``AnimatedProps(opacity=...) + Opacity`` 组合替代：
        ``fade.update(opacity=1.0)`` 淡入，``fade.update(opacity=0.0)`` 淡出。

    子组件出现时从透明渐变到不透明，消失时反向。
    """

    @property
    def visible(self) -> bool:
        if self._visible:
            return True
        return self._controller._active

    @visible.setter
    def visible(self, value: bool):
        if value == self._visible:
            return
        self._visible = value
        if value:
            self._controller.forward()
        else:
            self._controller.reverse()
        self._ensure_animation_registered()

    @property
    def duration(self) -> float:
        return self._duration

    @duration.setter
    def duration(self, value: float):
        self._duration = value
        self._controller.duration = value

    def __init__(self, visible: bool = True, duration: float = 0.3, child: Optional[Component] = None, **kwargs):
        """
        Args:
            visible: 是否可见（控制动画方向）
            duration: 动画持续时间（秒）
            child: 子组件
        """
        warnings.warn(
            "FadeTransition 已废弃，请使用 AnimatedProps(opacity=...) + Opacity 组合替代",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(**kwargs)

        self._visible = visible
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, EaseOutCurve())
        self._opacity = Tween(0.0, 1.0).animate(self._curved)

        if visible:
            self._controller._elapsed = self._controller._duration
        self._controller._active = False

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._opacity.add_listener(self._on_animation_changed)

    def unmount(self):
        self._opacity.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器），单层后端零额外开销。
        self.request_repaint()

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
        if not self._child:
            return

        opacity = self._opacity.value
        if opacity <= 0:
            return

        ctx.save()
        ctx.set_opacity(opacity)
        self._child.paint(ctx)
        ctx.restore()


class ScaleTransition(Component):
    """
    缩放过渡组件（已废弃）

    .. deprecated::
        请使用 ``AnimatedProps(scale_x=..., scale_y=...) + Transform`` 组合替代。

    子组件出现时从 0 缩放到 1，消失时反向。
    """

    # 缩放可能把子组件绘制到布局矩形之外，禁用子树视口剔除
    _allows_subtree_culling = False

    @property
    def visible(self) -> bool:
        if self._visible:
            return True
        return self._controller._active

    @visible.setter
    def visible(self, value: bool):
        if value == self._visible:
            return
        self._visible = value
        if value:
            self._controller.forward()
        else:
            self._controller.reverse()
        self._ensure_animation_registered()

    @property
    def duration(self) -> float:
        return self._duration

    @duration.setter
    def duration(self, value: float):
        self._duration = value
        self._controller.duration = value

    def __init__(self, visible: bool = True, duration: float = 0.3, child: Optional[Component] = None, **kwargs):
        """
        Args:
            visible: 是否可见（控制动画方向）
            duration: 动画持续时间（秒）
            child: 子组件
        """
        warnings.warn(
            "ScaleTransition 已废弃，请使用 AnimatedProps(scale_x/scale_y=...) + Transform 组合替代",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(**kwargs)

        self._visible = visible
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, EaseOutCurve())
        self._scale = Tween(0.0, 1.0).animate(self._curved)

        if visible:
            self._controller._elapsed = self._controller._duration
        self._controller._active = False

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._scale.add_listener(self._on_animation_changed)

    def unmount(self):
        self._scale.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器），单层后端零额外开销。
        self.request_repaint()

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
        if not self._child:
            return

        scale = self._scale.value
        if scale <= 0:
            return

        w, h = self.width, self.height
        # 局部坐标：缩放 pivot 为组件局部中心 (w/2, h/2)
        cx = w / 2
        cy = h / 2

        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(scale, scale)
        ctx.translate(-cx, -cy)
        self._child.paint(ctx)
        ctx.restore()


class SlideTransition(Component):
    """
    滑动过渡组件（已废弃）

    .. deprecated::
        请使用 ``AnimatedProps(dx=..., dy=...) + Transform`` 组合替代。

    子组件从指定方向滑入/滑出。
    """

    # 滑动平移子组件，布局坐标不代表实际绘制位置，禁用子树视口剔除
    _allows_subtree_culling = False

    @property
    def visible(self) -> bool:
        if self._visible:
            return True
        return self._controller._active

    @visible.setter
    def visible(self, value: bool):
        if value == self._visible:
            return
        self._visible = value
        if value:
            self._controller.forward()
        else:
            self._controller.reverse()
        self._ensure_animation_registered()

    @property
    def duration(self) -> float:
        return self._duration

    @duration.setter
    def duration(self, value: float):
        self._duration = value
        self._controller.duration = value

    def __init__(
        self, visible: bool = True, direction: str = "left", duration: float = 0.3, child: Optional[Component] = None, **kwargs
    ):
        """
        Args:
            visible: 是否可见（控制动画方向）
            direction: 滑入方向（'left'/'right'/'top'/'bottom'）
            duration: 动画持续时间（秒）
            child: 子组件
        """
        warnings.warn(
            "SlideTransition 已废弃，请使用 AnimatedProps(dx/dy=...) + Transform 组合替代",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(**kwargs)

        self._visible = visible
        self._direction = direction
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, EaseOutCurve())
        self._progress = Tween(0.0, 1.0).animate(self._curved)

        if visible:
            self._controller._elapsed = self._controller._duration
        self._controller._active = False

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._progress.add_listener(self._on_animation_changed)

    def unmount(self):
        self._progress.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器），单层后端零额外开销。
        self.request_repaint()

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
        if not self._child:
            return

        progress = self._progress.value

        w, h = self.width, self.height

        offsets = {
            "left": (-w * (1 - progress), 0),
            "right": (w * (1 - progress), 0),
            "top": (0, -h * (1 - progress)),
            "bottom": (0, h * (1 - progress)),
        }
        dx, dy = offsets.get(self._direction, (0, 0))

        ctx.save()
        ctx.translate(dx, dy)
        self._child.paint(ctx)
        ctx.restore()
