"""
Implicit Animation 隐式动画演示

展示属性变化时自动执行动画的组件：
- AnimatedOpacity：透明度动画
- AnimatedPositioned：位置动画
- AnimatedScale：缩放动画
- AnimatedContainer：尺寸/颜色动画
"""

from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.ui.display.implicit_animations import (
    AnimatedOpacity, AnimatedPositioned, AnimatedScale, AnimatedContainer,
)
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
        return (100, 40)

    def render(self, ctx, bg_rect=None):
        c = _hex_color(self._box_color)
        ctx.draw_rectangle(Rect(self.x, self.y, 100, 40), fill_color=c)
        font = Font("Segoe UI", 10, weight=700)
        ctx.draw_text(self._box_text,
                      Rect(self.x + 5, self.y + 10, 90, 22),
                      font=font, color=Color.from_rgb(255, 255, 255))


class ImplicitAnimDemo(Column):

    def __init__(self):
        super().__init__()
        self._anim_opacity = AnimatedOpacity(
            opacity=1.0, duration=0.5,
            child=_ColorBox("#409eff", "Opacity"),
        )
        self._anim_position = AnimatedPositioned(
            left=0, top=0, duration=0.5,
            child=_ColorBox("#67c23a", "Position"),
        )
        self._anim_scale = AnimatedScale(
            scale=1.0, duration=0.5,
            child=_ColorBox("#e6a23c", "Scale"),
        )
        self._anim_container = AnimatedContainer(
            width=100, height=40, color=(64, 158, 255), duration=0.5,
            child=Text("Container", font_size=10, bold=True),
        )
        self._children = [
            self._anim_opacity, self._anim_position,
            self._anim_scale, self._anim_container,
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
            self._anim_container.color = (230, 162, 60)
        else:
            self._anim_container.width = 100
            self._anim_container.height = 40
            self._anim_container.color = (64, 158, 255)

    def get_preferred_size(self):
        return (450, 220)

    def layout(self, constraints):
        self._intrinsic_size = (450, 220)
        self.width, self.height = self._intrinsic_size
        y = 10
        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=200,
                min_height=0, max_height=60,
            )
            child.layout(child_constraints)
            child.set_bounds_internal(20, y, 200, 60)
            y += 50
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        super().render(ctx)


def main():
    print("=" * 60)
    print("Implicit Animation 隐式动画演示")
    print("=" * 60)
    print()
    print("展示：")
    print("  AnimatedOpacity   — 透明度属性变化时自动动画")
    print("  AnimatedPositioned — 位置属性变化时自动动画")
    print("  AnimatedScale     — 缩放属性变化时自动动画")
    print("  AnimatedContainer — 尺寸/颜色属性变化时自动动画")
    print()
    print("操作：")
    print("  点击「切换属性」按钮触发属性变化")
    print()

    demo = ImplicitAnimDemo()

    btn = Button(
        text="切换属性", type="info", size="small",
        on_click=lambda: demo.toggle_animations(),
    )

    content = Column(children=[btn, demo], spacing=10)

    window = Window(
        title="Animation Implicit Demo",
        width=500,
        height=400,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
