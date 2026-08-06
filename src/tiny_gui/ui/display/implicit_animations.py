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

from typing import Tuple

from ...core import Color, Rect
from ...core.animation import (
    AnimationController,
    ColorTween,
    CurvedAnimation,
    Curves,
    Tween,
)
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class _ImplicitAnimationBase(Component):
    """隐式动画基类。

    封装 AnimationController 的注册/注销与生命周期监听，子类只需：
    1. 在 ``__init__`` 中调用 ``super().__init__`` 后创建自己的 Tween 动画
    2. 实现 ``_anim_listeners`` 返回需挂载监听的动画列表
    3. 实现各自的属性 setter 与 ``render``

    子类共享的 ``get_preferred_size`` / ``layout`` 委托给子组件，与
    Flutter 的隐式动画装饰器行为一致（仅 AnimatedContainer 重写）。
    """

    def __init__(self, duration: float = 0.3, curve=None, child: Component = None, **kwargs):
        super().__init__(**kwargs)
        self._duration = duration
        self._curve = curve if curve else Curves.ease_out
        self._child = child
        self._registered = False

        self._controller = AnimationController(duration=duration)
        self._curved = CurvedAnimation(self._controller, self._curve)
        # 初始置为已完成，避免首帧误触发动画
        self._controller._elapsed = self._controller._duration

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    @property
    def _anim_listeners(self):
        """子类返回需挂载 _on_animation_changed 监听的动画列表。"""
        raise NotImplementedError

    def _on_animation_changed(self):
        # 不需要 request_repaint / request_layout：
        # AnimationManager 帧循环已通过 schedule_repaint 驱动持续重绘
        pass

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

    def _start_animation(self):
        self._controller.reset()
        self._controller.forward()
        self._ensure_animation_registered()

    def mount(self):
        super().mount()
        self._ensure_animation_registered()
        for anim in self._anim_listeners:
            anim.add_listener(self._on_animation_changed)

    def unmount(self):
        for anim in self._anim_listeners:
            anim.remove_listener(self._on_animation_changed)
        self._unregister_animation()
        super().unmount()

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
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return self._intrinsic_size


class AnimatedOpacity(_ImplicitAnimationBase):
    """
    透明度隐式动画

    当 opacity 属性变化时，自动从当前值动画过渡到目标值。

    用法：
        AnimatedOpacity(opacity=0.5, duration=0.3, child=box)
    """

    def __init__(self, opacity: float = 1.0, duration: float = 0.3, curve=None, child: Component = None, **kwargs):
        """
        Args:
            opacity: 目标透明度（0.0 ~ 1.0）
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._target_opacity = max(0.0, min(1.0, opacity))
        self._opacity_anim = Tween(self._target_opacity, self._target_opacity).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._opacity_anim]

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
        self._opacity_anim.dispose()
        self._opacity_anim = Tween(current, value).animate(self._curved)
        self._opacity_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return
        opacity = self._opacity_anim.value
        if opacity <= 0:
            return

        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        ctx.save()
        ctx.set_opacity(opacity)
        self._child.render(ctx)
        ctx.restore()
        ctx.restore()


class AnimatedPositioned(_ImplicitAnimationBase):
    """
    位置隐式动画

    当 left / top 属性变化时，自动从当前位置动画过渡到目标位置。

    用法：
        AnimatedPositioned(left=100, top=200, duration=0.5, child=box)
    """

    def __init__(
        self, left: float = 0.0, top: float = 0.0, duration: float = 0.3, curve=None, child: Component = None, **kwargs
    ):
        """
        Args:
            left: 目标 X 位置
            top: 目标 Y 位置
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_left = left
        self._target_top = top
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._left_anim = Tween(left, left).animate(self._curved)
        self._top_anim = Tween(top, top).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._left_anim, self._top_anim]

    @property
    def left(self) -> float:
        return self._target_left

    @left.setter
    def left(self, value: float):
        if not hasattr(self, "_left_anim"):
            self._target_left = value
            return
        if value == self._target_left:
            return
        current = self._left_anim.value
        self._target_left = value
        self._left_anim.dispose()
        self._left_anim = Tween(current, value).animate(self._curved)
        self._left_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def top(self) -> float:
        return self._target_top

    @top.setter
    def top(self, value: float):
        if not hasattr(self, "_top_anim"):
            self._target_top = value
            return
        if value == self._target_top:
            return
        current = self._top_anim.value
        self._target_top = value
        self._top_anim.dispose()
        self._top_anim = Tween(current, value).animate(self._curved)
        self._top_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return
        dx = self._left_anim.value
        dy = self._top_anim.value

        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        if dx != 0 or dy != 0:
            ctx.save()
            ctx.translate(dx, dy)
            self._child.render(ctx)
            ctx.restore()
        else:
            self._child.render(ctx)
        ctx.restore()


