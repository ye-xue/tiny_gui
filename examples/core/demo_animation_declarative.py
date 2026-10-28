"""
声明式动画演示

Part 1 — AnimatedProps 属性驱动隐式动画
  包裹效果/容器组件，属性目标变化时自动执行动画：
  - opacity：透明度动画
  - dx/dy：位移动画
  - scale_x/scale_y：缩放动画
  - preferred_width/preferred_height/bg_color：尺寸/颜色动画
  - Align.alignment：对齐位置动画
  - Padding.padding：内边距动画
  - Transform.rotation：旋转动画

Part 2 — 过渡动画（AnimatedProps 组合，替代已废弃的 *Transition 组件）
  - 淡入淡出：AnimatedProps(opacity) + Opacity
  - 缩放出现/消失：AnimatedProps(scale_x/scale_y) + Transform
  - 滑动出现/消失：AnimatedProps(dx/dy) + Transform

Part 3 — 合成层动画
  统一使用 AnimatedProps 包裹效果组件：
  - Opacity：透明度呼吸 0.2 ↔ 1.0
  - Transform：旋转 0° → 360°
  - ClipRect：水平揭示（reveal）
"""

from tiny_gui import Button, Column, Container, ListView, Padding, Row, SizedBox, Text, Window
from tiny_gui.core import Color, Font, Rect
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.ui.display.animated_props import AnimatedProps
from tiny_gui.ui.effects import ClipRect, Opacity, Transform
from tiny_gui.ui.layouts.align import Align, Alignment


def _hex_color(hex_str: str) -> Color:
    hex_str = hex_str.lstrip("#")
    return Color.from_rgb(
        int(hex_str[0:2], 16),
        int(hex_str[2:4], 16),
        int(hex_str[4:6], 16),
    )


class _ColorBox(Column):
    def __init__(self, color, text, width=100, height=40, font_size=10):
        super().__init__()
        self._box_color = color
        self._box_text = text
        self._w = width
        self._h = height
        self._font_size = font_size

    def get_preferred_size(self):
        return (self._w, self._h)

    def render(self, ctx):
        # 局部坐标模型：paint() 已 translate 到自身位置，render 只绘制局部 (0,0)
        c = _hex_color(self._box_color)
        ctx.draw_rectangle(Rect(0, 0, self._w, self._h), fill_color=c)
        font = Font("Segoe UI", self._font_size, weight=700)
        ctx.draw_text(
            self._box_text,
            Rect(5, 10, self._w - 10, 22),
            font=font,
            color=Color.from_rgb(255, 255, 255),
        )


# ═══════════════════════════════════════════════════════════
#  Part 1: AnimatedProps 属性驱动隐式动画
# ═══════════════════════════════════════════════════════════


