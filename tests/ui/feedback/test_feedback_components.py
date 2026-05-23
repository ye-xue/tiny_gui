"""测试反馈组件：Dialog, Message, Notification, Tooltip, Loading"""

from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox, Container, Center
from tiny_gui.ui.feedback import Dialog, Message, Notification, Tooltip, Loading
from tiny_gui.core import create_signal


def test_message_creation():
    """测试 Message 组件创建"""
    message = Message(duration=2000, max_count=0)
    assert message is not None


def test_notification_creation():
    """测试 Notification 组件创建"""
    notification = Notification(position="top-right", max_count=3)
    assert notification is not None


def test_dialog_creation():
    """测试 Dialog 组件创建"""
    confirmed = [False]
    cancelled = [False]

    dialog = Dialog(
        title="确认操作",
        content="这是一个测试对话框",
        on_confirm=lambda: confirmed.__setitem__(0, True),
        on_cancel=lambda: cancelled.__setitem__(0, True)
    )
    assert dialog is not None


def test_loading_creation():
    """测试 Loading 组件创建"""
    loading = Loading(loading=False, text="加载中...")
    assert loading is not None

    loading.set_loading(True)
    assert loading.loading() == True

    loading.set_loading(False)
    assert loading.loading() == False


def test_tooltip_creation():
    """测试 Tooltip 组件创建"""
    tooltip = Tooltip(
        content="这是一个悬停提示",
        target=Button(text="悬停查看提示", type="default")
    )
    assert tooltip is not None


def test_feedback_components_in_window():
    """测试反馈组件集成到窗口"""
    message = Message(duration=2000, max_count=0)
    notification = Notification(position="top-right", max_count=3)
    dialog = Dialog(
        title="确认操作",
        content="测试对话框",
        on_confirm=lambda: None,
        on_cancel=lambda: None
    )
    loading = Loading(loading=False, text="加载中...")

    content = Column(
        children=[
            Text(text="反馈组件测试", font_size=20, bold=True),
            SizedBox(height=20),
            loading,
        ],
        spacing=10
    )

    window = Window(
        title="反馈组件测试",
        width=800,
        height=700,
        children=[
            Padding(padding=20, child=content),
            message,
            notification,
            dialog,
        ]
    )

    assert window.title == "反馈组件测试"