class AnimatedScale(_ImplicitAnimationBase):
    """
    缩放隐式动画

    当 scale 属性变化时，自动从当前缩放值动画过渡到目标值。

    用法：
        AnimatedScale(scale=1.5, duration=0.3, child=box)
    """

    def __init__(self, scale: float = 1.0, duration: float = 0.3, curve=None, child: Component = None, **kwargs):
        """
        Args:
            scale: 目标缩放比例
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_scale = scale
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._scale_anim = Tween(scale, scale).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._scale_anim]

    @property
    def scale(self) -> float:
        return self._target_scale

    @scale.setter
    def scale(self, value: float):
        if not hasattr(self, "_scale_anim"):
            self._target_scale = value
            return
        if value == self._target_scale:
            return
        current = self._scale_anim.value
        self._target_scale = value
        self._scale_anim.dispose()
        self._scale_anim = Tween(current, value).animate(self._curved)
        self._scale_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return
        scale = self._scale_anim.value
        if scale <= 0:
            return

        w, h = self._intrinsic_size
        # 局部坐标：缩放 pivot 为组件局部中心 (w/2, h/2)
        cx = w / 2
        cy = h / 2
        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(scale, scale)
        ctx.translate(-cx, -cy)
        self._child.render(ctx)
        ctx.restore()
        ctx.restore()


class AnimatedContainer(_ImplicitAnimationBase):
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
        color: Color = Color(200, 200, 200),
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs,
    ):
        """
        Args:
            width: 目标宽度
            height: 目标高度
            color: 目标颜色，接受 Color / str / tuple
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_width = width
        self._target_height = height
        self._target_color = color
        self._layout_flag = False
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        # super().__init__ 会通过 self.width = 0 / self.height = 0 触发本类的
        # width/height setter，此时 _width_anim 尚未创建，setter 会把 _target_*
        # 改写为 0。这里在 super 之后重新赋值，恢复用户传入的目标尺寸。
        self._target_width = width
        self._target_height = height
        self._width_anim = Tween(width, width).animate(self._curved)
        self._height_anim = Tween(height, height).animate(self._curved)
        self._color_anim = ColorTween(color, color).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._width_anim, self._height_anim, self._color_anim]

    @property
    def width(self) -> float:
        return self._target_width

    @width.setter
    def width(self, value: float):
        if not hasattr(self, "_width_anim"):
            self._target_width = value
            return
        if self._layout_flag:
            return
        if value == self._target_width:
            return
        current = self._width_anim.value
        self._target_width = value
        self._width_anim.dispose()
        self._width_anim = Tween(current, value).animate(self._curved)
        self._width_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def height(self) -> float:
        return self._target_height

    @height.setter
    def height(self, value: float):
        if not hasattr(self, "_height_anim"):
            self._target_height = value
            return
        if self._layout_flag:
            return
        if value == self._target_height:
            return
        current = self._height_anim.value
        self._target_height = value
        self._height_anim.dispose()
        self._height_anim = Tween(current, value).animate(self._curved)
        self._height_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    @property
    def color(self) -> Color:
        return self._target_color

    @color.setter
    def color(self, value: Color):
        if not hasattr(self, "_color_anim"):
            self._target_color = value
            return
        new_color = value
        if new_color == self._target_color:
            return
        current = self._color_anim.value
        self._target_color = new_color
        self._color_anim.dispose()
        self._color_anim = ColorTween(current, new_color).animate(self._curved)
        self._color_anim.add_listener(self._on_animation_changed)
        self._start_animation()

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
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
        return self._intrinsic_size

    def set_bounds_internal(self, offset_x: float, offset_y: float, width: float, height: float):
        self._layout_flag = True
        super().set_bounds_internal(offset_x, offset_y, width, height)
        self._layout_flag = False

    def render(self, ctx: IGraphicsContext):
        # _color_anim.value 现在直接返回 Color 实例
        color = self._color_anim.value
        w = self._width_anim.value
        h = self._height_anim.value
        # 局部坐标模型：translate 到自身相对父级的位置，矩形原点为 (0,0)
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        ctx.draw_rectangle(Rect(0, 0, w, h), fill_color=color)
        if self._child:
            self._child.render(ctx)
        ctx.restore()


