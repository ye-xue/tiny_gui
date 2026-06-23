"""
平台窗口功能演示
展示 Window 组件提供的各种平台窗口控制功能
"""

from tiny_gui import Window, Column, Row, Text, Button, ListView, create_signal
from tiny_gui.platform.events import EventType


# ---- 状态信号 ----
pos_text, set_pos_text = create_signal("位置: --")
size_text, set_size_text = create_signal("大小: --")
state_text, set_state_text = create_signal("状态: 正常")
fullscreen_text, set_fullscreen_text = create_signal("全屏: 否")
topmost_text, set_topmost_text = create_signal("置顶: 否")
opacity_text, set_opacity_text = create_signal("透明度: 1.0")


def demo_window_features():
    win = Window(
        title="Platform Window Features Demo",
        width=700,
        height=600,
        child=None,
    )

    # -- 辅助函数 --
    def update_info():
        x, y = win.get_position()
        w, h = win.get_size()
        set_pos_text(f"位置: ({x}, {y})")
        set_size_text(f"大小: {w} x {h}")

        if win.is_minimized():
            set_state_text("状态: 最小化")
        elif win.is_maximized():
            set_state_text("状态: 最大化")
        else:
            set_state_text("状态: 正常")

        set_fullscreen_text(f"全屏: {'是' if win.is_fullscreen() else '否'}")
        set_topmost_text(f"置顶: {'是' if win.is_topmost() else '否'}")
        set_opacity_text(f"透明度: {win.get_opacity():.1f}")

    # -- 跟随鼠标功能 --
    _drag_start_cursor = (0, 0)
    _drag_start_window = (0, 0)

    def on_btn_mouse_down(event):
        mouse = event.get_data()
        if not mouse or not mouse.is_left_button:
            return
        nonlocal _drag_start_cursor, _drag_start_window
        win.focus_manager.request_mouse_capture(follow_btn)
        _drag_start_cursor = win.get_cursor_position()
        _drag_start_window = win.get_position()

    def on_btn_mouse_move(event):
        if win.focus_manager.get_mouse_capture() != follow_btn:
            return
        nonlocal _drag_start_cursor, _drag_start_window
        cx, cy = win.get_cursor_position()
        dx = cx - _drag_start_cursor[0]
        dy = cy - _drag_start_cursor[1]
        new_x = _drag_start_window[0] + dx
        new_y = _drag_start_window[1] + dy
        current_x, current_y = win.get_position()
        if (new_x, new_y) != (current_x, current_y):
            win.move_to(new_x, new_y)

    def on_btn_mouse_up(event):
        mouse = event.get_data()
        if not mouse or not mouse.is_left_button:
            return
        if win.focus_manager.get_mouse_capture() == follow_btn:
            win.focus_manager.release_mouse_capture(follow_btn)

    follow_btn = Button(text="跟随鼠标")
    follow_btn.on(EventType.MOUSE_DOWN, on_btn_mouse_down, capture=True)
    follow_btn.on(EventType.MOUSE_MOVE, on_btn_mouse_move)
    follow_btn.on(EventType.MOUSE_UP, on_btn_mouse_up)

    # -- 窗口信息 --
    info_section = Column(
        children=[
            Text("窗口信息", font_size=18, bold=True),
            Text(pos_text, font_size=13),
            Text(size_text, font_size=13),
            Text(state_text, font_size=13),
            Text(fullscreen_text, font_size=13),
            Text(topmost_text, font_size=13),
            Text(opacity_text, font_size=13),
            Button(text="刷新信息", on_click=lambda: update_info()),
        ],
        spacing=8,
        padding=16,
    )

    # -- 大小控制 --
    size_section = Column(
        children=[
            Text("窗口大小", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="500x350", on_click=lambda: win.resize(500, 350)),
                    Button(text="700x500", on_click=lambda: win.resize(700, 500)),
                    Button(text="900x650", on_click=lambda: win.resize(900, 650)),
                ],
                spacing=8,
            ),
            Button(
                text="设置大小约束 (400,300)-(1000,700)", on_click=lambda: win.set_size_constraints(400, 300, 1000, 700)
            ),
            Button(text="清除大小约束", on_click=lambda: win.clear_size_constraints()),
        ],
        spacing=8,
        padding=16,
    )

    # -- 位置控制 --
    pos_section = Column(
        children=[
            Text("窗口位置", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="移到 (100,100)", on_click=lambda: win.move_to(100, 100)),
                    Button(text="移到 (300,200)", on_click=lambda: win.move_to(300, 200)),
                ],
                spacing=8,
            ),
            follow_btn,
        ],
        spacing=8,
        padding=16,
    )

    # -- 状态控制 --
    state_section = Column(
        children=[
            Text("窗口状态", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="最小化", on_click=lambda: win.minimize()),
                    Button(text="最大化", on_click=lambda: win.maximize()),
                    Button(text="恢复", on_click=lambda: win.restore()),
                ],
                spacing=8,
            ),
            Button(text="切换全屏", on_click=lambda: win.toggle_fullscreen()),
        ],
        spacing=8,
        padding=16,
    )

    # -- 外观控制 --
    appearance_section = Column(
        children=[
            Text("外观控制", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="置顶 ON", on_click=lambda: win.set_topmost(True)),
                    Button(text="置顶 OFF", on_click=lambda: win.set_topmost(False)),
                ],
                spacing=8,
            ),
            Row(
                children=[
                    Button(text="透明度 1.0", on_click=lambda: win.set_opacity(1.0)),
                    Button(text="透明度 0.7", on_click=lambda: win.set_opacity(0.7)),
                    Button(text="透明度 0.4", on_click=lambda: win.set_opacity(0.4)),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # -- 窗口控制 --
    control_section = Column(
        children=[
            Text("窗口控制", font_size=18, bold=True),
            Button(text="关闭窗口", on_click=lambda: win.close()),
        ],
        spacing=8,
        padding=16,
    )

    content = ListView(
        children=[
            info_section,
            size_section,
            pos_section,
            state_section,
            appearance_section,
            control_section,
        ],
        spacing=4,
        padding=20,
    )

    win.add_child(content)
    update_info()
    win.run()


if __name__ == "__main__":
    demo_window_features()
