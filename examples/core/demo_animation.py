"""
演示 Flutter 风格动画系统

三层架构：
  AnimationController → CurvedAnimation → Animation<T> → AnimatedBuilder / render()

展示：
1. AnimationController + CurvedAnimation + Tween.animate() + AnimatedBuilder
2. ParallelAnimationGroup / SequentialAnimationGroup
3. FadeTransition / ScaleTransition / SlideTransition
4. Opacity / Transform / ClipRect 静态包装器
5. AnimatedOpacity / AnimatedPositioned / AnimatedScale / AnimatedContainer 隐式动画
"""

import time
from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.core.animation import (
    AnimationController, CurvedAnimation, Animation,
    Curves, Tween, ColorTween,
    ParallelAnimationGroup, SequentialAnimationGroup,
)
from tiny_gui.ui.display.transition import FadeTransition, ScaleTransition, SlideTransition
from tiny_gui.ui.display.animated_builder import AnimatedBuilder
from tiny_gui.ui.display.compositing import Opacity, Transform, ClipRect
from tiny_gui.ui.display.implicit_animations import (
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,
)
from tiny_gui.platform.rendering import Rect, Color, Font
from tiny_gui.theme import DesignTokens


def _hex_color(hex_str: str) -> Color:
    hex_str = hex_str.lstrip('#')
    return Color.from_rgb(
        int(hex_str[0:2], 16),
        int(hex_str[2:4], 16),
        int(hex_str[4:6], 16),
    )


