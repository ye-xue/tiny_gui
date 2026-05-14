"""
演示动画系统：AnimationController / Tween / Curve / AnimationGroup / Transition

展示：
1. AnimationController + Curve 控制进度
2. Tween 值补间
3. ParallelAnimationGroup / SequentialAnimationGroup
4. FadeTransition / ScaleTransition / SlideTransition
"""

import time
from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.core.animation import (
    AnimationController, AnimationFrame,
    Curves, Tween, ColorTween,
    ParallelAnimationGroup, SequentialAnimationGroup,
)
from tiny_gui.ui.display.transition import FadeTransition, ScaleTransition, SlideTransition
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
    """带动画的方块 — 使用 AnimationController + Tween"""

    def __init__(self, label="Box", curve=None):
        super().__init__()
        self._label = label
        self._curve = curve or Curves.ease_out
        self._controller = AnimationController(duration=1.5, curve=self._curve)
        self._x_tween = Tween(50, 350)
        self._color_tween = ColorTween("#409eff", "#e6a23c")
        self._animating = False

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
        self._controller.forward()
        self._animating = True

    def unmount(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._controller)
        super().unmount()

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
        progress = self._controller.value
        x = self._x_tween.lerp(progress)
        color = self._color_tween.lerp(progress)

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
        self._controllers = [AnimationController(duration=0.8, curve=Curves.ease_out) for _ in range(3)]
        self._parallel_group = ParallelAnimationGroup(self._controllers)
        self._seq_group = SequentialAnimationGroup([
            AnimationController(duration=0.6, curve=Curves.ease_out),
            AnimationController(duration=0.6, curve=Curves.ease_in),
            AnimationController(duration=0.6, curve=Curves.ease_in_out),
        ])
        self._mode = 'parallel'

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._parallel_group)
            window.animation_manager.register(self._seq_group)
        self._parallel_group.start()
        self._mode = 'parallel'

    def on_mount(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def unmount(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.unregister(self._parallel_group)
            window.animation_manager.unregister(self._seq_group)
        super().unmount()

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
            for i, ctrl in enumerate(self._controllers):
                progress = ctrl.value
                w = int(60 + 300 * progress)
                c = _hex_color(colors[i])
                rect = Rect(self.x + 20, y_base + i * 30, w, 22)
                ctx.draw_rectangle(rect, fill_color=c)
        else:
            for i, ctrl in enumerate(self._seq_group.animations):
                progress = ctrl.value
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
        for child in self._children:
            child.render(ctx, bg_rect)


class AnimationDemo(Column):
    """动画系统总演示"""

    def __init__(self):
        super().__init__()
        self._box1 = AnimatedBox("EaseOut", Curves.ease_out)
        self._box2 = AnimatedBox("EaseInOut", Curves.ease_in_out)
        self._box3 = AnimatedBox("Elastic-ish", Curves.fast_out_slow_in)
        self._group_demo = GroupDemo()
        self._transition_demo = TransitionDemo()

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
        self._btn_row = Row(
            children=[
                self._btn_toggle_boxes,
                self._btn_parallel,
                self._btn_sequential,
                self._btn_toggle_transitions,
            ],
            spacing=8,
        )

        self._all_children = [
            self._btn_row,
            self._box1, self._box2, self._box3,
            self._group_demo, self._transition_demo,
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

    def get_preferred_size(self):
        return (500, 720)

    def layout(self, constraints):
        self._intrinsic_size = (500, 720)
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
            (40, "AnimationController + Tween + Curve"),
            (310, "AnimationGroup (Parallel / Sequential)"),
            (440, "Transition (Fade / Scale / Slide)"),
        ]
        for y_off, title in sections:
            text_rect = Rect(self.x + 15, self.y + y_off, 400, 22)
            ctx.draw_text(title, text_rect, font=font, color=muted)

        for child in self._all_children:
            child.render(ctx)


def main():
    print("=" * 60)
    print("动画系统演示")
    print("=" * 60)
    print()
    print("功能展示：")
    print("  1. AnimationController + Tween + Curve — 方块移动 + 颜色渐变")
    print("  2. AnimationGroup — 并行动画 / 顺序动画")
    print("  3. Transition — FadeTransition / ScaleTransition / SlideTransition")
    print()

    window = Window(
        title="Animation System Demo",
        width=560,
        height=780,
    )

    demo = AnimationDemo()
    window.add_child(demo)

    print("运行窗口...")
    window.run()
    print("窗口已关闭")


if __name__ == "__main__":
    main()