class AnimatedAlign(_ImplicitAnimationBase):
    """
    对齐隐式动画

    当 alignment 属性变化时，自动从当前对齐位置动画过渡到目标位置。
    alignment 为 (x, y) 元组，值域 [0.0, 1.0]，类似 Flutter Alignment。

    用法：
        AnimatedAlign(alignment=(0.5, 0.5), duration=0.3, child=box)
    """

    def __init__(
        self,
        alignment: Tuple[float, float] = (0.0, 0.0),
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs,
    ):
        """
        Args:
            alignment: 目标对齐位置 (x, y)，x/y 均为 0.0~1.0
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_alignment = alignment
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._x_anim = Tween(alignment[0], alignment[0]).animate(self._curved)
        self._y_anim = Tween(alignment[1], alignment[1]).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._x_anim, self._y_anim]

    def _on_animation_changed(self):
        self.request_layout()

    @property
    def alignment(self) -> Tuple[float, float]:
        return self._target_alignment

    @alignment.setter
    def alignment(self, value: Tuple[float, float]):
        if not hasattr(self, "_x_anim"):
            self._target_alignment = value
            return
        if value == self._target_alignment:
            return
        current_x = self._x_anim.value
        current_y = self._y_anim.value
        self._target_alignment = value
        self._x_anim.dispose()
        self._y_anim.dispose()
        self._x_anim = Tween(current_x, value[0]).animate(self._curved)
        self._y_anim = Tween(current_y, value[1]).animate(self._curved)
        self._x_anim.add_listener(self._on_animation_changed)
        self._y_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def layout(self, constraints: BoxConstraints):
        # AnimatedAlign 应填满可用空间（与 Align 行为一致），
        # 而非收缩到子组件尺寸，否则偏移量始终为 0
        self._intrinsic_size = (constraints.max_width, constraints.max_height)
        self.width, self.height = self._intrinsic_size
        if self._child:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self._intrinsic_size[0],
                min_height=0,
                max_height=self._intrinsic_size[1],
            )
            child_w, child_h = self._child.layout(child_constraints)
            # 根据 alignment 计算子组件偏移
            ax = self._x_anim.value
            ay = self._y_anim.value
            offset_x = (self._intrinsic_size[0] - child_w) * ax
            offset_y = (self._intrinsic_size[1] - child_h) * ay
            self._child.set_bounds_internal(offset_x, offset_y, child_w, child_h)
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        if self._child:
            self._child.render(ctx)
        ctx.restore()


class AnimatedPadding(_ImplicitAnimationBase):
    """
    内边距隐式动画

    当 padding 属性变化时，自动从当前内边距动画过渡到目标值。
    padding 为 (left, top, right, bottom) 元组。

    用法：
        AnimatedPadding(padding=(10, 20, 10, 20), duration=0.3, child=box)
    """

    def __init__(
        self,
        padding: Tuple[float, float, float, float] = (0, 0, 0, 0),
        duration: float = 0.3,
        curve=None,
        child: Component = None,
        **kwargs,
    ):
        """
        Args:
            padding: 目标内边距 (left, top, right, bottom)
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_padding = padding
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._left_anim = Tween(padding[0], padding[0]).animate(self._curved)
        self._top_anim = Tween(padding[1], padding[1]).animate(self._curved)
        self._right_anim = Tween(padding[2], padding[2]).animate(self._curved)
        self._bottom_anim = Tween(padding[3], padding[3]).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._left_anim, self._top_anim, self._right_anim, self._bottom_anim]

    def _on_animation_changed(self):
        self.request_layout()

    @property
    def padding(self) -> Tuple[float, float, float, float]:
        return self._target_padding

    @padding.setter
    def padding(self, value: Tuple[float, float, float, float]):
        if not hasattr(self, "_left_anim"):
            self._target_padding = value
            return
        if value == self._target_padding:
            return
        self._target_padding = value
        cur_left = self._left_anim.value
        cur_top = self._top_anim.value
        cur_right = self._right_anim.value
        cur_bottom = self._bottom_anim.value
        self._left_anim.dispose()
        self._top_anim.dispose()
        self._right_anim.dispose()
        self._bottom_anim.dispose()
        self._left_anim = Tween(cur_left, value[0]).animate(self._curved)
        self._top_anim = Tween(cur_top, value[1]).animate(self._curved)
        self._right_anim = Tween(cur_right, value[2]).animate(self._curved)
        self._bottom_anim = Tween(cur_bottom, value[3]).animate(self._curved)
        for anim in self._anim_listeners:
            anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def layout(self, constraints: BoxConstraints):
        pw, ph = self.get_preferred_size()
        self._intrinsic_size = constraints.constrain(pw, ph)
        self.width, self.height = self._intrinsic_size
        if self._child:
            left = self._left_anim.value
            top = self._top_anim.value
            right = self._right_anim.value
            bottom = self._bottom_anim.value
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=max(0, self._intrinsic_size[0] - left - right),
                min_height=0,
                max_height=max(0, self._intrinsic_size[1] - top - bottom),
            )
            child_w, child_h = self._child.layout(child_constraints)
            self._child.set_bounds_internal(left, top, child_w, child_h)
        return self._intrinsic_size

    def render(self, ctx: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        if self._child:
            self._child.render(ctx)
        ctx.restore()


class AnimatedRotation(_ImplicitAnimationBase):
    """
    旋转隐式动画

    当 turns 属性变化时，自动从当前旋转角度动画过渡到目标角度。
    turns 为旋转圈数（1.0 = 360°），类似 Flutter AnimatedRotation。

    用法：
        AnimatedRotation(turns=0.25, duration=0.3, child=box)  # 旋转 90°
    """

    def __init__(self, turns: float = 0.0, duration: float = 0.3, curve=None, child: Component = None, **kwargs):
        """
        Args:
            turns: 目标旋转圈数（1.0 = 360°）
            duration: 动画持续时间（秒）
            curve: 缓动曲线（None 使用 ease_out）
            child: 子组件
        """
        self._target_turns = turns
        super().__init__(duration=duration, curve=curve, child=child, **kwargs)
        self._turns_anim = Tween(turns, turns).animate(self._curved)

    @property
    def _anim_listeners(self):
        return [self._turns_anim]

    @property
    def turns(self) -> float:
        return self._target_turns

    @turns.setter
    def turns(self, value: float):
        if not hasattr(self, "_turns_anim"):
            self._target_turns = value
            return
        if value == self._target_turns:
            return
        current = self._turns_anim.value
        self._target_turns = value
        self._turns_anim.dispose()
        self._turns_anim = Tween(current, value).animate(self._curved)
        self._turns_anim.add_listener(self._on_animation_changed)
        self._start_animation()

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return
        turns = self._turns_anim.value

        # 局部坐标模型：translate 到自身相对父级的位置
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        if turns == 0:
            self._child.render(ctx)
        else:
            w, h = self._intrinsic_size
            # 局部坐标：旋转 pivot 为组件局部中心 (w/2, h/2)
            cx = w / 2
            cy = h / 2
            ctx.save()
            ctx.translate(cx, cy)
            ctx.rotate(turns * 360)
            ctx.translate(-cx, -cy)
            self._child.render(ctx)
            ctx.restore()
        ctx.restore()
