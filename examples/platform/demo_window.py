"""
平台窗口功能演示
展示 IWindowManager 接口提供的全部窗口控制功能

按 IWindowManager 抽象方法分组演示：
  - 创建/销毁/显示/隐藏：create_window(由 run 自动)、destroy_window(由 close 自动)、show/hide_window
  - 标题：set/get_window_title
  - 位置/大小：set_window_position、set_window_size、set_window_bounds、get_window_position/size、get_client_rect
  - 状态：minimize/maximize/restore、is_window_minimized/maximized/visible
  - 全屏：enter/exit/is_fullscreen
  - 透明度：set/get_window_opacity
  - 置顶：set/is_window_topmost
  - 大小约束：set/clear_window_size_constraints
  - 焦点：focus_window、has_focus
  - 标题栏：set/is_title_bar_visible
  - 关闭处理：set/remove_close_handler
  - 图标：set_icon
  - 鼠标：capture_mouse/release_mouse_capture（通过 focus_manager）、set_cursor、
          get_cursor_position、is_mouse_button_pressed
  - 显示器/缩放：get_refresh_rate、set/get_scale_factor
  - IME：set_ime_allowed/purpose/cursor_area（通过输入框联动演示）
  - 任务栏：set_taskbar_progress/state、clear_taskbar_progress、flash/stop_flash_taskbar
  - 重绘调度：invalidate_rect/schedule_repaint/update_window（通过 request_repaint 间接触发）
"""

from tiny_gui import Window, Column, Row, Text, Button, ListView, Input, create_signal
from tiny_gui.core.events import EventType, ImePurpose
from tiny_gui.platform.cursor import CursorType
from tiny_gui.platform.windowing import TaskbarProgressState

# ---- 状态信号 ----
pos_text, set_pos_text = create_signal("位置: --")
size_text, set_size_text = create_signal("大小: --")
state_text, set_state_text = create_signal("状态: 正常")
fullscreen_text, set_fullscreen_text = create_signal("全屏: 否")
topmost_text, set_topmost_text = create_signal("置顶: 否")
opacity_text, set_opacity_text = create_signal("透明度: 1.0")
title_text, set_title_text = create_signal("标题: --")
visible_text, set_visible_text = create_signal("可见: 是")
focus_text, set_focus_text = create_signal("焦点: 否")
title_bar_text, set_title_bar_text = create_signal("标题栏: 可见")
refresh_rate_text, set_refresh_rate_text = create_signal("刷新率: -- Hz")
scale_text, set_scale_text = create_signal("缩放: 1.00")
cursor_pos_text, set_cursor_pos_text = create_signal("光标: --")
mouse_btn_text, set_mouse_btn_text = create_signal("鼠标按键: --")
client_rect_text, set_client_rect_text = create_signal("客户区: --")
taskbar_progress_text, set_taskbar_progress_text = create_signal("任务栏进度: 0 / 100")
taskbar_state_text, set_taskbar_state_text = create_signal("任务栏进度状态: 已清除")
taskbar_flash_text, set_taskbar_flash_text = create_signal("任务栏闪烁: 停止")
status_text, set_status_text = create_signal("就绪")


