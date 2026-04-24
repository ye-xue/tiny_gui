#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试Message组件的新功能：
1. 单个消息独立设置销毁时间
2. 独立的关闭按钮
3. 手动关闭消息
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox, Divider
from tiny_gui.ui.feedback import Message


def create_test_window():
    """创建测试窗口"""
    
    # 创建消息组件（默认不显示关闭按钮）
    message = Message(duration=3000, max_count=5, closable=False)
    
    def test_default_message():
        """测试默认消息（3秒后自动消失）"""
        msg_id = message.info("这是一条默认消息，3秒后自动消失")
        print(f"显示默认消息，ID: {msg_id}")
    
    def test_custom_duration():
        """测试自定义销毁时间"""
        msg_id = message.success("这条消息会显示5秒", duration=5000)
        print(f"显示自定义时长消息，ID: {msg_id}")
    
    def test_closable_message():
        """测试带关闭按钮的消息"""
        msg_id = message.warning("这条消息有关闭按钮，可以手动关闭", closable=True)
        print(f"显示可关闭消息，ID: {msg_id}")
    
    def test_both_features():
        """测试同时使用自定义时长和关闭按钮"""
        msg_id = message.error("自定义8秒 + 关闭按钮", duration=8000, closable=True)
        print(f"显示双特性消息，ID: {msg_id}")
    
    def test_manual_close():
        """测试手动关闭消息"""
        msg_id = message.info("这条消息可以通过代码手动关闭", duration=10000, closable=True)
        print(f"显示消息，ID: {msg_id}，将在2秒后手动关闭")
        
        # 2秒后手动关闭
        import threading
        def auto_close():
            import time
            time.sleep(2)
            message.close(msg_id)
            print(f"手动关闭消息，ID: {msg_id}")
        
        thread = threading.Thread(target=auto_close)
        thread.daemon = True
        thread.start()
    
    # 构建UI
    content = Column(
        children=[
            # 标题
            Text(text="Message 新功能测试", font_size=20, bold=True),
            SizedBox(height=10),
            Text(text="测试单个消息的独立配置", type="info"),
            SizedBox(height=20),
            
            # 测试按钮
            Text(text="1. 默认消息（3秒自动消失）", font_size=14, bold=True),
            SizedBox(height=5),
            Button(text="显示默认消息", type="primary", on_click=test_default_message),
            SizedBox(height=15),
            
            Text(text="2. 自定义销毁时间（5秒）", font_size=14, bold=True),
            SizedBox(height=5),
            Button(text="显示5秒消息", type="success", on_click=test_custom_duration),
            SizedBox(height=15),
            
            Text(text="3. 带关闭按钮的消息", font_size=14, bold=True),
            SizedBox(height=5),
            Button(text="显示可关闭消息", type="warning", on_click=test_closable_message),
            SizedBox(height=15),
            
            Text(text="4. 自定义时长 + 关闭按钮", font_size=14, bold=True),
            SizedBox(height=5),
            Button(text="显示双特性消息", type="danger", on_click=test_both_features),
            SizedBox(height=15),
            
            Text(text="5. 手动关闭消息", font_size=14, bold=True),
            SizedBox(height=5),
            Button(text="显示并自动关闭", type="info", on_click=test_manual_close),
            SizedBox(height=15),
            
            Divider(),
            SizedBox(height=10),
            Text(text="提示：消息会显示在窗口顶部中央", type="info", font_size=12),
        ],
        spacing=10
    )
    
    # 创建窗口
    window = Window(
        title="Message 新功能测试",
        width=800,
        height=600,
        children=[
            Padding(padding=20, child=content),
            message,  # 消息组件
        ]
    )
    
    return window


if __name__ == "__main__":
    print("=" * 60)
    print("Message 新功能测试")
    print("=" * 60)
    print("功能说明：")
    print("  1. 每个消息可以独立设置销毁时间（duration参数）")
    print("  2. 每个消息可以独立设置是否显示关闭按钮（closable参数）")
    print("  3. 可以通过消息ID手动关闭消息（close方法）")
    print("=" * 60)
    print()
    
    window = create_test_window()
    window.run()
