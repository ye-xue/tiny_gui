"""
AnimatedBuilder — 动画桥接组件

连接动画系统和组件树。监听动画值变化，每帧调用 builder 重建子树。
组件本身不需要知道动画的存在。

用法：
    controller = AnimationController(duration=1.0)
    animated_x = Tween(0, 100).animate(controller)

    AnimatedBuilder(
        animation=controller,
        builder=lambda ctx, child: draw_something(ctx, animated_x.value),
        child=some_static_child,  # 可选，不重建的子组件
    )
"""

from typing import Callable, Optional

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class AnimatedBuilder(Component):
    """
    动画桥接组件

    监听 animation 的值变化，每帧调用 builder 回调重建子树。
    组件树中的其他组件完全不需要知道动画的存在。

    用法：
        AnimatedBuilder(
            animation=controller,
            builder=lambda ctx, child: child.render(ctx),
            child=my_box,
        )

    注意：builder 在渲染阶段调用，不应在其中修改组件布局属性（offset_x/y、width/height 等）。
    位置/尺寸动画应使用 AnimatedPositioned / AnimatedContainer 等布局动画组件。
    """

    def __init__(
        self,
        animation,
        builder: Callable[[IGraphicsContext, Optional[Component]], None],
        child: Component = None,
        **kwargs,
    ):
        """
        Args:
            animation: 动画对象（AnimationController 或 Animation）
            builder: 渲染回调，接收图形上下文和子组件，在每帧动画更新时调用
            child: 可选的子组件
        """
        super().__init__(**kwargs)
        self._animation = animation
        self._builder = builder
        self._child = child
        self._listening = False

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def mount(self):
        super().mount()
        self._start_listening()

    def unmount(self):
        self._stop_listening()
        super().unmount()

    def _start_listening(self):
        if self._listening:
            return
        if hasattr(self._animation, "add_listener"):
            self._animation.add_listener(self._on_animation_changed)
            self._listening = True

    def _stop_listening(self):
        if not self._listening:
            return
        if hasattr(self._animation, "remove_listener"):
            self._animation.remove_listener(self._on_animation_changed)
            self._listening = False

    def _on_animation_changed(self):
        # 不需要 request_repaint：AnimationManager 帧循环已通过 schedule_repaint 驱动持续重绘
        pass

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

    def render(self, ctx: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置
        # builder 在局部坐标系下绘制；child（如有）已通过 set_bounds_internal 定位
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        self._builder(ctx, self._child)
        ctx.restore()
