from unittest.mock import MagicMock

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
        assert n._max_count == 5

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
