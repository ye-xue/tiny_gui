"""
显式动画演示

Part 1 — AnimationController 三层架构
  AnimationController → CurvedAnimation → Tween.animate() → render()
  - 不同缓动曲线（EaseOut / EaseInOut / FastOutSlowIn）
  - forward / reverse 切换
  - Tween 数值插值 + ColorTween 颜色插值

Part 2 — AnimationGroup 动画组
  - ParallelAnimationGroup：所有动画同时播放
  - SequentialAnimationGroup：动画依次播放

Part 3 — TweenSequence 多段补间
  - TweenSequence：按权重串联多段 Tween
  - FlippedTweenSequence：反向播放
  - ColorTween 多段颜色过渡
"""

from tiny_gui import Button, Column, Row, SizedBox, Text, Window
from tiny_gui.core import Color, Font, Rect
from tiny_gui.core.animation import (
    AnimationController,
    ColorTween,
    CurvedAnimation,
    Curves,
    FlippedTweenSequence,
    ParallelAnimationGroup,
    SequentialAnimationGroup,
    Tween,
    TweenSequence,
)


def _hex_color(hex_str) -> Color:
    # Color.from_hex 同时接受 hex 字符串与 Color 对象（ColorTween 插值结果为 Color）
    return Color.from_hex(hex_str)


# ═══════════════════════════════════════════════════════════
#  Part 1: AnimationController 三层架构
# ═══════════════════════════════════════════════════════════


class AnimatedBox(Column):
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
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._controller)
        self._controller.forward()
        self._animating = True
        self._x_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._x_anim.remove_listener(self._on_animation_changed)
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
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
        self._ensure_running()

    def _ensure_running(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._controller)
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def layout(self, constraints):
        # 无子组件的 Column 会返回 (0,0)，必须自行布局：首选尺寸受约束钳制
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def get_preferred_size(self):
        return (450, 90)

    def render(self, ctx):
        # 局部坐标模型：paint() 已 translate 到自身位置，render 只绘制局部 (0,0)
        x = self._x_anim.value
        color = self._color_anim.value
        progress = self._curved.value

        c = _hex_color(color)
        rect = Rect(x, 10, 60, 60)
        ctx.draw_rectangle(rect, fill_color=c)

        font = Font("Segoe UI", 11)
        label_rect = Rect(10, 30, 200, 20)
        ctx.draw_text(f"{self._label} ({progress:.2f})", label_rect, font=font, color=Color.from_rgb(80, 80, 80))


# ═══════════════════════════════════════════════════════════
#  Part 2: AnimationGroup 动画组
# ═══════════════════════════════════════════════════════════


class GroupDemo(Column):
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
        self._mode = "parallel"

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._parallel_group)
            window.animation_manager.register(self._seq_group)
        self._parallel_group.start()
        self._mode = "parallel"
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
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.unregister(self._parallel_group)
            window.animation_manager.unregister(self._seq_group)
        super().unmount()

    def _on_animation_changed(self):
        self.request_repaint()

    def start_parallel(self):
        self._mode = "parallel"
        self._seq_group.stop()
        self._parallel_group.start()
        self._ensure_running(self._parallel_group)

    def start_sequential(self):
        self._mode = "sequential"
        self._parallel_group.stop()
        self._seq_group.start()
        self._ensure_running(self._seq_group)

    def _ensure_running(self, group=None):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            if group:
                window.animation_manager.register(group)
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def layout(self, constraints):
        # 无子组件的 Column 会返回 (0,0)，必须自行布局：首选尺寸受约束钳制
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def get_preferred_size(self):
        return (450, 150)

    def render(self, ctx):
        # 局部坐标模型：paint() 已 translate 到自身位置，render 只绘制局部 (0,0)
        colors = ["#409eff", "#67c23a", "#e6a23c"]
        labels = ["EaseOut", "EaseIn", "EaseInOut"]
        y_base = 10

        font = Font("Segoe UI", 11)
        mode_label = "并行 (Parallel)" if self._mode == "parallel" else "顺序 (Sequential)"
        ctx.draw_text(mode_label, Rect(20, -5, 200, 20), font=font, color=Color.from_rgb(80, 80, 80))

        curved_list = self._curved_list if self._mode == "parallel" else self._seq_curved
        for i, curved in enumerate(curved_list):
            progress = curved.value
            w = int(60 + 300 * progress)
            c = _hex_color(colors[i])
            rect = Rect(20, y_base + i * 35, w, 22)
            ctx.draw_rectangle(rect, fill_color=c)
            ctx.draw_text(
                labels[i],
                Rect(25, y_base + i * 35 + 2, 80, 18),
                font=Font("Segoe UI", 10),
                color=Color.from_rgb(255, 255, 255),
            )


# ═══════════════════════════════════════════════════════════
#  Part 3: TweenSequence 多段补间
# ═══════════════════════════════════════════════════════════