class ImplicitAnimDemo(Column):
    def __init__(self):
        super().__init__()
        self._anim_opacity = AnimatedProps(
            opacity=1.0,
            duration=0.5,
            child=Opacity(child=_ColorBox("#409eff", "Opacity")),
        )
        self._anim_position = AnimatedProps(
            dx=0,
            dy=0,
            duration=0.5,
            child=Transform(child=_ColorBox("#67c23a", "Position")),
        )
        self._anim_scale = AnimatedProps(
            scale_x=1.0,
            scale_y=1.0,
            duration=0.5,
            child=Transform(child=_ColorBox("#e6a23c", "Scale")),
        )
        self._anim_container = AnimatedProps(
            preferred_width=100,
            preferred_height=40,
            bg_color=Color(64, 158, 255),
            duration=0.5,
            child=Container(
                width=100,
                height=40,
                color=Color(64, 158, 255),
                alignment="center",
                child=Text("Container", font_size=10, bold=True),
            ),
        )
        self._anim_align = AnimatedProps(
            alignment=Alignment(-1.0, -1.0),
            duration=0.5,
            child=Align(
                alignment=Alignment(-1.0, -1.0),
                child=Container(width=60, height=30, color=Color(64, 158, 255)),
            ),
        )
        self._anim_padding = AnimatedProps(
            padding=(5, 5, 5, 5),
            duration=0.5,
            child=Padding(
                padding=(5, 5, 5, 5),
                child=Container(width=120, height=30, color=Color(103, 194, 58)),
            ),
        )
        self._anim_rotation = AnimatedProps(
            rotation=0,
            duration=0.5,
            child=Transform(
                rotation=0,
                child=Container(width=40, height=40, color=Color(230, 162, 60)),
            ),
        )
        self._children = [
            self._anim_opacity,
            self._anim_position,
            self._anim_scale,
            self._anim_container,
            self._anim_align,
            self._anim_padding,
            self._anim_rotation,
        ]
        for c in self._children:
            c.parent = self

    def toggle_animations(self):
        opacity_target = self._anim_opacity.targets["opacity"]
        self._anim_opacity.update(opacity=0.3 if opacity_target > 0.5 else 1.0)

        dx_target = self._anim_position.targets["dx"]
        self._anim_position.update(dx=80 if dx_target < 40 else 0)

        scale_target = self._anim_scale.targets["scale_x"]
        self._anim_scale.update(
            scale_x=1.5 if scale_target < 1.2 else 1.0,
            scale_y=1.5 if scale_target < 1.2 else 1.0,
        )

        width_target = self._anim_container.targets["preferred_width"]
        if width_target < 120:
            self._anim_container.update(
                preferred_width=200,
                preferred_height=60,
                bg_color=Color(230, 162, 60),
            )
        else:
            self._anim_container.update(
                preferred_width=100,
                preferred_height=40,
                bg_color=Color(64, 158, 255),
            )

        align_target = self._anim_align.targets["alignment"]
        self._anim_align.update(
            alignment=Alignment(1.0, 1.0) if align_target == Alignment(-1.0, -1.0) else Alignment(-1.0, -1.0)
        )

        padding_target = self._anim_padding.targets["padding"]
        self._anim_padding.update(
            padding=(30, 20, 30, 20) if padding_target == (5, 5, 5, 5) else (5, 5, 5, 5)
        )

        rotation_target = self._anim_rotation.targets["rotation"]
        self._anim_rotation.update(rotation=90 if rotation_target == 0 else 0)

    def get_preferred_size(self):
        return (450, 360)

    def layout(self, constraints):
        self._intrinsic_size = (450, 360)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=200,
                min_height=0,
                max_height=50,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 200, 50)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


# ═══════════════════════════════════════════════════════════
#  Part 2: 过渡动画 — AnimatedProps 组合
# ═══════════════════════════════════════════════════════════


class TransitionDemo(Column):
    """出现/消失过渡：AnimatedProps 组合驱动 Opacity / Transform（替代已废弃的 *Transition）。"""

    def __init__(self):
        super().__init__()
        self._shown = False
        self._fade = AnimatedProps(
            opacity=0.0,
            duration=0.5,
            child=Opacity(opacity=0.0, child=_ColorBox("#409eff", "Fade", width=120, height=50, font_size=12)),
        )
        self._scale = AnimatedProps(
            scale_x=0.0,
            scale_y=0.0,
            duration=0.5,
            child=Transform(
                scale_x=0.0,
                scale_y=0.0,
                child=_ColorBox("#67c23a", "Scale", width=120, height=50, font_size=12),
            ),
        )
        self._slide_left = AnimatedProps(
            dx=-120.0,
            duration=0.5,
            child=Transform(dx=-120.0, child=_ColorBox("#e6a23c", "Slide Left", width=120, height=50, font_size=12)),
        )
        self._slide_right = AnimatedProps(
            dx=120.0,
            duration=0.5,
            child=Transform(dx=120.0, child=_ColorBox("#f56c6c", "Slide Right", width=120, height=50, font_size=12)),
        )
        self._slide_top = AnimatedProps(
            dy=-50.0,
            duration=0.5,
            child=Transform(dy=-50.0, child=_ColorBox("#909399", "Slide Top", width=120, height=50, font_size=12)),
        )
        self._children = [self._fade, self._scale, self._slide_left, self._slide_right, self._slide_top]
        for c in self._children:
            c.parent = self

    def on_mount(self):
        # 挂载后播放一次进场动画（等价原 Transition 的 visible=True）
        self._shown = True
        self._apply_targets()

    def toggle(self):
        self._shown = not self._shown
        self._apply_targets()

    def _apply_targets(self):
        """切换目标值 → AnimatedProps 自动从当前插值过渡到新目标。"""
        opacity = 1.0 if self._shown else 0.0
        self._fade.update(opacity=opacity)
        self._scale.update(scale_x=opacity, scale_y=opacity)
        self._slide_left.update(dx=0.0 if self._shown else -120.0)
        self._slide_right.update(dx=0.0 if self._shown else 120.0)
        self._slide_top.update(dy=0.0 if self._shown else -50.0)

    def get_preferred_size(self):
        return (450, 300)

    def layout(self, constraints):
        self._intrinsic_size = (450, 300)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=120,
                min_height=0,
                max_height=50,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 120, 50)
            y += 55
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


