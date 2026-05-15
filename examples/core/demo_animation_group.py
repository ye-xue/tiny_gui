"""
AnimationGroup 动画组演示

展示：
- ParallelAnimationGroup：所有动画同时播放
- SequentialAnimationGroup：动画依次播放
"""

from tiny_gui import Window, Column, Row, Text, Button
from tiny_gui.core.animation import (
    AnimationController, CurvedAnimation,
    Curves, ParallelAnimationGroup, SequentialAnimationGroup,
)
from tiny_gui.platform.rendering import Rect, Color, Font


def _hex_color(hex_str: str) -> Color:
    hex_str = hex_str.lstrip('#')
    return Color.from_rgb(
        int(hex_str[0:2], 16),
        int(hex_str[2:4], 16),
        int(hex_str[4:6], 16),
    )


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

    def start_parallel(self):
        self._mode = 'parallel'
        self._seq_group.stop()
        self._parallel_group.start()
        self._ensure_running(self._parallel_group)

    def start_sequential(self):
        self._mode = 'sequential'
        self._parallel_group.stop()
        self._seq_group.start()
        self._ensure_running(self._seq_group)

    def _ensure_running(self, group=None):
        window = self.get_root_window()
        if window and hasattr(window, 'animation_manager'):
            if group:
                window.animation_manager.register(group)
            if not window.animation_manager._is_running:
                window.animation_manager.start()

    def get_preferred_size(self):
        return (450, 140)

    def render(self, ctx, bg_rect=None):
        colors = ["#409eff", "#67c23a", "#e6a23c"]
        labels = ["EaseOut", "EaseIn", "EaseInOut"]
        y_base = self.y + 10

        font = Font("Segoe UI", 11)
        mode_label = "并行 (Parallel)" if self._mode == 'parallel' else "顺序 (Sequential)"
        ctx.draw_text(mode_label, Rect(self.x + 20, self.y - 5, 200, 20),
                      font=font, color=Color.from_rgb(80, 80, 80))

        curved_list = self._curved_list if self._mode == 'parallel' else self._seq_curved
        for i, curved in enumerate(curved_list):
            progress = curved.value
            w = int(60 + 300 * progress)
            c = _hex_color(colors[i])
            rect = Rect(self.x + 20, y_base + i * 35, w, 22)
            ctx.draw_rectangle(rect, fill_color=c)
            ctx.draw_text(labels[i], Rect(self.x + 25, y_base + i * 35 + 2, 80, 18),
                          font=Font("Segoe UI", 10), color=Color.from_rgb(255, 255, 255))


def main():
    print("=" * 60)
    print("AnimationGroup 动画组演示")
    print("=" * 60)
    print()
    print("操作：")
    print("  点击「并行」按钮 — 所有动画同时播放")
    print("  点击「顺序」按钮 — 动画依次播放")
    print()

    demo = GroupDemo()

    btn_parallel = Button(
        text="并行", type="success", size="small",
        on_click=lambda: demo.start_parallel(),
    )
    btn_sequential = Button(
        text="顺序", type="warning", size="small",
        on_click=lambda: demo.start_sequential(),
    )

    content = Column(
        children=[
            Row(children=[btn_parallel, btn_sequential], spacing=8),
            demo,
        ],
        spacing=10,
    )

    window = Window(
        title="AnimationGroup Demo",
        width=500,
        height=300,
    )
    window.add_child(content)
    window.run()


if __name__ == "__main__":
    main()
