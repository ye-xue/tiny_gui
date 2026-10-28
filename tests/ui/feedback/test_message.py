"""Message 视图组件测试。

队列 / 上限 / 自动关闭定时器属于 MessageService（见 tests/ui/services/test_message_service.py）；
本文件只覆盖视图的条目管理、布局与绘制契约。
"""

from tiny_gui.ui import MessageItem
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.ui.enums import MessagePosition, MessageType
from tiny_gui.ui.feedback.message import Message


class TestMessageView:
    def test_default_state(self):
        msg = Message()
        assert msg.message_spacing == 10
        assert msg.position == MessagePosition.TOP

    def test_custom_params(self):
        msg = Message(position="bottom", spacing=20)
        assert msg.position == MessagePosition.BOTTOM
        assert msg.message_spacing == 20

    def test_position_setter(self):
        msg = Message()
        msg.position = "bottom"
        assert msg.position == MessagePosition.BOTTOM
        msg.position = MessagePosition.TOP
        assert msg.position == MessagePosition.TOP

    def test_no_policy_api(self):
        # C1b：队列 / 上限 / 定时器在服务层，视图不重写 show 也不提供 close_message
        assert "show" not in Message.__dict__
        assert "close_message" not in Message.__dict__
        assert "active_messages" not in Message.__dict__

    def test_items_property_returns_copy(self):
        msg = Message()
        item = MessageItem("Hello")
        msg.append_item(item)

        items = msg.items
        assert items == [item]
        items.clear()
        assert msg.items == [item]

    def test_append_item_builds_parts(self):
        msg = Message()
        item = MessageItem("Hello", type=MessageType.SUCCESS)
        msg.append_item(item)

        assert msg.items == [item]
        assert set(item.parts) == {"icon", "content"}
        assert len(msg.children) == 2
        assert item.parts["content"].text == "Hello"

    def test_append_closable_item_adds_button(self):
        msg = Message()
        item = MessageItem("Close", closable=True)
        msg.append_item(item)

        assert set(item.parts) == {"icon", "content", "close"}
        assert len(msg.children) == 3

    def test_remove_item_removes_parts(self):
        msg = Message()
        item = MessageItem("Test")
        msg.append_item(item)

        msg.remove_item(item)

        assert msg.items == []
        assert msg.children == []
        assert item.parts == {}

    def test_remove_unknown_item_is_noop(self):
        msg = Message()
        msg.append_item(MessageItem("Test"))
        msg.remove_item(MessageItem("Other"))
        assert len(msg.items) == 1

    def test_clear_removes_all(self):
        msg = Message()
        for i in range(3):
            msg.append_item(MessageItem(f"message {i}"))

        msg.clear()

        assert msg.items == []
        assert msg.children == []

    def test_get_preferred_size_empty(self):
        msg = Message()
        assert msg.get_preferred_size() == (0, 0)

    def test_get_preferred_size_with_messages(self):
        msg = Message()
        msg.append_item(MessageItem("Test message"))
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
        msg.append_item(MessageItem("Test message"))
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
        msg.append_item(MessageItem("Test message"))
        constraints = BoxConstraints(min_width=0, max_width=800, min_height=0, max_height=600)
        msg.layout(constraints)
        item = msg.items[0]

        x, y, w, h = msg.paint_bounds()
        assert x > 0  # 居中绘制，不是从布局框原点开始
        assert x <= item.msg_offset_x
        assert y <= item.msg_offset_y
        assert x + w >= item.msg_offset_x + item.msg_width
        assert y + h >= item.msg_offset_y + item.msg_height

    def test_hit_test_returns_none(self):
        msg = Message()
        assert msg.hit_test(100, 100) is None

    def test_find_component_at_invisible(self):
        msg = Message()
        msg.visible = False
        msg.append_item(MessageItem("Test"))
        assert msg.find_component_at(100, 100) is None

    def test_find_component_at_visible_returns_none(self):
        msg = Message()
        msg.append_item(MessageItem("Test"))
        msg.visible = True
        result = msg.find_component_at(-100, -100)
        assert result is None

    def test_items_visible_flag(self):
        item = MessageItem("Test")
        assert item.visible is True
        item.visible = False
        assert item.visible is False