# ═══════════════════════════════════════════════════════════
#  Part 3: 合成层动画 — AnimatedProps 包裹效果组件
# ═══════════════════════════════════════════════════════════


class CompositingDemo(Column):
    def __init__(self):
        super().__init__()
        self._animating = False

        # Opacity 无限呼吸：repeat=0 + auto_reverse（挂载即自动播放）
        self._opacity_anim = AnimatedProps(
            opacity=0.2,
            duration=1.2,
            repeat=0,
            auto_reverse=True,
            child=Opacity(opacity=1.0, child=_ColorBox("#409eff", "Opacity", width=130, height=45)),
        )
        self._transform_anim = AnimatedProps(
            rotation=0,
            duration=2.0,
            child=Transform(rotation=0, child=_ColorBox("#67c23a", "Transform", width=130, height=45)),
        )
        self._clip_anim = AnimatedProps(
            reveal=1.0,
            duration=1.0,
            child=ClipRect(reveal=1.0, child=_ColorBox("#e6a23c", "ClipRect", width=130, height=45)),
        )

        self._children = [self._opacity_anim, self._transform_anim, self._clip_anim]
        for c in self._children:
            c.parent = self

    def toggle(self):
        if self._animating:
            self._transform_anim.update(rotation=0)
            self._clip_anim.update(reveal=1.0)
        else:
            self._transform_anim.update(rotation=360)
            self._clip_anim.update(reveal=0.0)
        self._animating = not self._animating

    def stop_breath(self):
        self._opacity_anim.stop()

    def get_preferred_size(self):
        return (450, 170)

    def layout(self, constraints):
        self._intrinsic_size = (450, 170)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=130,
                min_height=0,
                max_height=45,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 130, 45)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════


def create_demo_window():
    implicit_demo = ImplicitAnimDemo()
    transition_demo = TransitionDemo()
    compositing_demo = CompositingDemo()

    btn_implicit = Button(
        text="切换属性",
        type="info",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: implicit_demo.toggle_animations(),
    )
    btn_transition = Button(
        text="显示 / 隐藏",
        type="error",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: transition_demo.toggle(),
    )
    btn_compositing = Button(
        text="旋转 / 揭示",
        type="primary",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: compositing_demo.toggle(),
    )
    btn_stop = Button(
        text="停止呼吸",
        type="error",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: compositing_demo.stop_breath(),
    )

    content = Column(
        children=[
            Text(text="Part 1: AnimatedProps 隐式动画", font_size=14, bold=True),
            SizedBox(height=5),
            btn_implicit,
            implicit_demo,
            SizedBox(height=20),
            Text(text="Part 2: Transition 过渡动画", font_size=14, bold=True),
            SizedBox(height=5),
            btn_transition,
            transition_demo,
            SizedBox(height=20),
            Text(text="Part 3: 合成层动画", font_size=14, bold=True),
            SizedBox(height=5),
            Row(children=[btn_compositing, btn_stop], spacing=8),
            compositing_demo,
        ],
        spacing=10,
    )

    window = Window(
        title="Declarative Animation Demo",
        width=500,
        height=700,
    )
    window.add_child(ListView(padding=15, child=content))
    return window


def main():
    print("=" * 60)
    print("声明式动画演示")
    print("=" * 60)
    print()
    print("Part 1: AnimatedProps — 属性目标变化时自动动画")
    print("  透明度 / 位移 / 缩放 / 尺寸颜色 / 对齐 / 内边距 / 旋转")
    print("  点击「切换属性」触发属性变化")
    print()
    print("Part 2: 过渡动画 — AnimatedProps 组合（淡入淡出/缩放/滑动）")
    print("  点击「显示 / 隐藏」切换")
    print()
    print("Part 3: 合成层动画 — AnimatedProps 包裹效果组件")
    print("  Opacity 自动呼吸（repeat 循环）；按钮触发 Transform 旋转 / ClipRect 揭示")
    print()

    create_demo_window().run()


if __name__ == "__main__":
    main()
