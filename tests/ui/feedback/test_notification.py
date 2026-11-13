"""Notification 视图组件测试。

max_count / 自动关闭定时器属于 NotificationService
（见 tests/ui/services/test_notification_service.py）；本文件覆盖视图的
条目管理、布局、绘制与命中契约。
"""

from unittest.mock import MagicMock

from tiny_gui.ui import BoxConstraints, Notification
from tiny_gui.ui._metrics import notification_metrics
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


class TestNotificationView:
    def test_default(self):
        n = Notification()
        assert n.placement == NotificationPosition.TOP_RIGHT
        assert n.items == []

    def test_position_string(self):
        n = Notification(placement="top-right")
        assert n.placement == NotificationPosition.TOP_RIGHT

    def test_add_item_appends_without_policy(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        item = NotificationItem(title="标题", duration=3.0)

        n.add_item(item)

        assert n.items == [item]
        assert item.timer_id is None
        root.timer_manager.set_timer.assert_not_called()

    def test_add_item_does_not_trim(self):
        n = Notification()
        for title in ("第一条", "第二条", "第三条"):
            n.add_item(NotificationItem(title=title))
        assert [item.title for item in n.items] == ["第一条", "第二条", "第三条"]

    def test_remove_item_calls_on_close_and_callback(self):
        n = Notification()
        closed = []
        removed = []
        n.on_item_removed = removed.append
        item = NotificationItem(title="标题", on_close=lambda: closed.append("closed"))
        n.add_item(item)

        n.remove_item(0)

        assert n.items == []
        assert closed == ["closed"]
        assert removed == [item]

    def test_remove_invalid_index_is_noop(self):
        n = Notification()
        n.add_item(NotificationItem(title="标题"))
        n.remove_item(5)
        assert len(n.items) == 1

    def test_hover_close_removes_item(self):
        n = Notification()
        n.add_item(NotificationItem(title="标题", on_close=lambda: None))
        n._hovered_close = 0

        n._handle_mouse_down(MagicMock())

        assert n.items == []

    def test_no_timer_dependency(self):
        # C1c：视图不再自行调度/清理定时器
        assert "_schedule_auto_close" not in Notification.__dict__
        assert "max_count" not in Notification.__dict__

    def test_layout(self):
        n = Notification()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = n.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_no_frame_loop_registration(self):
        root = _MockRoot()
        n = Notification()
        n.parent = root
        n.add_item(NotificationItem(title="标题", duration=3.0))
        root.animation_manager.register.assert_not_called()


class TestNotificationPositioning:
    """position/offset 决定通知堆叠的绘制原点（布局框仍由层定位在 (0, 0)）。"""

    @staticmethod
    def _layout(n, width=800, height=600):
        n.add_item(NotificationItem(title="标题"))
        n.layout(BoxConstraints(0, width, 0, height))
        return n

    def test_default_top_right(self):
        width = notification_metrics()["width"]
        n = self._layout(Notification())
        assert (n._origin_x, n._origin_y) == (800 - 16 - width, 16)

    def test_top_left(self):
        n = self._layout(Notification(placement="top-left"))
        assert (n._origin_x, n._origin_y) == (16, 16)

    def test_bottom_right_anchors_stack_height(self):
        n = self._layout(Notification(placement=NotificationPosition.BOTTOM_RIGHT))
        assert n._origin_x == 800 - 16 - n.width
        assert n._origin_y == 600 - 16 - n.height

    def test_bottom_left_custom_offset(self):
        n = self._layout(Notification(placement="bottom-left", offset=40))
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

    def test_icon_component_cached_across_renders(self):
        """图标组件在首次渲染时缓存到条目上，后续渲染不重建"""
        ctx = MagicMock()
        n = self._layout(Notification())
        n.render(ctx)
        item = n._items[0]
        first_icon = item.icon
        assert first_icon is not None
        n.render(ctx)
        assert item.icon is first_icon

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
