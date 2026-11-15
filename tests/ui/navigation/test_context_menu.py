"""统一右键菜单（window.context_menu）行为测试。"""

from tiny_gui.core.events import EventType
from tiny_gui.ui import Button, Column, ContextMenu, Window
from tiny_gui.ui.navigation.menu import MenuItem

ITEMS = [
    MenuItem("copy", "复制"),
    MenuItem("paste", "粘贴"),
    MenuItem("edit", "编辑"),
]


def _show(window, runner, *, x=40, y=50, items=None, on_select=None, owner=None, take_focus=True):
    callback = (lambda info: on_select(info["key"])) if on_select is not None else None
    handle = window.context_menu.show(
        items if items is not None else ITEMS,
        x=x,
        y=y,
        on_select=callback,
        owner=owner,
        take_focus=take_focus,
    )
    runner.pump_frame()
    return handle, handle.component


class TestContextMenuGeometry:
    def test_show_at_point_uses_metrics(self, headless_runner):
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)

        handle, menu = _show(window, runner, x=40, y=50)

        assert isinstance(menu, ContextMenu)
        assert menu.get_absolute_position() == (40, 50)
        assert menu.width >= 160
        assert menu.height == 3 * 32
        assert handle.is_open is True

    def test_flips_above_when_no_space_below(self, headless_runner):
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)

        _handle, menu = _show(window, runner, x=40, y=280)
        px, py = menu.get_absolute_position()

        assert px == 40
        assert py + menu.height == 280
        assert py >= 4

    def test_clamps_inside_right_edge(self, headless_runner):
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)

        _handle, menu = _show(window, runner, x=390, y=40)
        px, py = menu.get_absolute_position()

        assert py == 40
        assert px + menu.width == 400 - 4


class TestContextMenuInteraction:
    def test_click_item_invokes_and_closes(self, headless_runner):
        selected = []
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        handle, menu = _show(window, runner, on_select=selected.append)

        px, py = menu.get_absolute_position()
        runner.click(px + 10, py + 10)

        assert selected == ["copy"]
        assert menu.visible is False
        assert handle.is_open is False

    def test_disabled_item_does_not_select_or_close(self, headless_runner):
        selected = []
        items = [MenuItem("a", "A", disabled=True), MenuItem("b", "B")]
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(window, runner, items=items, on_select=selected.append)

        px, py = menu.get_absolute_position()
        runner.click(px + 10, py + 10)

        assert selected == []
        assert menu.visible is True

    def test_outside_click_closes_and_is_consumed(self, headless_runner):
        clicks = []
        button = Button(text="B", on_click=lambda e=None: clicks.append(1))
        window = Window(title="T", width=400, height=300, child=button)
        runner = headless_runner(window)
        runner.pump_frame()
        _handle, menu = _show(window, runner, x=40, y=50)

        # 按钮在菜单矩形外
        runner.click(5, 5)

        assert clicks == []
        assert menu.visible is False

    def test_wheel_closes(self, headless_runner):
        window = Window(title="T", width=400, height=300, child=Button(text="B"))
        runner = headless_runner(window)
        runner.pump_frame()
        _handle, menu = _show(window, runner)

        # 滚轮落在下层内容上（目标路径经过 OverlayHost 捕获阶段）
        runner.dispatch_mouse(EventType.MOUSE_WHEEL, 5, 5, wheel_delta=-120)

        assert menu.visible is False

    def test_keyboard_navigation_and_enter(self, headless_runner):
        selected = []
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(window, runner, on_select=selected.append)

        runner.press_key(40)  # ArrowDown -> 第一项
        assert menu.hovered_index == 0
        runner.press_key(40)  # ArrowDown -> 第二项
        assert menu.hovered_index == 1
        runner.press_key(38)  # ArrowUp -> 第一项
        assert menu.hovered_index == 0
        runner.press_key(13)  # Enter

        assert selected == ["copy"]
        assert menu.visible is False

    def test_escape_closes(self, headless_runner):
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(window, runner)

        runner.press_key(27)  # Escape

        assert menu.visible is False

    def test_keyboard_without_focus_when_take_focus_false(self, headless_runner):
        """未聚焦的文本组件打开菜单时，键盘导航仍走宿主树遍历路径。"""
        from tiny_gui.ui import Text

        selected = []
        window = Window(title="T", width=400, height=300, child=Text(text="未聚焦文本"))
        runner = headless_runner(window)
        runner.pump_frame()
        _handle, menu = _show(window, runner, on_select=selected.append, take_focus=False)

        assert window.focus_manager.get_focused() is None
        runner.press_key(40)  # ArrowDown -> 第一项
        assert menu.hovered_index == 0
        runner.press_key(13)  # Enter

        assert selected == ["copy"]
        assert menu.visible is False

    def test_right_button_does_not_activate_item(self, headless_runner):
        selected = []
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(window, runner, on_select=selected.append)

        px, py = menu.get_absolute_position()
        runner.click(px + 10, py + 10, button="right")

        assert selected == []
        assert menu.visible is True

    def test_focus_loss_closes(self, headless_runner):
        button = Button(text="B")
        window = Window(title="T", width=400, height=300, child=button)
        runner = headless_runner(window)
        runner.pump_frame()
        _handle, menu = _show(window, runner)

        window.focus_manager.request_focus(button)

        assert menu.visible is False

    def test_focus_restored_after_close(self, headless_runner):
        button = Button(text="B")
        window = Window(title="T", width=400, height=300, child=button)
        runner = headless_runner(window)
        runner.pump_frame()
        button.request_focus()
        assert window.focus_manager.get_focused() is button
        _handle, menu = _show(window, runner)
        assert window.focus_manager.get_focused() is menu

        runner.press_key(27)

        assert window.focus_manager.get_focused() is button


