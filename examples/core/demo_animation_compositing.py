"""
Compositing 合成层动画演示

展示 Opacity / Transform / ClipRect 配合 AnimationController 驱动的动画效果：
- Opacity：透明度呼吸 0.2 ↔ 1.0
- Transform：旋转 0° → 360°
- ClipRect：水平揭示 0% → 100%
"""

from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.core.animation import (
    AnimationController, CurvedAnimation,
    Curves, Tween,
)
from tiny_gui.ui.display.compositing import Opacity, Transform, ClipRect
from tiny_gui.platform.rendering import Rect, Color, Font


def _hex_color(hex_str: str) -> Color:
    hex_str = hex_str.lstrip('#')
    return Color.from_rgb(
        int(hex_str[0:2], 16),
        int(hex_str[2:4], 16),
        int(hex_str[4:6], 16),
    )


class _ColorBox(Column):
    def __init__(self, color, text):
        super().__init__()
        self._box_color = color
        self._box_text = text

    def get_preferred_size(self):
        return (130, 45)

    def render(self, ctx, bg_rect=None):
        c = _hex_color(self._box_color)
        ctx.draw_rectangle(Rect(self.x, self.y, 130, 45), fill_color=c)
        font = Font("Segoe UI", 10, weight=700)
        ctx.draw_text(self._box_text,
                      Rect(self.x + 5, self.y + 12, 120, 22),
                      font=font, color=Color.from_rgb(255, 255, 255))


class CompositingDemo(Column):

    def __init__(self):
        super().__init__()
        self._animating = False

        self._opacity_ctrl = AnimationController(duration=1.2)
        self._opacity_curved = CurvedAnimation(self._opacity_ctrl, Curves.ease_in_out)
        self._opacity_anim = Tween(0.2, 1.0).animate(self._opacity_curved)
        self._opacity_box = Opacity(
            opacity=0.2,
            child=_ColorBox("#409eff", "Opacity"),
        )

        self._transform_ctrl = AnimationController(duration=2.0)
        self._transform_curved = CurvedAnimation(self._transform_ctrl, Curves.ease_in_out)
        self._rotation_anim = Tween(0.0, 360.0).animate(self._transform_curved)
        self._transform_box = Transform(
            rotation=0,
            child=_ColorBox("#67c23a", "Transform"),
        )

        self._clip_ctrl = AnimationController(duration=1.0)
        self._clip_curved = CurvedAnimation(self._clip_ctrl, Curves.ease_out)
        self._clip_anim = Tween(0.0, 1.0).animate(self._clip_curved)
        self._clip_inner = _ColorBox("#e6a23c", "ClipRect (revealing)")
        self._clip_box = ClipRect(child=self._clip_inner)

        self._children = [self._opacity_box, self._transform_box, self._clip_box]
        for c in self._children:
            c.parent = self

    def mount(self):
        super().mount()
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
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
        if window and hasattr(window, 'animation_manager'):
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
        if window and hasattr(window, 'animation_manager'):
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
            from tiny_gui.ui.core import BoxConstraints
            child_constraints = BoxConstraints(
                min_width=0, max_width=130,
                min_height=0, max_height=45,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 130, 45)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        for child in [self._opacity_box, self._transform_box]:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child._absolute_x = self._absolute_x + orig_x
                child._absolute_y = self._absolute_y + orig_y
                child.x = child._absolute_x
                child.y = child._absolute_y
                child.render(ctx)
                child.x = orig_x
                child.y = orig_y

        clip_progress = self._clip_anim.value
        clip_child = self._clip_box
        if clip_child.visible:
            orig_x, orig_y = clip_child.x, clip_child.y
            clip_child._absolute_x = self._absolute_x + orig_x
            clip_child._absolute_y = self._absolute_y + orig_y
            clip_child.x = clip_child._absolute_x
            clip_child.y = clip_child._absolute_y

            if clip_progress < 1.0:
                clip_w = int(130 * clip_progress)
                if clip_w >= 1:
                    ctx.save_clip()
                    ctx.clip_rect(clip_child.x, clip_child.y, clip_w, 45)
                    clip_child.render(ctx)
                    ctx.restore_clip()
            else:
                clip_child.render(ctx)

            clip_child.x = orig_x
            clip_child.y = orig_y


def main():
    print("=" * 60)
    print("Compositing 合成层动画演示")
    print("=" * 60)
    print()
    print("展示：")
    print("  Opacity   - 透明度呼吸 0.2 ~ 1.0")
    print("  Transform - 旋转 0 -> 360")
    print("  ClipRect  - 水平揭示 0% -> 100%")
    print()
    print("操作：")
    print("  点击「播放 / 反转」按钮切换动画方向")
    print()

    demo = CompositingDemo()

    btn = Button(
        text="播放 / 反转", type="primary", size="small",
        on_click=lambda: demo.toggle(),
    )

    content = Column(children=[btn, demo], spacing=10)

    window = Window(
        title="Animation Compositing Demo",
        width=500,
        height=350,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
