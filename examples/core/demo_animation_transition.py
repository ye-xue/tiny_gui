"""
Transition 过渡动画演示

展示：
- FadeTransition：淡入淡出
- ScaleTransition：缩放出现/消失
- SlideTransition：滑动出现/消失（支持 left/right/top/bottom 方向）
"""

from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.ui.display.transition import FadeTransition, ScaleTransition, SlideTransition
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
        return (120, 50)

    def render(self, ctx, bg_rect=None):
        c = _hex_color(self._box_color)
        ctx.draw_rectangle(Rect(self.x, self.y, 120, 50), fill_color=c)
        font = Font("Segoe UI", 12, weight=700)
        ctx.draw_text(self._box_text,
                      Rect(self.x + 10, self.y + 14, 100, 22),
                      font=font, color=Color.from_rgb(255, 255, 255))


class TransitionDemo(Column):

    def __init__(self):
        super().__init__()
        self._visible = False
        self._fade = FadeTransition(
            visible=False, duration=0.5,
            child=_ColorBox("#409eff", "Fade"),
        )
        self._scale = ScaleTransition(
            visible=False, duration=0.5,
            child=_ColorBox("#67c23a", "Scale"),
        )
        self._slide_left = SlideTransition(
            visible=False, direction='left', duration=0.5,
            child=_ColorBox("#e6a23c", "Slide Left"),
        )
        self._slide_right = SlideTransition(
            visible=False, direction='right', duration=0.5,
            child=_ColorBox("#f56c6c", "Slide Right"),
        )
        self._slide_top = SlideTransition(
            visible=False, direction='top', duration=0.5,
            child=_ColorBox("#909399", "Slide Top"),
        )
        self._children = [self._fade, self._scale,
                          self._slide_left, self._slide_right, self._slide_top]
        for c in self._children:
            c.parent = self

    def on_mount(self):
        self._visible = True
        self._fade.visible = True
        self._scale.visible = True
        self._slide_left.visible = True
        self._slide_right.visible = True
        self._slide_top.visible = True

    def toggle(self):
        self._visible = not self._visible
        self._fade.visible = self._visible
        self._scale.visible = self._visible
        self._slide_left.visible = self._visible
        self._slide_right.visible = self._visible
        self._slide_top.visible = self._visible
        self._ensure_running()

    def _ensure_running(self):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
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
                min_width=0, max_width=120,
                min_height=0, max_height=50,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 120, 50)
            y += 55
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


def main():
    print("=" * 60)
    print("Transition 过渡动画演示")
    print("=" * 60)
    print()
    print("展示：")
    print("  FadeTransition  — 淡入淡出")
    print("  ScaleTransition — 缩放出现/消失")
    print("  SlideTransition — 滑动出现/消失（left/right/top）")
    print()
    print("操作：")
    print("  点击「显示 / 隐藏」按钮切换")
    print()

    demo = TransitionDemo()

    btn = Button(
        text="显示 / 隐藏", type="danger", size="small",
        on_click=lambda: demo.toggle(),
    )

    content = Column(children=[btn, demo], spacing=10)

    window = Window(
        title="Animation Transition Demo",
        width=500,
        height=450,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
