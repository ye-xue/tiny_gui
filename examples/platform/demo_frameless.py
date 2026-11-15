"""无边框窗口 / 拖拽 / 文件拖放演示

演示窗口级的自定义外观与外部交互能力（Window 公开入口）：

- ``title_bar=False``：隐藏系统标题栏，由组件自绘标题栏
- ``win.start_drag()``：在自定义标题栏的 MOUSE_DOWN 中调用，由系统接管
  拖拽流程（窗口跟随鼠标移动）
- ``win.set_drag_region([...])``：可选的静态方案——在声明区域内
  ``WM_NCHITTEST`` 返回 HTCAPTION，无需事件回调即可拖动
- ``on_drop_files``：从资源管理器拖入文件触发回调。构造时提供回调，
  ``run()`` 会自动启用平台拖放；运行期后赋值请调用 ``win.enable_file_drop()``

运行：uv run python examples/platform/demo_frameless.py
"""

from tiny_gui import Button, Column, Container, Row, Text, Window, create_signal
from tiny_gui.core.events import EventType
from tiny_gui.theme import theme_manager

# ---- 状态信号 ----
drop_text, set_drop_text = create_signal("将文件从资源管理器拖拽到窗口内")


def demo_frameless_window():
    # -- 文件拖放回调（构造时提供 → run() 自动启用平台拖放）--
    def _on_drop_files(files, x, y):
        names = "、".join(files[:3])
        if len(files) > 3:
            names += f" 等 {len(files)} 个文件"
        set_drop_text(f"收到拖放（{x}, {y}）：{names}")

    win = Window(
        title="Frameless Demo",
        width=560,
        height=380,
        title_bar=False,
        on_drop_files=_on_drop_files,
    )

    # -- 自定义标题栏：MOUSE_DOWN 触发窗口拖拽 --
    def _on_title_bar_mouse_down(event):
        # 由系统接管拖拽流程；等效静态方案：
        #   win.set_drag_region([Rect(0, 0, win.width, 40)])
        win.start_drag()

    title_bar = Container(
        height=40,
        padding=(12, 0, 12, 0),
        color=theme_manager.current_theme.fill_tertiary,
        child=Row(
            children=[
                Text("无边框窗口 · 拖动此区域移动窗口", font_size=14),
                Button("✕", variant='text', on_click=lambda e: win.close()),
            ],
            main_axis_align="space_between",
        ),
    )
    title_bar.on(EventType.MOUSE_DOWN, _on_title_bar_mouse_down)

    # -- 内容区 --
    body = Container(
        padding=24,
        child=Column(
            children=[
                Text("自定义标题栏（title_bar=False）", font_size=18, strong=True),
                Text("标题栏由组件自绘；MOUSE_DOWN 中调用 win.start_drag() 完成拖拽。", font_size=14),
                Text(drop_text, font_size=14),
                Button("关闭窗口", type="primary", on_click=lambda e: win.close()),
            ],
            spacing=12,
            cross_axis_align="start",
        ),
    )

    win.add_child(Column(children=[title_bar, body], spacing=0, cross_axis_align="stretch"))
    win.run()


if __name__ == "__main__":
    demo_frameless_window()
