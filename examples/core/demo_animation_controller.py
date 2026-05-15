"""
AnimationController 三层架构基础演示

Flutter 风格：
  AnimationController → CurvedAnimation → Tween.animate() → render()

展示：
- 不同缓动曲线（EaseOut / EaseInOut / FastOutSlowIn）
- forward / reverse 切换
- Tween 数值插值 + ColorTween 颜色插值
"""

from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.core.animation import (
    AnimationController, CurvedAnimation,
    Curves, Tween, ColorTween,
)
from tiny_gui.platform.rendering import Rect, Color, Font


def _hex_color(hex_str: str) -> Color:
    hex_str = hex_str.lstrip('#')
    return Color.from_rgb(
        int(hex_str[0:2], 16),
        int(hex_str[2:4], 16),
        int(hex_str[4:6], 16),
    )


class AnimatedBox(Column):
    """带动画的方块 — 三层架构 + listener"""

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
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            window.animation_manager.register(self._controller)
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


def main():
    print("=" * 60)
    print("AnimationController 三层架构基础演示")
    print("=" * 60)
    print()
    print("三层架构：")
    print("  AnimationController → CurvedAnimation → Tween.animate()")
    print()
    print("操作：")
    print("  点击「播放 / 反转」按钮切换 forward / reverse")
    print()

    box1 = AnimatedBox("EaseOut", Curves.ease_out)
    box2 = AnimatedBox("EaseInOut", Curves.ease_in_out)
    box3 = AnimatedBox("FastOutSlowIn", Curves.fast_out_slow_in)

    btn = Button(
        text="播放 / 反转", type="primary", size="small",
        on_click=lambda: [box1.toggle(), box2.toggle(), box3.toggle()],
    )

    content = Column(children=[btn, box1, box2, box3], spacing=10)

    window = Window(
        title="AnimationController Demo",
        width=500,
        height=400,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