class AnimatedBox(Column):
    """带动画的方块 — 使用三层架构 + AnimatedBuilder"""

    def __init__(self, label="Box", curve=None):
        super().__init__()
        self._label = label
        self._curve = curve or Curves.ease_out
        self._controller = AnimationController(duration=1.5)
        self._curved = CurvedAnimation(self._controller, self._curve)
        self._x_anim = Tween(50.0, 350.0).animate(self._curved)
        self._color_anim = ColorTween("#409eff", "#e6a23c").animate(self._curved)
        self._animating = False

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
        self._controller.forward()
        self._animating = True
        self._x_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._x_anim.remove_listener(self._on_animation_changed)
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._controller)
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def toggle(self):
        if self._animating:
            self._controller.reverse()
        else:
            self._controller.forward()
        self._animating = not self._animating
        self._restart_animation_manager()

    def _restart_animation_manager(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def get_preferred_size(self):
        return (450, 80)

    def render(self, ctx, bg_rect=None):
        x = self._x_anim.value
        color = self._color_anim.value
        progress = self._curved.value

        c = _hex_color(color)
        rect = Rect(self.x + x, self.y + 10, 60, 60)
        ctx.draw_rectangle(rect, fill_color=c)

        font = Font("Segoe UI", 11)
        label_rect = Rect(self.x + 10, self.y + 30, 200, 20)
        ctx.draw_text(f"{self._label} ({progress:.2f})", label_rect, font=font,
                      color=Color.from_rgb(80, 80, 80))


class GroupDemo(Column):
    """动画组演示 — 并行 + 顺序"""

    def __init__(self):
        super().__init__()
        self._controllers = [AnimationController(duration=0.8) for _ in range(3)]
        self._curved_list = [CurvedAnimation(ctrl, Curves.ease_out) for ctrl in self._controllers]
        self._parallel_group = ParallelAnimationGroup(self._controllers)
        self._seq_controllers = [
            AnimationController(duration=0.6),
            AnimationController(duration=0.6),
            AnimationController(duration=0.6),
        ]
        self._seq_curved = [
            CurvedAnimation(self._seq_controllers[0], Curves.ease_out),
            CurvedAnimation(self._seq_controllers[1], Curves.ease_in),
            CurvedAnimation(self._seq_controllers[2], Curves.ease_in_out),
        ]
        self._seq_group = SequentialAnimationGroup(self._seq_controllers)
        self._mode = 'parallel'

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._parallel_group)
            window.animation_manager.register(self._seq_group)
        self._parallel_group.start()
        self._mode = 'parallel'
        for curved in self._curved_list:
            curved.add_listener(self._on_animation_changed)
        for curved in self._seq_curved:
            curved.add_listener(self._on_animation_changed)

    def unmount(self):
        for curved in self._curved_list:
            curved.remove_listener(self._on_animation_changed)
        for curved in self._seq_curved:
            curved.remove_listener(self._on_animation_changed)
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._parallel_group)
            window.animation_manager.unregister(self._seq_group)
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def on_mount(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def start_parallel(self):
        self._mode = 'parallel'
        self._seq_group.stop()
        self._parallel_group.start()
        self._restart_animation_manager()

    def start_sequential(self):
        self._mode = 'sequential'
        self._parallel_group.stop()
        self._seq_group.start()
        self._restart_animation_manager()

    def _restart_animation_manager(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def get_preferred_size(self):
        return (450, 120)

    def render(self, ctx, bg_rect=None):
        colors = ["#409eff", "#67c23a", "#e6a23c"]
        y_base = self.y + 20

        if self._mode == 'parallel':
            for i, curved in enumerate(self._curved_list):
                progress = curved.value
                w = int(60 + 300 * progress)
                c = _hex_color(colors[i])
                rect = Rect(self.x + 20, y_base + i * 30, w, 22)
                ctx.draw_rectangle(rect, fill_color=c)
        else:
            for i, curved in enumerate(self._seq_curved):
                progress = curved.value
                w = int(60 + 300 * progress)
                c = _hex_color(colors[i])
                rect = Rect(self.x + 20, y_base + i * 30, w, 22)
                ctx.draw_rectangle(rect, fill_color=c)


class TransitionDemo(Column):
    """过渡动画演示"""

    def __init__(self):
        super().__init__()
        self._visible = True
        self._fade = FadeTransition(
            visible=True, duration=0.5,
            child=self._make_box("#409eff", "Fade")
        )
        self._scale = ScaleTransition(
            visible=True, duration=0.5,
            child=self._make_box("#67c23a", "Scale")
        )
        self._slide = SlideTransition(
            visible=True, direction='left', duration=0.5,
            child=self._make_box("#e6a23c", "Slide")
        )
        self._children = [self._fade, self._scale, self._slide]
        for c in self._children:
            c.parent = self

    def _make_box(self, color, text):
        box = Column()
        box._box_color = color
        box._box_text = text

        def render_box(self_inner, ctx, bg_rect=None):
            c = _hex_color(self_inner._box_color)
            rect = Rect(self_inner.x, self_inner.y, 120, 50)
            ctx.draw_rectangle(rect, fill_color=c)
            font = Font("Segoe UI", 12, weight=700)
            text_rect = Rect(self_inner.x + 10, self_inner.y + 14, 100, 22)
            ctx.draw_text(self_inner._box_text, text_rect, font=font,
                          color=Color.from_rgb(255, 255, 255))

        box.render = render_box.__get__(box, Column)
        box.get_preferred_size = lambda: (120, 50)
        return box

    def toggle(self):
        self._visible = not self._visible
        self._fade.visible = self._visible
        self._scale.visible = self._visible
        self._slide.visible = self._visible
        self._restart_animation_manager()

    def _restart_animation_manager(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def on_mount(self):
        self._fade.visible = False
        self._scale.visible = False
        self._slide.visible = False
        self._fade.visible = True
        self._scale.visible = True
        self._slide.visible = True
        self._restart_animation_manager()

    def get_preferred_size(self):
        return (450, 180)

    def layout(self, constraints):
        self._intrinsic_size = (450, 180)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=120,
                min_height=0, max_height=50,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 120, 50)
            y += 55
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


class CompositingDemo(Column):
    """合成层包装器演示 — Opacity / Transform / ClipRect"""

    def __init__(self):
        super().__init__()
        self._opacity_box = Opacity(
            opacity=0.5,
            child=self._make_color_box("#409eff", "Opacity 0.5"),
        )
        self._transform_box = Transform(
            dx=20, dy=5, rotation=15,
            child=self._make_color_box("#67c23a", "Transform"),
        )
        self._clip_box = ClipRect(
            child=self._make_color_box("#e6a23c", "ClipRect (long text that gets clipped)"),
        )
        self._children = [self._opacity_box, self._transform_box, self._clip_box]
        for c in self._children:
            c.parent = self

    def _make_color_box(self, color, text):
        box = Column()
        box._box_color = color
        box._box_text = text

        def render_box(self_inner, ctx, bg_rect=None):
            c = _hex_color(self_inner._box_color)
            rect = Rect(self_inner.x, self_inner.y, 130, 45)
            ctx.draw_rectangle(rect, fill_color=c)
            font = Font("Segoe UI", 10, weight=700)
            text_rect = Rect(self_inner.x + 5, self_inner.y + 12, 120, 22)
            ctx.draw_text(self_inner._box_text, text_rect, font=font,
                          color=Color.from_rgb(255, 255, 255))

        box.render = render_box.__get__(box, Column)
        box.get_preferred_size = lambda: (130, 45)
        return box

    def get_preferred_size(self):
        return (450, 170)

    def layout(self, constraints):
        self._intrinsic_size = (450, 170)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=130,
                min_height=0, max_height=45,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 130, 45)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


class ImplicitAnimDemo(Column):
    """隐式动画演示 — AnimatedOpacity / AnimatedPositioned / AnimatedScale / AnimatedContainer"""

    def __init__(self):
        super().__init__()
        self._anim_opacity = AnimatedOpacity(
            opacity=1.0, duration=0.5,
            child=self._make_color_box("#409eff", "Opacity"),
        )
        self._anim_position = AnimatedPositioned(
            x=0, y=0, duration=0.5,
            child=self._make_color_box("#67c23a", "Position"),
        )
        self._anim_scale = AnimatedScale(
            scale=1.0, duration=0.5,
            child=self._make_color_box("#e6a23c", "Scale"),
        )
        self._anim_container = AnimatedContainer(
            width=100, height=40, color=(64, 158, 255), duration=0.5,
        )
        self._children = [
            self._anim_opacity, self._anim_position,
            self._anim_scale, self._anim_container,
        ]
        for c in self._children:
            c.parent = self

    def _make_color_box(self, color, text):
        box = Column()
        box._box_color = color
        box._box_text = text

        def render_box(self_inner, ctx, bg_rect=None):
            c = _hex_color(self_inner._box_color)
            rect = Rect(self_inner.x, self_inner.y, 100, 40)
            ctx.draw_rectangle(rect, fill_color=c)
            font = Font("Segoe UI", 10, weight=700)
            text_rect = Rect(self_inner.x + 5, self_inner.y + 10, 90, 22)
            ctx.draw_text(self_inner._box_text, text_rect, font=font,
                          color=Color.from_rgb(255, 255, 255))

        box.render = render_box.__get__(box, Column)
        box.get_preferred_size = lambda: (100, 40)
        return box

    def toggle_animations(self):
        self._anim_opacity.opacity = 0.3 if self._anim_opacity.opacity > 0.5 else 1.0
        self._anim_position.x = 80 if self._anim_position.x < 40 else 0
        self._anim_scale.scale = 1.5 if self._anim_scale.scale < 1.2 else 1.0
        if self._anim_container.width < 120:
            self._anim_container.width = 200
            self._anim_container.height = 60
            self._anim_container.color = (230, 162, 60)
        else:
            self._anim_container.width = 100
            self._anim_container.height = 40
            self._anim_container.color = (64, 158, 255)

    def get_preferred_size(self):
        return (450, 200)

    def layout(self, constraints):
        self._intrinsic_size = (450, 200)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=200,
                min_height=0, max_height=60,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 200, 60)
            y += 45
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


