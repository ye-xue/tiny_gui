"""
Transition 过渡动画组件
为子组件的出现/消失提供动画效果

使用 Flutter 风格三层架构：
  AnimationController → CurvedAnimation → Animation<T> → render()

用法：
    FadeTransition(visible=True, duration=0.3, child=Text(text="Hello"))
    ScaleTransition(visible=True, duration=0.3, child=Text(text="Hello"))
    SlideTransition(visible=True, direction='left', duration=0.3, child=Text(text="Hello"))
"""

from typing import Optional
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect
from ...core.animation import (
    AnimationController, CurvedAnimation, Animation,
    Curves, Tween,
)


class FadeTransition(Component):
    """
    淡入淡出过渡组件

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

    def __init__(
        self,
        visible: bool = True,
        duration: float = 0.3,
        child: Component = None,
        **kwargs
    ):
        self._visible = visible
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, Curves.ease_out)
        self._opacity = Tween(0.0, 1.0).animate(self._curved)

        super().__init__(**kwargs)

        self._visible = visible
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
        self.request_repaint()

    def _ensure_animation_registered(self):
        if not hasattr(self, '_root_window'):
            return
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
            self._registered = True

    def _unregister_animation(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._controller)
        self._registered = False

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self._intrinsic_size = constraints.constrain(pw, ph)
        self.width, self.height = self._intrinsic_size
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        opacity = self._opacity.value
        if opacity <= 0:
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y
        ctx.save()
        ctx.set_opacity(opacity)
        self._child.render(ctx, bg_rect)
        ctx.restore()
        self._child.x = orig_x
        self._child.y = orig_y


class ScaleTransition(Component):
    """
    缩放过渡组件

    子组件出现时从 0 缩放到 1，消失时反向。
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

    def __init__(
        self,
        visible: bool = True,
        duration: float = 0.3,
        child: Component = None,
        **kwargs
    ):
        self._visible = visible
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, Curves.ease_out)
        self._scale = Tween(0.0, 1.0).animate(self._curved)

        super().__init__(**kwargs)

        self._visible = visible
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
        self.request_repaint()

    def _ensure_animation_registered(self):
        if not hasattr(self, '_root_window'):
            return
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
            self._registered = True

    def _unregister_animation(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._controller)
        self._registered = False

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self._intrinsic_size = constraints.constrain(pw, ph)
        self.width, self.height = self._intrinsic_size
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        scale = self._scale.value
        if scale <= 0:
            return

        w, h = self._intrinsic_size
        cx = self._absolute_x + w / 2
        cy = self._absolute_y + h / 2

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(scale, scale)
        ctx.translate(-cx, -cy)
        self._child.render(ctx, bg_rect)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class SlideTransition(Component):
    """
    滑动过渡组件

    子组件从指定方向滑入/滑出。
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

    def __init__(
        self,
        visible: bool = True,
        direction: str = 'left',
        duration: float = 0.3,
        child: Component = None,
        **kwargs
    ):
        self._visible = visible
        self._direction = direction
        self._duration = duration
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, Curves.ease_out)
        self._progress = Tween(0.0, 1.0).animate(self._curved)

        super().__init__(**kwargs)

        self._visible = visible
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
        self.request_repaint()

    def _ensure_animation_registered(self):
        if not hasattr(self, '_root_window'):
            return
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
            self._registered = True

    def _unregister_animation(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._controller)
        self._registered = False

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self._intrinsic_size = constraints.constrain(pw, ph)
        self.width, self.height = self._intrinsic_size
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return

        progress = self._progress.value

        w, h = self._intrinsic_size

        offsets = {
            'left': (-w * (1 - progress), 0),
            'right': (w * (1 - progress), 0),
            'top': (0, -h * (1 - progress)),
            'bottom': (0, h * (1 - progress)),
        }
        dx, dy = offsets.get(self._direction, (0, 0))

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save()
        ctx.translate(dx, dy)
        self._child.render(ctx, bg_rect)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y