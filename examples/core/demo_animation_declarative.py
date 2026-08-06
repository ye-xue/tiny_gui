"""
声明式动画演示

Part 1 — Implicit Animation 隐式动画
  属性变化时自动执行动画：
  - AnimatedOpacity：透明度动画
  - AnimatedPositioned：位置动画
  - AnimatedScale：缩放动画
  - AnimatedContainer：尺寸/颜色动画

Part 2 — Transition 过渡动画
  - FadeTransition：淡入淡出
  - ScaleTransition：缩放出现/消失
  - SlideTransition：滑动出现/消失（left/right/top/bottom）

Part 3 — Compositing 合成层动画
  Opacity / Transform / ClipRect 配合 AnimationController 驱动：
  - Opacity：透明度呼吸 0.2 ↔ 1.0
  - Transform：旋转 0° → 360°
  - ClipRect：水平揭示 0% → 100%
"""

from tiny_gui import Window, Column, Row, Text, Button, SizedBox, ListView
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.core.animation import (
    AnimationController,
    CurvedAnimation,
    Curves,
    Tween,
)
from tiny_gui.ui.display.implicit_animations import (
    AnimatedOpacity,
    AnimatedPositioned,
    AnimatedScale,
    AnimatedContainer,
)
from tiny_gui.ui.display.transition import FadeTransition, ScaleTransition, SlideTransition
from tiny_gui.ui.effects import Opacity, Transform, ClipRect
from tiny_gui.core import Rect, Color, Font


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

    def render(self, ctx, bg_rect=None):
        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)
        c = _hex_color(self._box_color)
        ctx.draw_rectangle(Rect(0, 0, self._w, self._h), fill_color=c)
        font = Font("Segoe UI", self._font_size, weight=700)
        ctx.draw_text(
            self._box_text,
            Rect(5, 10, self._w - 10, 22),
            font=font,
            color=Color.from_rgb(255, 255, 255),
        )
        ctx.restore()


# ═══════════════════════════════════════════════════════════
#  Part 1: Implicit Animation 隐式动画
# ═══════════════════════════════════════════════════════════


class ImplicitAnimDemo(Column):
    def __init__(self):
        super().__init__()
        self._anim_opacity = AnimatedOpacity(
            opacity=1.0,
            duration=0.5,
            child=_ColorBox("#409eff", "Opacity"),
        )
        self._anim_position = AnimatedPositioned(
            left=0,
            top=0,
            duration=0.5,
            child=_ColorBox("#67c23a", "Position"),
        )
        self._anim_scale = AnimatedScale(
            scale=1.0,
            duration=0.5,
            child=_ColorBox("#e6a23c", "Scale"),
        )
        self._anim_container = AnimatedContainer(
            width=100,
            height=40,
            color=Color(64, 158, 255),
            duration=0.5,
            child=Text("Container", font_size=10, bold=True),
        )
        self._children = [
            self._anim_opacity,
            self._anim_position,
            self._anim_scale,
            self._anim_container,
        ]
        for c in self._children:
            c.parent = self

    def toggle_animations(self):
        self._anim_opacity.opacity = 0.3 if self._anim_opacity.opacity > 0.5 else 1.0
        self._anim_position.left = 80 if self._anim_position.left < 40 else 0
        self._anim_scale.scale = 1.5 if self._anim_scale.scale < 1.2 else 1.0
        if self._anim_container.width < 120:
            self._anim_container.width = 200
            self._anim_container.height = 60
            self._anim_container.color = Color(230, 162, 60)
        else:
            self._anim_container.width = 100
            self._anim_container.height = 40
            self._anim_container.color = Color(64, 158, 255)

    def get_preferred_size(self):
        return (450, 220)

    def layout(self, constraints):
        self._intrinsic_size = (450, 220)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=200,
                min_height=0,
                max_height=60,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 200, 60)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


# ═══════════════════════════════════════════════════════════
#  Part 2: Transition 过渡动画
# ═══════════════════════════════════════════════════════════