def demo_window_features():
    win = Window(
        title="Platform Window Features Demo",
        width=760,
        height=720,
        child=None,
    )

    # -- 辅助函数 --
    def set_status(msg: str):
        set_status_text(msg)

    def update_info():
        # 位置 / 大小
        x, y = win.get_position()
        w, h = win.get_size()
        set_pos_text(f"位置: ({x}, {y})")
        set_size_text(f"大小: {w} x {h}")

        # 状态
        if win.is_minimized():
            set_state_text("状态: 最小化")
        elif win.is_maximized():
            set_state_text("状态: 最大化")
        else:
            set_state_text("状态: 正常")

        # 全屏 / 置顶 / 透明度
        set_fullscreen_text(f"全屏: {'是' if win.is_fullscreen() else '否'}")
        set_topmost_text(f"置顶: {'是' if win.is_topmost() else '否'}")
        set_opacity_text(f"透明度: {win.get_opacity():.2f}")

        # 标题 / 可见 / 焦点 / 标题栏
        set_title_text(f"标题: {win.title}")
        set_visible_text(f"可见: {'是' if win.is_visible() else '否'}")
        set_focus_text(f"焦点: {'是' if win.has_focus() else '否'}")
        set_title_bar_text(f"标题栏: {'可见' if win.is_title_bar_visible() else '隐藏'}")

        # 刷新率 / 缩放
        if hasattr(win, "wm") and win.hwnd:
            set_refresh_rate_text(f"刷新率: {win.wm.get_refresh_rate(win.hwnd)} Hz")
            set_scale_text(f"缩放: {win.scale_factor:.2f}")

            # 客户区矩形（get_client_rect）
            try:
                cr = win.wm.get_client_rect(win.hwnd)
                set_client_rect_text(f"客户区: {int(cr.width)} x {int(cr.height)} @ (0,0)")
            except Exception as e:
                set_client_rect_text(f"客户区: <{e}>")

        # 光标位置 / 鼠标按键状态
        cx, cy = win.get_cursor_position()
        set_cursor_pos_text(f"光标: ({cx}, {cy})")

        if hasattr(win, "wm"):
            left = win.wm.is_mouse_button_pressed("left")
            right = win.wm.is_mouse_button_pressed("right")
            middle = win.wm.is_mouse_button_pressed("middle")
            parts = []
            if left:
                parts.append("左")
            if right:
                parts.append("右")
            if middle:
                parts.append("中")
            set_mouse_btn_text(f"鼠标按键: {'+'.join(parts) if parts else '无'}")

    # -- 跟随鼠标功能（演示 capture_mouse/release_mouse_capture + get_cursor_position）--
    _drag_start_cursor = (0, 0)
    _drag_start_window = (0, 0)

    def on_btn_mouse_down(event):
        mouse = event.get_data()
        if not mouse or not mouse.is_left_button:
            return
        nonlocal _drag_start_cursor, _drag_start_window
        # 通过 focus_manager 间接使用 capture_mouse/release_mouse_capture
        win.focus_manager.request_mouse_capture(follow_btn)
        _drag_start_cursor = win.get_cursor_position()
        _drag_start_window = win.get_position()
        set_status("已捕获鼠标，拖动窗口")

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
            set_status("已释放鼠标捕获")

    follow_btn = Button(text="跟随鼠标（拖动我）")
    follow_btn.on(EventType.MOUSE_DOWN, on_btn_mouse_down, capture=True)
    follow_btn.on(EventType.MOUSE_MOVE, on_btn_mouse_move)
    follow_btn.on(EventType.MOUSE_UP, on_btn_mouse_up)

    # -- 实时刷新光标/鼠标按键（利用 MOUSE_MOVE 在窗口层面更新）--
    def on_win_mouse_move(event):
        # 仅更新光标与按键信号，不阻止事件传播
        cx, cy = win.get_cursor_position()
        set_cursor_pos_text(f"光标: ({cx}, {cy})")
        if hasattr(win, "wm"):
            left = win.wm.is_mouse_button_pressed("left")
            right = win.wm.is_mouse_button_pressed("right")
            middle = win.wm.is_mouse_button_pressed("middle")
            parts = []
            if left:
                parts.append("左")
            if right:
                parts.append("右")
            if middle:
                parts.append("中")
            set_mouse_btn_text(f"鼠标按键: {'+'.join(parts) if parts else '无'}")

    win.on(EventType.MOUSE_MOVE, on_win_mouse_move)

    # ==================== 1. 窗口信息 ====================
    info_section = Column(
        children=[
            Text("窗口信息（get_*）", font_size=18, bold=True),
            Text(title_text, font_size=13),
            Text(pos_text, font_size=13),
            Text(size_text, font_size=13),
            Text(client_rect_text, font_size=13),
            Text(state_text, font_size=13),
            Text(visible_text, font_size=13),
            Text(focus_text, font_size=13),
            Text(fullscreen_text, font_size=13),
            Text(topmost_text, font_size=13),
            Text(opacity_text, font_size=13),
            Text(title_bar_text, font_size=13),
            Text(refresh_rate_text, font_size=13),
            Text(scale_text, font_size=13),
            Text(cursor_pos_text, font_size=13),
            Text(mouse_btn_text, font_size=13),
            Row(
                children=[
                    Button(text="刷新信息", on_click=lambda: update_info()),
                    Button(text="强制重绘(invalidate_rect)",
                           on_click=lambda: (win.wm.invalidate_rect(win.hwnd), set_status("已调用 invalidate_rect"))),
                    Button(text="立即更新(update_window)",
                           on_click=lambda: (win.wm.update_window(win.hwnd), set_status("已调用 update_window"))),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 2. 标题控制 ====================
    def change_title():
        win.title = "新标题 " + str(__import__("time").strftime("%H%M%S"))
        update_info()
        set_status(f"标题已修改: {win.title}")

    title_section = Column(
        children=[
            Text("标题控制（set/get_window_title）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="修改标题", on_click=change_title),
                    Button(text="恢复默认标题",
                           on_click=lambda: (setattr(win, "title", "Platform Window Features Demo"), update_info(),
                                             set_status("标题已恢复"))),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 3. 窗口大小 ====================
    size_section = Column(
        children=[
            Text("窗口大小（set_window_size / 约束）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="500x350", on_click=lambda: win.resize(500, 350)),
                    Button(text="700x500", on_click=lambda: win.resize(700, 500)),
                    Button(text="900x650", on_click=lambda: win.resize(900, 650)),
                ],
                spacing=8,
            ),
            Button(
                text="设置大小约束 (400,300)-(1000,700)",
                on_click=lambda: (win.set_size_constraints(400, 300, 1000, 700), set_status("已设置大小约束")),
            ),
            Button(
                text="清除大小约束",
                on_click=lambda: (win.clear_size_constraints(), set_status("已清除大小约束")),
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 4. 窗口位置 ====================
    pos_section = Column(
        children=[
            Text("窗口位置（set_window_position）", font_size=18, bold=True),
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

    # ==================== 5. 窗口边界（set_window_bounds） ====================
    bounds_section = Column(
        children=[
            Text("窗口边界（set_window_bounds 一次设置位置+大小）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="(100,100,600,400)", on_click=lambda: win.set_bounds(100, 100, 600, 400)),
                    Button(text="(200,150,800,550)", on_click=lambda: win.set_bounds(200, 150, 800, 550)),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 6. 窗口状态 ====================
    state_section = Column(
        children=[
            Text("窗口状态（minimize/maximize/restore/fullscreen）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="最小化", on_click=lambda: win.minimize()),
                    Button(text="最大化", on_click=lambda: win.maximize()),
                    Button(text="恢复", on_click=lambda: win.restore()),
                ],
                spacing=8,
            ),
            Row(
                children=[
                    Button(text="进入全屏", on_click=lambda: win.enter_fullscreen()),
                    Button(text="退出全屏", on_click=lambda: win.exit_fullscreen()),
                    Button(text="切换全屏", on_click=lambda: win.toggle_fullscreen()),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 7. 显示控制（show/hide_window + is_window_visible） ====================
    def hide_then_show():
        if not hasattr(win, "wm") or not win.hwnd:
            return
        set_status("窗口将隐藏 1 秒后自动显示")
        win.wm.hide_window(win.hwnd)
        update_info()
        # 1 秒后自动恢复
        win.timer_manager.set_timer(
            lambda: (win.wm.show_window(win.hwnd), win.focus(), update_info(), set_status("窗口已自动恢复显示")), 1000)

    display_section = Column(
        children=[
            Text("显示控制（show/hide_window + is_window_visible）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="隐藏 1 秒后自动显示", on_click=hide_then_show),
                    Button(text="show_window", on_click=lambda: (win.wm.show_window(win.hwnd), update_info(),
                                                                 set_status("已调用 show_window"))),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 8. 标题栏控制 ====================
    titlebar_section = Column(
        children=[
            Text("标题栏控制（set/is_title_bar_visible）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="显示标题栏",
                           on_click=lambda: (win.show_title_bar(), update_info(), set_status("标题栏已显示"))),
                    Button(text="隐藏标题栏",
                           on_click=lambda: (win.hide_title_bar(), update_info(), set_status("标题栏已隐藏"))),
                    Button(text="切换标题栏",
                           on_click=lambda: (win.toggle_title_bar(), update_info(), set_status("标题栏已切换"))),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 9. 焦点控制 ====================
    focus_section = Column(
        children=[
            Text("焦点控制（focus_window / has_focus）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="请求焦点",
                           on_click=lambda: (win.focus(), update_info(), set_status("已调用 focus_window"))),
                    Button(text="查询焦点状态", on_click=lambda: set_status(f"has_focus = {win.has_focus()}")),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 10. 外观控制（透明度 + 置顶） ====================
    appearance_section = Column(
        children=[
            Text("外观控制（set_window_opacity / set_window_topmost）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="置顶 ON",
                           on_click=lambda: (win.set_topmost(True), update_info(), set_status("已置顶"))),
                    Button(text="置顶 OFF",
                           on_click=lambda: (win.set_topmost(False), update_info(), set_status("已取消置顶"))),
                ],
                spacing=8,
            ),
            Row(
                children=[
                    Button(text="透明度 1.0", on_click=lambda: (win.set_opacity(1.0), update_info())),
                    Button(text="透明度 0.7", on_click=lambda: (win.set_opacity(0.7), update_info())),
                    Button(text="透明度 0.4", on_click=lambda: (win.set_opacity(0.4), update_info())),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 11. 鼠标光标（set_cursor） ====================
    def make_cursor_text(cursor_type: CursorType):
        text = Text( text=cursor_type.value)
        text.on(EventType.MOUSE_ENTER, callback=lambda e: (win.wm.set_cursor(win.hwnd, cursor_type),
                                                           set_status(f"已设置光标: {cursor_type.value}")))
        text.on(EventType.MOUSE_LEAVE, callback=lambda e: (win.wm.set_cursor(win.hwnd, CursorType.ARROW),
                                                           set_status("已恢复光标")))
        return text

    cursor_section = Column(
        children=[
            Text("鼠标光标（set_cursor）", font_size=18, bold=True),
            Row(
                children=[
                    make_cursor_text(CursorType.ARROW),
                    make_cursor_text(CursorType.IBEAM),
                    make_cursor_text(CursorType.HAND),
                    make_cursor_text(CursorType.WAIT),
                ],
                spacing=8,
            ),
            Row(
                children=[
                    make_cursor_text(CursorType.CROSS),
                    make_cursor_text(CursorType.NO),
                    make_cursor_text(CursorType.MOVE),
                ],
                spacing=8,
            ),
            Row(
                children=[
                    make_cursor_text(CursorType.SIZE_NS),
                    make_cursor_text(CursorType.SIZE_WE),
                    make_cursor_text(CursorType.SIZE_NWSE),
                    make_cursor_text(CursorType.SIZE_NESW),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 12. 缩放控制（set/get_scale_factor） ====================
    def set_scale(v: float):
        win.scale_factor = v
        update_info()
        set_status(f"缩放因子已设置为 {v}")

    scale_section = Column(
        children=[
            Text("缩放控制（set/get_scale_factor）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="1.0", on_click=lambda: set_scale(1.0)),
                    Button(text="1.25", on_click=lambda: set_scale(1.25)),
                    Button(text="1.5", on_click=lambda: set_scale(1.5)),
                    Button(text="0.8", on_click=lambda: set_scale(0.8)),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 13. 图标设置（set_icon） ====================
    _icon_color_idx = [0]
    _icon_colors = [
        (200, 80, 30, "蓝"),
        (30, 200, 80, "绿"),
        (200, 30, 30, "红"),
        (200, 200, 30, "黄"),
    ]

    def _gen_icon(size: int, color_idx: int):
        b, g, r, _ = _icon_colors[color_idx]
        data = bytearray(size * size * 4)
        # 圆形填充
        cx = cy = size / 2
        radius = size / 2 - 1
        for y in range(size):
            for x in range(size):
                dx = x + 0.5 - cx
                dy = y + 0.5 - cy
                if dx * dx + dy * dy <= radius * radius:
                    idx = (y * size + x) * 4
                    data[idx] = b
                    data[idx + 1] = g
                    data[idx + 2] = r
                    data[idx + 3] = 255
        return bytes(data)

    def change_icon():
        _icon_color_idx[0] = (_icon_color_idx[0] + 1) % len(_icon_colors)
        idx = _icon_color_idx[0]
        data = _gen_icon(32, idx)
        ok = win.set_icon(data, 32, 32)
        _, _, _, name = _icon_colors[idx]
        set_status(f"图标已切换为 {name}色 (set_icon 返回 {ok})")

    icon_section = Column(
        children=[
            Text("图标设置（set_icon）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="切换图标颜色", on_click=change_icon),
                    Button(text="恢复默认 L 图标", on_click=lambda: (
                        win.set_icon(Window._generate_default_icon(Window._default_icon_size),
                                     Window._default_icon_size, Window._default_icon_size),
                        set_status("已恢复默认图标"))),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 14. 任务栏进度（set_taskbar_progress / state / clear） ====================
    _tb_progress_value = [0]
    _tb_progress_timer = [None]

    def _tb_update_progress():
        v = _tb_progress_value[0]
        set_taskbar_progress_text(f"任务栏进度: {v} / 100")
        ok = win.wm.set_taskbar_progress(win.hwnd, v, 100)
        if not ok:
            set_status("set_taskbar_progress 失败")

    def on_tb_start_progress():
        _tb_progress_value[0] = 0
        win.wm.set_taskbar_progress_state(win.hwnd, TaskbarProgressState.NORMAL)
        set_taskbar_state_text("任务栏进度状态: 正常")
        _tb_update_progress()
        set_status("任务栏进度开始")

        # 停止已有定时器
        if _tb_progress_timer[0] is not None:
            win.timer_manager.kill_timer(_tb_progress_timer[0])

        # 模拟进度推进（每 100ms 增加 5）
        def tick():
            _tb_progress_value[0] += 5
            if _tb_progress_value[0] >= 100:
                _tb_progress_value[0] = 100
                _tb_update_progress()
                set_status("任务栏进度完成")
                if _tb_progress_timer[0] is not None:
                    win.timer_manager.kill_timer(_tb_progress_timer[0])
                    _tb_progress_timer[0] = None
                return
            _tb_update_progress()

        _tb_progress_timer[0] = win.timer_manager.set_interval(tick, 100)

    def on_tb_pause_progress():
        win.wm.set_taskbar_progress_state(win.hwnd, TaskbarProgressState.PAUSED)
        set_taskbar_state_text("任务栏进度状态: 暂停")
        set_status("任务栏进度暂停")

    def on_tb_error_progress():
        win.wm.set_taskbar_progress_state(win.hwnd, TaskbarProgressState.ERROR)
        set_taskbar_state_text("任务栏进度状态: 错误")
        set_status("任务栏进度错误")

    def on_tb_indeterminate():
        win.wm.set_taskbar_progress_state(win.hwnd, TaskbarProgressState.INDETERMINATE)
        set_taskbar_state_text("任务栏进度状态: 不确定")
        set_status("任务栏进度不确定")

    def on_tb_clear_progress():
        win.wm.clear_taskbar_progress(win.hwnd)
        _tb_progress_value[0] = 0
        set_taskbar_progress_text("任务栏进度: 0 / 100")
        set_taskbar_state_text("任务栏进度状态: 已清除")
        set_status("任务栏进度已清除")

    taskbar_progress_section = Column(
        children=[
            Text("任务栏进度（set_taskbar_progress / state / clear）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="开始进度", on_click=lambda: on_tb_start_progress()),
                    Button(text="暂停", on_click=lambda: on_tb_pause_progress()),
                    Button(text="错误", on_click=lambda: on_tb_error_progress()),
                    Button(text="不确定", on_click=lambda: on_tb_indeterminate()),
                    Button(text="清除", on_click=lambda: on_tb_clear_progress()),
                ],
                spacing=8,
            ),
            Text(taskbar_progress_text, font_size=13),
            Text(taskbar_state_text, font_size=13),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 15. 任务栏闪烁（flash_taskbar / stop_flash_taskbar） ====================
    # 持续闪烁模式标志（用 list 容器以便闭包内修改）
    # FLASHW_TIMER 不会因窗口获焦自动停止，需在 WINDOW_FOCUS 事件中手动调用 stop
    _continuous_flash_active = [False]

    def on_tb_flash_3():
        ok = win.wm.flash_taskbar(win.hwnd, count=3)
        _continuous_flash_active[0] = False
        set_taskbar_flash_text(f"任务栏闪烁: {'3次' if ok else '失败'}")
        set_status(f"闪烁 3 次: {'成功' if ok else '失败'}")

    def on_tb_flash_continuous():
        ok = win.wm.flash_taskbar(win.hwnd, count=0)
        _continuous_flash_active[0] = True
        set_taskbar_flash_text("任务栏闪烁: 持续(获焦自动停止)")
        set_status(f"持续闪烁: {'成功' if ok else '失败'}")

    def on_tb_stop_flash():
        ok = win.wm.stop_flash_taskbar(win.hwnd)
        _continuous_flash_active[0] = False
        set_taskbar_flash_text("任务栏闪烁: 停止")
        set_status(f"停止闪烁: {'成功' if ok else '失败'}")

    def on_win_focus():
        # 持续闪烁模式下，窗口获焦时自动停止闪烁
        # （点击按钮时窗口已在前台不会触发此事件，仅失焦后再获焦才会触发）
        if _continuous_flash_active[0]:
            win.wm.stop_flash_taskbar(win.hwnd)
            _continuous_flash_active[0] = False
            set_taskbar_flash_text("任务栏闪烁: 停止(已获焦)")
            set_status("持续闪烁因窗口获焦自动停止")

    # 通过实例属性设置回调（WINDOW_FOCUS 在 handle_event 中提前 return，
    # 不会进入 _dispatch_event，因此 win.on() 注册的监听器不会被调用）
    win.on_window_focus = on_win_focus

    taskbar_flash_section = Column(
        children=[
            Text("任务栏闪烁（flash_taskbar / stop_flash_taskbar）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="闪烁 3 次", on_click=lambda: on_tb_flash_3()),
                    Button(text="持续闪烁", on_click=lambda: on_tb_flash_continuous()),
                    Button(text="停止", on_click=lambda: on_tb_stop_flash()),
                ],
                spacing=8,
            ),
            Text(taskbar_flash_text, font_size=13),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 16. IME 控制（通过输入框联动） ====================
    ime_input = Input(placeholder="聚焦此输入框演示 IME（set_ime_allowed/purpose/cursor_area）")

    def set_ime(purpose: ImePurpose):
        if not hasattr(win, "wm") or not win.hwnd:
            return
        win.wm.set_ime_allowed(win.hwnd, True)
        win.wm.set_ime_purpose(win.hwnd, purpose)
        # 设置 IME 光标区域到输入框附近
        win.wm.set_ime_cursor_area(win.hwnd, ime_input.offset_x, ime_input.offset_y + 30, 100, 20)
        set_status(f"IME 已启用，purpose={purpose.value}")

    def disable_ime():
        if not hasattr(win, "wm") or not win.hwnd:
            return
        win.wm.set_ime_allowed(win.hwnd, False)
        set_status("IME 已禁用")

    ime_section = Column(
        children=[
            Text("IME 控制（set_ime_allowed/purpose/cursor_area）", font_size=18, bold=True),
            ime_input,
            Row(
                children=[
                    Button(text="NORMAL", on_click=lambda: set_ime(ImePurpose.NORMAL)),
                    Button(text="PASSWORD", on_click=lambda: set_ime(ImePurpose.PASSWORD)),
                    Button(text="TERMINAL", on_click=lambda: set_ime(ImePurpose.TERMINAL)),
                    Button(text="禁用 IME", on_click=disable_ime),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 15. 关闭处理（set/remove_close_handler） ====================
    _close_guard = {"enabled": False}

    def close_handler() -> bool:
        if _close_guard["enabled"]:
            set_status("已拦截关闭（再次点击「允许关闭」即可退出）")
            return False
        return True

    def enable_close_guard():
        _close_guard["enabled"] = True
        win.on_close(close_handler)
        set_status("已设置关闭拦截：关闭按钮将被拦截")

    def disable_close_guard():
        _close_guard["enabled"] = False
        if hasattr(win, "wm") and win.hwnd:
            win.wm.remove_close_handler(win.hwnd)
        set_status("已移除关闭拦截：可正常关闭")

    close_section = Column(
        children=[
            Text("关闭处理（set/remove_close_handler）", font_size=18, bold=True),
            Row(
                children=[
                    Button(text="拦截关闭", on_click=enable_close_guard),
                    Button(text="允许关闭", on_click=disable_close_guard),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        padding=16,
    )

    # ==================== 16. 窗口控制 ====================
    control_section = Column(
        children=[
            Text("窗口控制（destroy_window + post_quit_message）", font_size=18, bold=True),
            Button(text="关闭窗口", on_click=lambda: win.close()),
        ],
        spacing=8,
        padding=16,
    )

    # -- 状态栏 --
    status_bar = Text(status_text, font_size=12, type="info")

    content = ListView(
        children=[
            info_section,
            title_section,
            size_section,
            pos_section,
            bounds_section,
            state_section,
            display_section,
            titlebar_section,
            focus_section,
            appearance_section,
            cursor_section,
            scale_section,
            icon_section,
            taskbar_progress_section,
            taskbar_flash_section,
            ime_section,
            close_section,
            control_section,
            status_bar,
        ],
        spacing=4,
        padding=20,
    )

    win.add_child(content)
    update_info()
    win.run()


if __name__ == "__main__":
    demo_window_features()
