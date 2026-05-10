from tiny_gui.ui import Component, BoxConstraints, Notification
from tiny_gui.ui.enums import NotificationPosition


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