class AnimationDemo(Column):
    """动画系统总演示"""

    def __init__(self):
        super().__init__()
        self._box1 = AnimatedBox("EaseOut", Curves.ease_out)
        self._box2 = AnimatedBox("EaseInOut", Curves.ease_in_out)
        self._box3 = AnimatedBox("FastOutSlowIn", Curves.fast_out_slow_in)
        self._group_demo = GroupDemo()
        self._transition_demo = TransitionDemo()
        self._compositing_demo = CompositingDemo()
        self._implicit_demo = ImplicitAnimDemo()

        self._btn_toggle_boxes = Button(
            text="方块动画", type="primary", size="small",
            on_click=lambda: self.toggle_boxes(),
        )
        self._btn_parallel = Button(
            text="并行", type="success", size="small",
            on_click=lambda: self.start_parallel(),
        )
        self._btn_sequential = Button(
            text="顺序", type="warning", size="small",
            on_click=lambda: self.start_sequential(),
        )
        self._btn_toggle_transitions = Button(
            text="过渡动画", type="danger", size="small",
            on_click=lambda: self.toggle_transitions(),
        )
        self._btn_implicit = Button(
            text="隐式动画", type="info", size="small",
            on_click=lambda: self.toggle_implicit(),
        )
        self._btn_row = Row(
            children=[
                self._btn_toggle_boxes,
                self._btn_parallel,
                self._btn_sequential,
                self._btn_toggle_transitions,
                self._btn_implicit,
            ],
            spacing=6,
        )

        self._all_children = [
            self._btn_row,
            self._box1, self._box2, self._box3,
            self._group_demo, self._transition_demo,
            self._compositing_demo, self._implicit_demo,
        ]
        for c in self._all_children:
            c.parent = self
            self._children.append(c)

    def toggle_boxes(self):
        self._box1.toggle()
        self._box2.toggle()
        self._box3.toggle()

    def start_parallel(self):
        self._group_demo.start_parallel()

    def start_sequential(self):
        self._group_demo.start_sequential()

    def toggle_transitions(self):
        self._transition_demo.toggle()

    def toggle_implicit(self):
        self._implicit_demo.toggle_animations()

    def get_preferred_size(self):
        return (500, 1100)

    def layout(self, constraints):
        self._intrinsic_size = (500, 1100)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._all_children:
            pw, ph = child.get_preferred_size()
            child_constraints = BoxConstraints(
                min_width=0, max_width=pw,
                min_height=0, max_height=ph,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(10, y, pw, ph)
            y += ph + 10
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        bg = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        rect = Rect(self.x, self.y, self.width, self.height)
        ctx.draw_rectangle(rect, fill_color=bg)

        font = Font("Segoe UI", 13, weight=700)
        muted = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary))

        sections = [
            (40, "AnimationController + CurvedAnimation + Tween.animate()"),
            (310, "AnimationGroup (Parallel / Sequential)"),
            (440, "Transition (Fade / Scale / Slide)"),
            (630, "Compositing (Opacity / Transform / ClipRect)"),
            (810, "Implicit Animations (AnimatedOpacity / AnimatedPositioned / ...)"),
        ]
        for y_off, title in sections:
            text_rect = Rect(self.x + 15, self.y + y_off, 450, 22)
            ctx.draw_text(title, text_rect, font=font, color=muted)

        for child in self._all_children:
            orig_x, orig_y = child.x, child.y
            child._absolute_x = self._absolute_x + orig_x
            child._absolute_y = self._absolute_y + orig_y
            child.x = child._absolute_x
            child.y = child._absolute_y
            child.render(ctx)
            child.x = orig_x
            child.y = orig_y


def main():
    print("=" * 60)
    print("Flutter 风格动画系统演示")
    print("=" * 60)
    print()
    print("三层架构：")
    print("  AnimationController → CurvedAnimation → Animation<T> → render()")
    print()
    print("功能展示：")
    print("  1. AnimationController + CurvedAnimation + Tween.animate()")
    print("  2. AnimationGroup — 并行动画 / 顺序动画")
    print("  3. Transition — FadeTransition / ScaleTransition / SlideTransition")
    print("  4. Compositing — Opacity / Transform / ClipRect")
    print("  5. Implicit — AnimatedOpacity / AnimatedPositioned / AnimatedScale / AnimatedContainer")
    print()

    window = Window(
        title="Animation System Demo (Flutter-style)",
        width=500,
        height=950,
    )

    demo = AnimationDemo()
    window.add_child(demo)

    print("运行窗口...")
    window.run()
    print("窗口已关闭")


if __name__ == "__main__":
    main()