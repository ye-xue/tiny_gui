"""
测试Message组件完全透明，子组件自己负责hit_test
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Window
from tiny_gui.ui.layouts import Column, Row, SizedBox
from tiny_gui.ui.display import Button, Text
from tiny_gui.ui.feedback import Message


def test_message_transparent_container():
    """测试Message组件作为透明容器"""

    message = Message(duration=5000, max_count=5)

    click_count = 0

    def show_messages():
        nonlocal click_count
        click_count += 1

        message.success("操作成功！这是一条成功消息")
        message.success("操作成功！这是一条成功消息")
        message.success("操作成功！这是一条成功消息")

    window = Window(
        title="测试Message透明容器",
        width=1200,
        height=700,
        children=[
            Column(
                children=[
                    Text(text="反馈组件测试", font_size=20),
                    SizedBox(height=20),
                    Text(text="1. Message 消息提示", font_size=16, type="primary"),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Button(text="成功消息", on_click=show_messages, type="success"),
                            SizedBox(width=15),
                            Button(text="警告消息", on_click=lambda: message.warning("操作警告！"), type="warning"),
                            SizedBox(width=15),
                            Button(text="错误消息", on_click=lambda: message.error("操作失败！"), type="danger"),
                            SizedBox(width=15),
                            Button(text="信息消息", on_click=lambda: message.info("操作信息！"), type="primary"),
                        ]
                    ),
                ]
            ),
            message
        ]
    )

    assert window is not None
    assert window.window_title == "测试Message透明容器"
    assert message.duration == 5000
    assert message.max_count == 5
    assert len(window._children) == 2


if __name__ == "__main__":
    test_message_transparent_container()
    window = Window(
        title="测试Message透明容器",
        width=800,
        height=600,
        children=[
            Column(
                children=[
                    Text(text="反馈组件测试", font_size=20),
                ]
            ),
        ]
    )
    window.run()
