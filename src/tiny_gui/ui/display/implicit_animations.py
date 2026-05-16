"""
隐式动画组件 — 属性变化时自动执行动画

类似 Flutter 的 AnimatedOpacity / AnimatedContainer 等。
组件内部自动管理 AnimationController，属性变化时自动创建 Tween 并执行动画。

用法：
    AnimatedOpacity(opacity=0.5, duration=0.3, child=box)
    AnimatedPositioned(left=100, top=200, duration=0.5, child=box)
    AnimatedScale(scale=1.5, duration=0.3, child=box)
    AnimatedContainer(width=200, height=100, color=(255,0,0), duration=0.5)
"""

from typing import Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color
from ...core.animation import (
    AnimationController, CurvedAnimation, Animation,
    Curves, Tween, ColorTween,
)


class AnimatedOpacity(Component):
    """
    透明度隐式动画

    当 opacity 属性变化时，自动从当前值动画过渡到目标值。

    用法：
        AnimatedOpacity(opacity=0.5, duration=0.3, child=box)
    """

    def __init__(
        self,
        opacity: float = 1.0,
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self._target_opacity = max(0.0, min(1.0, opacity))
        self._duration = duration
        self._curve = curve if curve else Curves.ease_out
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        self._opacity_anim = Tween(self._target_opacity, self._target_opacity).animate(self._curved)
        self._controller._elapsed = self._controller._duration

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def opacity(self) -> float:
        return self._target_opacity

    @opacity.setter
    def opacity(self, value: float):
        value = max(0.0, min(1.0, value))
        if value == self._target_opacity:
            return
        current = self._opacity_anim.value
        self._target_opacity = value
        self._opacity_anim = Tween(current, value).animate(self._curved)
        self._opacity_anim.add_listener(self._on_animation_changed)
        self._controller.reset()
        self._controller.forward()
        self._ensure_animation_registered()

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._opacity_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._opacity_anim.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def _ensure_animation_registered(self):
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return
        opacity = self._opacity_anim.value
        if opacity <= 0:
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        ctx.save()
        ctx.set_opacity(opacity)
        self._child.render(ctx)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class AnimatedPositioned(Component):
    """
    位置隐式动画

    当 left / top 属性变化时，自动从当前位置动画过渡到目标位置。

    用法：
        AnimatedPositioned(left=100, top=200, duration=0.5, child=box)
    """

    def __init__(
        self,
        left: float = 0.0,
        top: float = 0.0,
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs
    ):
        self._target_left = left
        self._target_top = top
        super().__init__(**kwargs)
        self._duration = duration
        self._curve = curve if curve else Curves.ease_out
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        self._left_anim = Tween(left, left).animate(self._curved)
        self._top_anim = Tween(top, top).animate(self._curved)
        self._controller._elapsed = self._controller._duration

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def left(self) -> float:
        return self._target_left

    @left.setter
    def left(self, value: float):
        if not hasattr(self, '_left_anim'):
            self._target_left = value
            return
        if value == self._target_left:
            return
        current = self._left_anim.value
        self._target_left = value
        self._left_anim = Tween(current, value).animate(self._curved)
        self._left_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def top(self) -> float:
        return self._target_top

    @top.setter
    def top(self, value: float):
        if not hasattr(self, '_top_anim'):
            self._target_top = value
            return
        if value == self._target_top:
            return
        current = self._top_anim.value
        self._target_top = value
        self._top_anim = Tween(current, value).animate(self._curved)
        self._top_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def _start_animation(self):
        self._controller.reset()
        self._controller.forward()
        self._ensure_animation_registered()

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._left_anim.add_listener(self._on_animation_changed)
        self._top_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._left_anim.remove_listener(self._on_animation_changed)
        self._top_anim.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def _ensure_animation_registered(self):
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return
        dx = self._left_anim.value
        dy = self._top_anim.value

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        if dx == 0 and dy == 0:
            self._child.render(ctx)
        else:
            ctx.save()
            ctx.translate(dx, dy)
            self._child.render(ctx)
            ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class AnimatedScale(Component):
    """
    缩放隐式动画

    当 scale 属性变化时，自动从当前缩放值动画过渡到目标值。

    用法：
        AnimatedScale(scale=1.5, duration=0.3, child=box)
    """

    def __init__(
        self,
        scale: float = 1.0,
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs
    ):
        self._target_scale = scale
        super().__init__(**kwargs)
        self._duration = duration
        self._curve = curve if curve else Curves.ease_out
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        self._scale_anim = Tween(scale, scale).animate(self._curved)
        self._controller._elapsed = self._controller._duration

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def scale(self) -> float:
        return self._target_scale

    @scale.setter
    def scale(self, value: float):
        if not hasattr(self, '_scale_anim'):
            self._target_scale = value
            return
        if value == self._target_scale:
            return
        current = self._scale_anim.value
        self._target_scale = value
        self._scale_anim = Tween(current, value).animate(self._curved)
        self._scale_anim.add_listener(self._on_animation_changed)
        self._controller.reset()
        self._controller.forward()
        self._ensure_animation_registered()

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._scale_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._scale_anim.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def _ensure_animation_registered(self):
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
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        if not self._child:
            return
        scale = self._scale_anim.value
        if scale <= 0:
            return

        orig_x, orig_y = self._child.x, self._child.y
        self._child._absolute_x = self._absolute_x + orig_x
        self._child._absolute_y = self._absolute_y + orig_y
        self._child.x = self._child._absolute_x
        self._child.y = self._child._absolute_y

        w, h = self._intrinsic_size
        cx = self._absolute_x + w / 2
        cy = self._absolute_y + h / 2
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(scale, scale)
        ctx.translate(-cx, -cy)
        self._child.render(ctx)
        ctx.restore()

        self._child.x = orig_x
        self._child.y = orig_y


class AnimatedContainer(Component):
    """
    容器隐式动画

    当 width / height / color 属性变化时，自动动画过渡。

    用法：
        AnimatedContainer(width=200, height=100, color=(255,0,0), duration=0.5)
    """

    def __init__(
        self,
        width: float = 100,
        height: float = 100,
        color: Tuple[int, int, int] = (200, 200, 200),
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs
    ):
        self._target_width = width
        self._target_height = height
        self._target_color = color
        super().__init__(**kwargs)
        self._duration = duration
        self._curve = curve if curve else Curves.ease_out
        self._child = child
        self._registered = False
        self._layout_flag = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        self._width_anim = Tween(width, width).animate(self._curved)
        self._height_anim = Tween(height, height).animate(self._curved)
        self._color_anim = ColorTween(color, color).animate(self._curved)
        self._controller._elapsed = self._controller._duration

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def width(self) -> float:
        return self._target_width

    @width.setter
    def width(self, value: float):
        if not hasattr(self, '_width_anim'):
            self._target_width = value
            return
        if self._layout_flag:
            self._target_width = value
            return
        if value == self._target_width:
            return
        current = self._width_anim.value
        self._target_width = value
        self._width_anim = Tween(current, value).animate(self._curved)
        self._width_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def height(self) -> float:
        return self._target_height

    @height.setter
    def height(self, value: float):
        if not hasattr(self, '_height_anim'):
            self._target_height = value
            return
        if self._layout_flag:
            self._target_height = value
            return
        if value == self._target_height:
            return
        current = self._height_anim.value
        self._target_height = value
        self._height_anim = Tween(current, value).animate(self._curved)
        self._height_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def color(self) -> Tuple[int, int, int]:
        return self._target_color

    @color.setter
    def color(self, value: Tuple[int, int, int]):
        if not hasattr(self, '_color_anim'):
            self._target_color = value
            return
        if value == self._target_color:
            return
        current = self._color_anim.value
        self._target_color = value
        self._color_anim = ColorTween(current, value).animate(self._curved)
        self._color_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def _start_animation(self):
        self._controller.reset()
        self._controller.forward()
        self._ensure_animation_registered()

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        self._width_anim.add_listener(self._on_animation_changed)
        self._height_anim.add_listener(self._on_animation_changed)
        self._color_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._width_anim.remove_listener(self._on_animation_changed)
        self._height_anim.remove_listener(self._on_animation_changed)
        self._color_anim.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

    def _on_animation_changed(self):
        self.request_layout()

    def _ensure_animation_registered(self):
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
        return (self._target_width, self._target_height)

    def layout(self, constraints: BoxConstraints):
        w = self._width_anim.value
        h = self._height_anim.value
        self._intrinsic_size = constraints.constrain(w, h)
        self._layout_flag = True
        self.width, self.height = self._intrinsic_size
        self._layout_flag = False
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0, max_width=self._intrinsic_size[0],
                min_height=0, max_height=self._intrinsic_size[1],
            )
            self._child.layout(child_constraints)
            self._child.x = 0
            self._child.y = 0
        return self._intrinsic_size

    def set_bounds_internal(self, x: float, y: float, width: float, height: float):
        anim_w = self._width_anim.value
        anim_h = self._height_anim.value
        self._layout_flag = True
        super().set_bounds_internal(x, y, anim_w, anim_h)
        self._layout_flag = False

    def render(self, ctx: IGraphicsContext, bg_rect: Rect = None):
        color_hex = self._color_anim.value
        r = int(color_hex[1:3], 16)
        g = int(color_hex[3:5], 16)
        b = int(color_hex[5:7], 16)
        w = self._width_anim.value
        h = self._height_anim.value
        ctx.draw_rectangle(Rect(self.x, self.y, w, h), fill_color=Color.from_rgb(r, g, b))
        if self._child:
            orig_x, orig_y = self._child.x, self._child.y
            self._child._absolute_x = self._absolute_x + orig_x
            self._child._absolute_y = self._absolute_y + orig_y
            self._child.x = self._child._absolute_x
            self._child.y = self._child._absolute_y
            self._child.render(ctx)
            self._child.x = orig_x
            self._child.y = orig_y