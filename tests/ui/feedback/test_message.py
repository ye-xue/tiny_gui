"""测试 Message 消息提示组件"""

from unittest.mock import MagicMock

from tiny_gui.ui.core import BoxConstraints
from tiny_gui.ui.enums import MessagePosition, MessageType
from tiny_gui.ui.feedback.message import Message


class _MockWindow(MagicMock):
    pass


class TestMessage:
    def test_default_state(self):
        msg = Message()
        assert msg.duration == 3000
        assert msg.max_count == 5
        assert msg.message_spacing == 10
        assert msg.default_closable is False
        assert msg.position == MessagePosition.TOP

    def test_custom_params(self):
        msg = Message(duration=5000, max_count=3, spacing=20, closable=True)
        assert msg.duration == 5000
        assert msg.max_count == 3
        assert msg.message_spacing == 20
        assert msg.default_closable is True

    def test_position_string(self):
        msg = Message(position="bottom")
        assert msg.position == MessagePosition.BOTTOM

    def test_position_enum(self):
        msg = Message(position=MessagePosition.TOP)
        assert msg.position == MessagePosition.TOP

    def test_position_setter(self):
        msg = Message()
        msg.position = "bottom"
        assert msg.position == MessagePosition.BOTTOM
        msg.position = MessagePosition.TOP
        assert msg.position == MessagePosition.TOP

    def test_max_count_zero_unlimited(self):
        msg = Message(max_count=0)
        assert msg.max_count == 0

    def test_show_returns_id(self):
        msg = Message()
        msg_id = msg.show("测试消息")
        assert isinstance(msg_id, int)
        assert msg_id > 0

    def test_show_creates_active_message(self):
        msg = Message()
        msg.show("Hello")
        assert len(msg.active_messages) == 1
        assert msg.active_messages[0]["content"] == "Hello"
        assert msg.active_messages[0]["type"] == MessageType.INFO

    def test_show_with_type(self):
        msg = Message()
        msg.show("成功", type="success")
        assert msg.active_messages[0]["type"] == MessageType.SUCCESS

    def test_show_with_duration(self):
        msg = Message(duration=3000)
        msg.show("Custom", duration=6000)
        assert msg.active_messages[0]["duration"] == 6000

    def test_show_with_closable(self):
        msg = Message(closable=True)
        msg.show("Can close", closable=False)
        assert msg.active_messages[0]["closable"] is False

    def test_show_uses_default_duration(self):
        msg = Message(duration=5000)
        msg.show("Default duration")
        assert msg.active_messages[0]["duration"] == 5000

    def test_show_uses_default_closable(self):
        msg = Message(closable=True)
        msg.show("Default closable")
        assert msg.active_messages[0]["closable"] is True

    def test_success_shortcut(self):
        msg = Message()
        msg.success("操作成功")
        assert msg.active_messages[0]["type"] == MessageType.SUCCESS
        assert msg.active_messages[0]["content"] == "操作成功"

    def test_warning_shortcut(self):
        msg = Message()
        msg.warning("警告")
        assert msg.active_messages[0]["type"] == MessageType.WARNING

    def test_error_shortcut(self):
        msg = Message()
        msg.error("错误")
        assert msg.active_messages[0]["type"] == MessageType.ERROR

    def test_info_shortcut(self):
        msg = Message()
        msg.info("信息")
        assert msg.active_messages[0]["type"] == MessageType.INFO

    def test_show_increments_id(self):
        msg = Message()
        id1 = msg.show("First")
        id2 = msg.show("Second")
        assert id2 > id1

    def test_close_removes_active_message(self):
        msg = Message()
        msg_id = msg.show("Test")
        assert len(msg.active_messages) == 1
        msg.close_message(msg_id)
        assert len(msg.active_messages) == 0

    def test_close_nonexistent_message(self):
        msg = Message()
        msg.show("Test")
        msg.close_message(999)
        assert len(msg.active_messages) == 1

    def test_max_count_queuing(self):
        msg = Message(max_count=2)
        msg.show("First")
        msg.show("Second")
        msg.show("Third")
        assert len(msg.active_messages) == 2
        assert len(msg.pending_messages) == 1

    def test_pending_promoted_after_close(self):
        msg = Message(max_count=2)
        id1 = msg.show("First")
        msg.show("Second")
        msg.show("Third")
        assert len(msg.pending_messages) == 1
        msg.close_message(id1)
        assert len(msg.active_messages) == 2
        assert len(msg.pending_messages) == 0

    def test_max_count_zero_no_queuing(self):
        msg = Message(max_count=0)
        msg.show("First")
        msg.show("Second")
        msg.show("Third")
        msg.show("Fourth")
        msg.show("Fifth")
        msg.show("Sixth")
        assert len(msg.active_messages) == 6
        assert len(msg.pending_messages) == 0

    def test_children_property(self):
        msg = Message()
        msg.show("Test")
        children = msg.children
        assert len(children) >= 1

    def test_all_children_not_overridden(self):
        # A7：Message 不再重写 all_children；消息部件经 children 暴露
        msg = Message()
        msg.show("Test")
        assert msg.children
        assert "all_children" not in Message.__dict__

    def test_children_property_empty(self):
        msg = Message()
        assert msg.children == []

    def test_get_preferred_size_empty(self):
        msg = Message()
        assert msg.get_preferred_size() == (0, 0)

    def test_get_preferred_size_with_messages(self):
        msg = Message()
        msg.show("Test message")
        w, h = msg.get_preferred_size()
        assert w > 0
        assert h > 0

    def test_layout_empty(self):
        msg = Message()
        constraints = BoxConstraints(min_width=0, max_width=800, min_height=0, max_height=600)
        w, h = msg.layout(constraints)
        assert w == 0
        assert h == 0

    def test_layout_with_messages(self):
        msg = Message()
        msg.show("Test message")
        constraints = BoxConstraints(min_width=0, max_width=800, min_height=0, max_height=600)
        w, h = msg.layout(constraints)
        assert w > 0
        assert h > 0

    def test_paint_bounds_empty(self):
        msg = Message()
        assert msg.paint_bounds() == (0.0, 0.0, 0.0, 0.0)

    def test_paint_bounds_covers_centered_message(self):
        """§18 溢出声明：消息在窗口内居中绘制（超出自身布局框），
        paint_bounds 必须覆盖实际绘制区域，供脏区归因/视口剔除使用。"""
        msg = Message()
        msg.show("Test message")
        constraints = BoxConstraints(min_width=0, max_width=800, min_height=0, max_height=600)
        msg.layout(constraints)
        m = msg.active_messages[0]

        x, y, w, h = msg.paint_bounds()
        assert x > 0  # 居中绘制，不是从布局框原点开始
        assert x <= m["_msg_offset_x"]
        assert y <= m["_msg_offset_y"]
        assert x + w >= m["_msg_offset_x"] + m["_msg_width"]
        assert y + h >= m["_msg_offset_y"] + m["_msg_height"]

    def test_hit_test_returns_none(self):
        msg = Message()
        assert msg.hit_test(100, 100) is None

    def test_find_component_at_invisible(self):
        msg = Message()
        msg.visible = False
        msg.show("Test")
        assert msg.find_component_at(100, 100) is None

    def test_find_component_at_visible_returns_none(self):
        msg = Message()
        msg.show("Test")
        msg.visible = True
        result = msg.find_component_at(-100, -100)
        assert result is None

    def test_default_closable_false(self):
        msg = Message()
        msg.show("No close button")
        children = msg.children
        assert len(children) == 2

    def test_closable_adds_button(self):
        msg = Message(closable=True)
        msg.show("With close button")
        children = msg.children
        assert len(children) == 3

    def test_close_from_pending(self):
        msg = Message(max_count=1)
        msg.show("Active")
        pending_id = msg.show("Pending")
        assert len(msg.pending_messages) == 1
        msg.close_message(pending_id)
        assert len(msg.pending_messages) == 0

    def test_close_then_next_pending_shown(self):
        msg = Message(max_count=1)
        active_id = msg.show("Active")
        msg.show("Pending")
        msg.close_message(active_id)
        assert len(msg.active_messages) == 1
        assert len(msg.pending_messages) == 0