class TweenSequenceDemo(Column):
    """
    演示 TweenSequence 的多段补间动画

    三段动画按权重串联：
      0→100 (权重0.3) → 100→200 (权重0.4) → 200→50 (权重0.3)
    """

    def __init__(self):
        super().__init__()
        self._controller = AnimationController(duration=2.0)
        self._curved = CurvedAnimation(self._controller, Curves.ease_in_out)

        # 多段 Tween 串联
        self._sequence = TweenSequence(
            [
                (Tween(0.0, 100.0), 0.3),  # 前 30%: 0→100
                (Tween(100.0, 200.0), 0.4),  # 中 40%: 100→200
                (Tween(200.0, 50.0), 0.3),  # 后 30%: 200→50
            ]
        )
        self._seq_anim = self._sequence.animate(self._curved)

        # 颜色也用多段
        self._color_seq = TweenSequence(
            [
                (ColorTween("#409eff", "#67c23a"), 0.3),
                (ColorTween("#67c23a", "#e6a23c"), 0.4),
                (ColorTween("#e6a23c", "#f56c6c"), 0.3),
            ]
        )
        self._color_anim = self._color_seq.animate(self._curved)

        # 反向序列
        self._flipped = FlippedTweenSequence(
            [
                (Tween(0.0, 100.0), 0.3),
                (Tween(100.0, 200.0), 0.4),
                (Tween(200.0, 50.0), 0.3),
            ]
        )
        self._flipped_anim = self._flipped.animate(self._curved)

        self._animating = False

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._controller)
        self._seq_anim.add_listener(self._on_animation_changed)
        self._color_anim.add_listener(self._on_animation_changed)

    def unmount(self):
        self._seq_anim.remove_listener(self._on_animation_changed)
        self._color_anim.remove_listener(self._on_animation_changed)
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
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
        self._ensure_running()

    def _ensure_running(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._controller)
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def layout(self, constraints):
        # 无子组件的 Column 会返回 (0,0)，必须自行布局：首选尺寸受约束钳制
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def get_preferred_size(self):
        return (450, 120)

    def render(self, ctx):
        # 局部坐标模型：paint() 已 translate 到自身位置，render 只绘制局部 (0,0)
        progress = self._curved.value
        value = self._seq_anim.value
        flipped_value = self._flipped_anim.value
        color = self._color_anim.value

        # 正向序列条
        bar_x = 20
        bar_y = 10
        bar_w = 400
        bar_h = 25

        # 背景
        ctx.draw_rectangle(Rect(bar_x, bar_y, bar_w, bar_h), fill_color=Color.from_rgb(240, 240, 240))
        # 进度条
        fill_w = int(bar_w * progress)
        if fill_w > 0:
            ctx.draw_rectangle(Rect(bar_x, bar_y, fill_w, bar_h), fill_color=_hex_color(color))

        font = Font("Segoe UI", 10)
        ctx.draw_text(
            f"Sequence: {value:.1f}  (progress: {progress:.2f})",
            Rect(bar_x + 5, bar_y + 5, 300, 18),
            font=font,
            color=Color.from_rgb(255, 255, 255),
        )

        # 反向序列条
        bar_y2 = bar_y + 40
        ctx.draw_rectangle(Rect(bar_x, bar_y2, bar_w, bar_h), fill_color=Color.from_rgb(240, 240, 240))
        fill_w2 = int(bar_w * (1 - progress))
        if fill_w2 > 0:
            ctx.draw_rectangle(Rect(bar_x, bar_y2, fill_w2, bar_h), fill_color=Color.from_rgb(144, 147, 153))

        ctx.draw_text(
            f"Flipped: {flipped_value:.1f}  (progress: {1 - progress:.2f})",
            Rect(bar_x + 5, bar_y2 + 5, 300, 18),
            font=font,
            color=Color.from_rgb(255, 255, 255),
        )

        # 段标注
        label_y = bar_y + 85
        ctx.draw_text(
            "0→100 (30%)  →  100→200 (40%)  →  200→50 (30%)",
            Rect(bar_x, label_y, 400, 18),
            font=font,
            color=Color.from_rgb(120, 120, 120),
        )


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════


def create_demo_window():
    box1 = AnimatedBox("EaseOut", Curves.ease_out)
    box2 = AnimatedBox("EaseInOut", Curves.ease_in_out)
    box3 = AnimatedBox("FastOutSlowIn", Curves.fast_out_slow_in)

    btn_toggle = Button(
        text="播放 / 反转",
        type="primary",
        on_click=lambda: [box1.toggle(), box2.toggle(), box3.toggle()],
    )

    group_demo = GroupDemo()

    btn_parallel = Button(
        text="并行",
        type="success",
        on_click=lambda: group_demo.start_parallel(),
    )
    btn_sequential = Button(
        text="顺序",
        type="warning",
        on_click=lambda: group_demo.start_sequential(),
    )

    seq_demo = TweenSequenceDemo()
    btn_seq = Button(
        text="播放 / 反转",
        type="primary",
        on_click=lambda: seq_demo.toggle(),
    )

    content = Column(
        children=[
            Text(text="Part 1: AnimationController 三层架构", font_size=14, bold=True),
            SizedBox(height=5),
            btn_toggle,
            box1,
            box2,
            box3,
            SizedBox(height=30),
            Text(text="Part 2: AnimationGroup 动画组", font_size=14, bold=True),
            SizedBox(height=5),
            Row(children=[btn_parallel, btn_sequential], spacing=8),
            group_demo,
            SizedBox(height=30),
            Text(text="Part 3: TweenSequence 多段补间", font_size=14, bold=True),
            SizedBox(height=5),
            btn_seq,
            seq_demo,
        ],
        spacing=10,
    )

    window = Window(
        title="Explicit Animation Demo",
        width=500,
        height=800,
    )
    window.add_child(content)
    return window


def main():
    print("=" * 60)
    print("显式动画演示")
    print("=" * 60)
    print()
    print("Part 1: AnimationController 三层架构")
    print("  AnimationController → CurvedAnimation → Tween.animate()")
    print("  点击「播放 / 反转」切换 forward / reverse")
    print()
    print("Part 2: AnimationGroup 动画组")
    print("  点击「并行」— 所有动画同时播放")
    print("  点击「顺序」— 动画依次播放")
    print()
    print("Part 3: TweenSequence 多段补间")
    print("  点击「播放 / 反转」切换方向")
    print()

    create_demo_window().run()


if __name__ == "__main__":
    main()
