from unittest.mock import MagicMock

from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Notification
from tiny_gui.ui.enums import NotificationPosition
from tiny_gui.ui.feedback.notification import NotificationItem


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.timer_manager = MagicMock()
        self.focus_manager = MagicMock()
        self.wm = MagicMock()
        self.hwnd = 12345

    def __bool__(self):
        return True


class TestNotification:
    def test_default(self):
        n = Notification()
        assert n.position == NotificationPosition.TOP_RIGHT

    def test_position_string(self):
        n = Notification(position="top-right")
        assert n.position == NotificationPosition.TOP_RIGHT

    def test_max_count(self):
        n = Notification(max_count=5)
        assert n.max_count == 5

    def test_layout(self):
        n = Notification()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = n.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_add_item_schedules_timer(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        n.add_item(NotificationItem(title="标题", duration=3.0))
        root.timer_manager.set_timer.assert_called()
        assert n._items[0].timer_id is not None

    def test_add_item_without_duration_no_timer(self):
        n = Notification()
        n.add_item(NotificationItem(title="标题", duration=0))
        assert n._items[0].timer_id is None

    def test_remove_item_kills_timer(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        item = NotificationItem(title="标题", duration=3.0)
        n.add_item(item)
        n.remove_item(0)
        root.timer_manager.kill_timer.assert_called()

    def test_timeout_removes_item(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        n.add_item(NotificationItem(title="标题", duration=3.0))
        assert len(n._items) == 1
        # 模拟定时器回调
        callback = root.timer_manager.set_timer.call_args[0][0]
        callback()
        assert len(n._items) == 0

    def test_no_frame_loop_registration(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        n.add_item(NotificationItem(title="标题", duration=3.0))
        root.animation_manager.register.assert_not_called()

    def test_max_count_evicts_oldest(self):
        n = Notification(max_count=2)
        for title in ("第一条", "第二条", "第三条"):
            n.add_item(NotificationItem(title=title))
        assert [item.title for item in n._items] == ["第二条", "第三条"]

    def test_max_count_zero_unlimited(self):
        n = Notification(max_count=0)
        for title in ("第一条", "第二条", "第三条"):
            n.add_item(NotificationItem(title=title))
        assert len(n._items) == 3


class TestNotificationPositioning:
    """position/offset 决定通知堆叠的绘制原点（布局框仍由层定位在 (0, 0)）。"""

    @staticmethod
    def _layout(n, width=800, height=600):
        n.add_item(NotificationItem(title="标题"))
        n.layout(BoxConstraints(0, width, 0, height))
        return n

    def test_default_top_right(self):
        width = theme_manager.current_theme.notification_width
        n = self._layout(Notification())
        assert (n._origin_x, n._origin_y) == (800 - 16 - width, 16)

    def test_top_left(self):
        n = self._layout(Notification(position="top-left"))
        assert (n._origin_x, n._origin_y) == (16, 16)

    def test_bottom_right_anchors_stack_height(self):
        n = self._layout(Notification(position=NotificationPosition.BOTTOM_RIGHT))
        assert n._origin_x == 800 - 16 - n.width
        assert n._origin_y == 600 - 16 - n.height

    def test_bottom_left_custom_offset(self):
        n = self._layout(Notification(position="bottom-left", offset=40))
        assert n._origin_x == 40
        assert n._origin_y == 600 - 40 - n.height

    def test_resize_recomputes_origin(self):
        n = self._layout(Notification())
        n.layout(BoxConstraints(0, 500, 0, 400))
        assert n._origin_x == 500 - 16 - n.width
        assert n._origin_y == 16

    def test_render_translates_to_origin(self):
        ctx = MagicMock()
        n = self._layout(Notification())
        n._render_item = MagicMock()
        n.render(ctx)
        ctx.translate.assert_called_once_with(n._origin_x, n._origin_y)
        ctx.save.assert_called_once()
        ctx.restore.assert_called_once()

    def test_render_skips_empty_stack(self):
        ctx = MagicMock()
        n = Notification()
        n.layout(BoxConstraints(0, 800, 0, 600))
        n.render(ctx)
        ctx.translate.assert_not_called()

    def test_find_component_at_uses_drawn_rect(self):
        n = self._layout(Notification())
        assert n.find_component_at(n._origin_x + 1, n._origin_y + 1) is n
        assert n.find_component_at(n._origin_x - 1, n._origin_y) is None
        assert n.find_component_at(1, 1) is None

    def test_hit_test_uses_drawn_rect(self):
        n = self._layout(Notification())
        assert n.hit_test(n._origin_x + 1, n._origin_y + 1) is True
        assert n.hit_test(1, 1) is False

    def test_paint_bounds_cover_drawn_rect(self):
        n = self._layout(Notification())
        x, y, w, h = n.paint_bounds()
        assert (x, y) == (n._origin_x, n._origin_y)
        assert w >= n.width
        assert h >= n.height

    def test_mouse_move_close_hit_uses_drawn_rect(self):
        n = self._layout(Notification())
        root = _MockRoot()
        n.parent = root
        close_x = n._origin_x + n.width - 15
        close_y = n._origin_y + 18
        event = MagicMock()
        event.local_x = close_x
        event.local_y = close_y
        n._handle_mouse_move(event)
        assert n._hovered_close == 0