class TestContextMenuLifecycle:
    def test_show_replaces_existing_menu(self, headless_runner):
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _first_handle, first = _show(window, runner, x=10, y=10)

        _second_handle, second = _show(window, runner, x=200, y=10)

        assert first.visible is False
        assert second.visible is True

    def test_owner_unmount_disposes_menu(self, headless_runner):
        owner = Column()
        window = Window(title="T", width=400, height=300, child=owner)
        runner = headless_runner(window)
        runner.pump_frame()
        _handle, menu = _show(window, runner, owner=owner)

        window.remove_child(owner)

        assert menu.visible is False
        assert getattr(menu, "_overlay_disposed", False) is True

    def test_hover_parent_opens_submenu(self, headless_runner):
        selected = []
        parent = MenuItem("parent", "Parent", children=[MenuItem("child", "Child")])
        items = [parent, MenuItem("other", "Other")]
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(window, runner, items=items, on_select=selected.append)

        px, py = menu.get_absolute_position()
        runner.move_mouse(px + 10, py + 16)
        runner.pump_frame()

        sub = menu._overlay.deepest_panel
        assert sub is not None and sub is not menu
        assert sub.parent_item is parent

        sx, sy = sub.get_absolute_position()
        runner.click(sx + 10, sy + 16)

        assert selected == ["child"]
        assert menu.visible is False

    def test_keyboard_opens_submenu_and_selects(self, headless_runner):
        selected = []
        parent = MenuItem("parent", "Parent", children=[MenuItem("child", "Child")])
        window = Window(title="T", width=400, height=300)
        runner = headless_runner(window)
        _handle, menu = _show(
            window,
            runner,
            items=[parent, MenuItem("other", "Other")],
            on_select=selected.append,
        )

        runner.press_key(40)  # ArrowDown -> parent
        runner.press_key(39)  # ArrowRight -> 展开子菜单并聚焦首项
        assert menu._overlay.deepest_panel is not menu
        runner.press_key(13)  # Enter -> 选中子项

        assert selected == ["child"]
        assert menu.visible is False
