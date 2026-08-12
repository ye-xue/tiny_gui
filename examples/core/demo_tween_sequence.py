"""
TweenSequence & 新隐式动画演示

Part 1 — TweenSequence 多段补间串联
  将多个 Tween 按权重串联，整体进度 0→1 时依次经过各段
  - 基本用法：不同权重的 Tween 串联
  - FlippedTweenSequence：反向播放
  - 与 AnimationController 配合驱动

Part 2 — 新隐式动画组件
  - AnimatedAlign：对齐位置动画
  - AnimatedPadding：内边距动画
  - AnimatedRotation：旋转动画
"""

from tiny_gui import Window, Column, Row, Text, Button, SizedBox
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.core.animation import (
    AnimationController,
    CurvedAnimation,
    Curves,
    Tween,
    ColorTween,
    TweenSequence,
    FlippedTweenSequence,
)
from tiny_gui.ui.display.implicit_animations import (
    AnimatedAlign,
    AnimatedPadding,
    AnimatedRotation,
    AnimatedContainer,
)
from tiny_gui.core import Rect, Color, Font


def _hex_color(hex_str) -> Color:
    # Color.from_hex 同时接受 hex 字符串与 Color 对象（ColorTween 序列插值结果为 Color）
    return Color.from_hex(hex_str)


# ═══════════════════════════════════════════════════════════
#  Part 1: TweenSequence 多段补间串联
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
#  Part 2: 新隐式动画组件
# ═══════════════════════════════════════════════════════════


class NewImplicitDemo(Column):
    """
    演示 AnimatedAlign / AnimatedPadding / AnimatedRotation
    """

    def __init__(self):
        super().__init__()
        self._toggle_state = False

        # AnimatedAlign: 对齐位置动画
        self._align = AnimatedAlign(
            alignment=(0.0, 0.0),
            duration=0.5,
            child=AnimatedContainer(
                width=60,
                height=30,
                color=Color(64, 158, 255),
                duration=0.5,
            ),
        )

        # AnimatedPadding: 内边距动画
        self._padding = AnimatedPadding(
            padding=(5, 5, 5, 5),
            duration=0.5,
            child=AnimatedContainer(
                width=120,
                height=30,
                color=Color(103, 194, 58),
                duration=0.5,
            ),
        )

        # AnimatedRotation: 旋转动画
        self._rotation = AnimatedRotation(
            turns=0.0,
            duration=0.5,
            child=AnimatedContainer(
                width=60,
                height=60,
                color=Color(230, 162, 60),
                duration=0.5,
            ),
        )

        self._children = [self._align, self._padding, self._rotation]
        for c in self._children:
            c.parent = self

    def toggle(self):
        self._toggle_state = not self._toggle_state
        if self._toggle_state:
            self._align.alignment = (1.0, 1.0)
            self._padding.padding = (30, 20, 30, 20)
            self._rotation.turns = 0.25  # 90°
        else:
            self._align.alignment = (0.0, 0.0)
            self._padding.padding = (5, 5, 5, 5)
            self._rotation.turns = 0.0

    def get_preferred_size(self):
        return (450, 250)

    def layout(self, constraints):
        self._intrinsic_size = (450, 250)
        self.width, self.height = self._intrinsic_size

        # AnimatedAlign 区域
        align_constraints = BoxConstraints(
            min_width=0,
            max_width=400,
            min_height=0,
            max_height=70,
        )
        self._align.layout(align_constraints)
        self._align.set_bounds_internal(20, 10, 400, 70)

        # AnimatedPadding 区域
        pad_constraints = BoxConstraints(
            min_width=0,
            max_width=400,
            min_height=0,
            max_height=80,
        )
        self._padding.layout(pad_constraints)
        self._padding.set_bounds_internal(20, 90, 400, 80)

        # AnimatedRotation 区域
        rot_constraints = BoxConstraints(
            min_width=0,
            max_width=400,
            min_height=0,
            max_height=80,
        )
        self._rotation.layout(rot_constraints)
        self._rotation.set_bounds_internal(20, 180, 400, 80)

        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        # 局部坐标模型：paint() 框架层已 translate 到自身位置，render 只绘制局部坐标
        font = Font("Segoe UI", 9)
        # 标签
        ctx.draw_text(
            "AnimatedAlign: alignment 切换 (0,0) ↔ (1,1)",
            Rect(20, 0, 300, 12),
            font=font,
            color=Color.from_rgb(120, 120, 120),
        )
        ctx.draw_text(
            "AnimatedPadding: padding 切换 (5,5,5,5) ↔ (30,20,30,20)",
            Rect(20, 80, 300, 12),
            font=font,
            color=Color.from_rgb(120, 120, 120),
        )
        ctx.draw_text(
            "AnimatedRotation: turns 切换 0 ↔ 0.25 (90°)",
            Rect(20, 170, 300, 12),
            font=font,
            color=Color.from_rgb(120, 120, 120),
        )

        for child in self._children:
            if child.visible:
                child.paint(ctx)


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("TweenSequence & 新隐式动画演示")
    print("=" * 60)
    print()
    print("Part 1: TweenSequence — 多段 Tween 串联")
    print("  将多个 Tween 按权重串联，整体进度 0→1 时依次经过各段")
    print("  点击「播放 / 反转」切换动画方向")
    print()
    print("Part 2: 新隐式动画组件")
    print("  - AnimatedAlign: 对齐位置动画")
    print("  - AnimatedPadding: 内边距动画")
    print("  - AnimatedRotation: 旋转动画")
    print("  点击「切换属性」触发属性变化")
    print()

    seq_demo = TweenSequenceDemo()
    implicit_demo = NewImplicitDemo()

    btn_seq = Button(
        text="播放 / 反转",
        type="primary",
        on_click=lambda: seq_demo.toggle(),
    )
    btn_implicit = Button(
        text="切换属性",
        type="info",
        on_click=lambda: implicit_demo.toggle(),
    )

    content = Column(
        children=[
            Text(text="Part 1: TweenSequence 多段补间串联", font_size=14, bold=True),
            SizedBox(height=5),
            btn_seq,
            seq_demo,
            SizedBox(height=30),
            Text(text="Part 2: 新隐式动画组件", font_size=14, bold=True),
            SizedBox(height=5),
            btn_implicit,
            implicit_demo,
        ],
        spacing=10,
    )

    window = Window(
        title="TweenSequence & New Implicit Animations",
        width=500,
        height=600,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