class TransitionDemo(Column):
    def __init__(self):
        super().__init__()
        self._shown = False
        self._fade = FadeTransition(
            visible=False,
            duration=0.5,
            child=_ColorBox("#409eff", "Fade", width=120, height=50, font_size=12),
        )
        self._scale = ScaleTransition(
            visible=False,
            duration=0.5,
            child=_ColorBox("#67c23a", "Scale", width=120, height=50, font_size=12),
        )
        self._slide_left = SlideTransition(
            visible=False,
            direction="left",
            duration=0.5,
            child=_ColorBox("#e6a23c", "Slide Left", width=120, height=50, font_size=12),
        )
        self._slide_right = SlideTransition(
            visible=False,
            direction="right",
            duration=0.5,
            child=_ColorBox("#f56c6c", "Slide Right", width=120, height=50, font_size=12),
        )
        self._slide_top = SlideTransition(
            visible=False,
            direction="top",
            duration=0.5,
            child=_ColorBox("#909399", "Slide Top", width=120, height=50, font_size=12),
        )
        self._children = [self._fade, self._scale, self._slide_left, self._slide_right, self._slide_top]
        for c in self._children:
            c.parent = self

    def on_mount(self):
        self._shown = True
        self._fade.visible = True
        self._scale.visible = True
        self._slide_left.visible = True
        self._slide_right.visible = True
        self._slide_top.visible = True

    def toggle(self):
        self._shown = not self._shown
        self._fade.visible = self._shown
        self._scale.visible = self._shown
        self._slide_left.visible = self._shown
        self._slide_right.visible = self._shown
        self._slide_top.visible = self._shown
        self._ensure_running()

    def _ensure_running(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            if not window.animation_manager._is_running:
                window.animation_manager.start()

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
#  Part 3: Compositing 合成层动画
# ═══════════════════════════════════════════════════════════


class CompositingDemo(Column):
    def __init__(self):
        super().__init__()
        self._animating = False

        self._opacity_ctrl = AnimationController(duration=1.2)
        self._opacity_curved = CurvedAnimation(self._opacity_ctrl, Curves.ease_in_out)
        self._opacity_anim = Tween(0.2, 1.0).animate(self._opacity_curved)
        self._opacity_box = Opacity(
            opacity=0.2,
            child=_ColorBox("#409eff", "Opacity", width=130, height=45),
        )

        self._transform_ctrl = AnimationController(duration=2.0)
        self._transform_curved = CurvedAnimation(self._transform_ctrl, Curves.ease_in_out)
        self._rotation_anim = Tween(0.0, 360.0).animate(self._transform_curved)
        self._transform_box = Transform(
            rotation=0,
            child=_ColorBox("#67c23a", "Transform", width=130, height=45),
        )

        self._clip_ctrl = AnimationController(duration=1.0)
        self._clip_curved = CurvedAnimation(self._clip_ctrl, Curves.ease_out)
        self._clip_anim = Tween(0.0, 1.0).animate(self._clip_curved)
        self._clip_inner = _ColorBox("#e6a23c", "ClipRect", width=130, height=45)
        self._clip_box = ClipRect(child=self._clip_inner)

        self._children = [self._opacity_box, self._transform_box, self._clip_box]
        for c in self._children:
            c.parent = self

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._opacity_ctrl)
            window.animation_manager.register(self._transform_ctrl)
            window.animation_manager.register(self._clip_ctrl)
        self._opacity_anim.add_listener(self._on_animation_changed)
        self._rotation_anim.add_listener(self._on_animation_changed)
        self._clip_anim.add_listener(self._on_animation_changed)
        self._opacity_ctrl.forward()
        self._transform_ctrl.forward()
        self._clip_ctrl.forward()
        self._animating = True

    def unmount(self):
        self._opacity_anim.remove_listener(self._on_animation_changed)
        self._rotation_anim.remove_listener(self._on_animation_changed)
        self._clip_anim.remove_listener(self._on_animation_changed)
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.unregister(self._opacity_ctrl)
            window.animation_manager.unregister(self._transform_ctrl)
            window.animation_manager.unregister(self._clip_ctrl)
        super().unmount()

    def _on_animation_changed(self):
        self._opacity_box.opacity = self._opacity_anim.value
        self._transform_box.rotation = self._rotation_anim.value
        self.request_repaint()

    def toggle(self):
        if self._animating:
            self._opacity_ctrl.reverse()
            self._transform_ctrl.reverse()
            self._clip_ctrl.reverse()
        else:
            self._opacity_ctrl.forward()
            self._transform_ctrl.forward()
            self._clip_ctrl.forward()
        self._animating = not self._animating
        self._ensure_running()

    def _ensure_running(self):
        window = self.get_root_window()
        if window and hasattr(window, "animation_manager"):
            window.animation_manager.register(self._opacity_ctrl)
            window.animation_manager.register(self._transform_ctrl)
            window.animation_manager.register(self._clip_ctrl)
            if not window.animation_manager._is_running:
                window.animation_manager.start()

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
        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        ctx.save()
        ctx.translate(self.offset_x, self.offset_y)

        for child in [self._opacity_box, self._transform_box]:
            if child.visible:
                child.render(ctx)

        clip_progress = self._clip_anim.value
        clip_child = self._clip_box
        if clip_child.visible:
            if clip_progress < 1.0:
                clip_w = int(130 * clip_progress)
                if clip_w >= 1:
                    ctx.save_clip()
                    # 局部坐标：裁剪位置用 clip_child 相对本组件的偏移
                    ctx.clip_rect(clip_child.offset_x, clip_child.offset_y, clip_w, 45)
                    clip_child.render(ctx)
                    ctx.restore_clip()
            else:
                clip_child.render(ctx)

        ctx.restore()


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("声明式动画演示")
    print("=" * 60)
    print()
    print("Part 1: Implicit Animation — 属性变化时自动动画")
    print("  点击「切换属性」触发属性变化")
    print()
    print("Part 2: Transition — 过渡动画（淡入淡出/缩放/滑动）")
    print("  点击「显示 / 隐藏」切换")
    print()
    print("Part 3: Compositing — 合成层动画（透明度/旋转/裁剪）")
    print("  点击「播放 / 反转」切换动画方向")
    print()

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
        type="danger",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: transition_demo.toggle(),
    )
    btn_compositing = Button(
        text="播放 / 反转",
        type="primary",
        height=24,
        font_size=12,
        padding_x=8,
        on_click=lambda: compositing_demo.toggle(),
    )

    content = Column(
        children=[
            Text(text="Part 1: Implicit Animation 隐式动画", font_size=14, bold=True),
            SizedBox(height=5),
            btn_implicit,
            implicit_demo,
            SizedBox(height=20),
            Text(text="Part 2: Transition 过渡动画", font_size=14, bold=True),
            SizedBox(height=5),
            btn_transition,
            transition_demo,
            SizedBox(height=20),
            Text(text="Part 3: Compositing 合成层动画", font_size=14, bold=True),
            SizedBox(height=5),
            btn_compositing,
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
    window.run()


if __name__ == "__main__":
    main()
