#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试反馈组件：Dialog, Message, Notification, Tooltip, Loading
"""

import sys
import os

# 添加src目录到路径（开发时使用）
# 如果已安装包，这行可以注释掉
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox, Container, Center
from tiny_gui.ui.feedback import Dialog, Message, Notification, Tooltip, Loading
from tiny_gui.theme.styles import ThemeColors
from tiny_gui.core.reactive import ReactiveValue


def create_test_window():
    """创建包含所有反馈组件测试的窗口"""
    
    # 创建消息组件
    message = Message(duration=2000, max_count=0)
    
    # 创建通知组件
    notification = Notification(position="top-right", max_count=3)
    
    # 创建对话框组件
    dialog = Dialog(
        title="确认操作",
        content="这是一个测试对话框，确认继续吗？",
        on_confirm=lambda: print("对话框：已确认"),
        on_cancel=lambda: print("对话框：已取消")
    )
    
    # 创建Loading组件
    loading = Loading(loading=False, text="加载中...")
    
    def toggle_loading():
        """切换Loading显示状态"""
        if isinstance(loading.loading, ReactiveValue):
            loading.loading.value = not loading.loading.value
        else:
            loading.loading = not loading.loading
        print(f"Loading: {loading.loading}")
    
    def test_message():
        """测试消息提示"""
        message.success("操作成功！这是一条成功消息")
        print("显示成功消息")
    
    def test_notification():
        """测试通知"""
        notification.info("新通知", "这是一条测试通知消息")
        print("显示通知")
    
    def test_dialog():
        """测试对话框"""
        dialog.show()
        print("显示对话框")
    
    # 构建UI
    content = Column(
        children=[
            # 标题
            Text(text="反馈组件测试", font_size=20, bold=True),
            SizedBox(height=20),
            
            # Message 测试
            Text(text="1. Message 消息提示", type="primary", font_size=16, bold=True),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="成功消息", type="success", on_click=test_message),
                    SizedBox(width=10),
                    Button(text="警告消息", type="warning", on_click=lambda: message.warning("这是一条警告消息")),
                    SizedBox(width=10),
                    Button(text="错误消息", type="danger", on_click=lambda: message.error("这是一条错误消息")),
                    SizedBox(width=10),
                    Button(text="信息消息", type="primary", on_click=lambda: message.info("这是一条信息消息")),
                ]
            ),
            SizedBox(height=20),
            
            # Notification 测试
            Text(text="2. Notification 通知", type="primary", font_size=16, bold=True),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="显示通知", type="primary", on_click=test_notification),
                    SizedBox(width=10),
                    Button(text="清空通知", type="default", on_click=lambda: notification.clear()),
                ]
            ),
            SizedBox(height=20),
            
            # Dialog 测试
            Text(text="3. Dialog 对话框", type="primary", font_size=16, bold=True),
            SizedBox(height=10),
            Button(text="显示对话框", type="primary", on_click=test_dialog),
            SizedBox(height=20),
            
            # Loading 测试
            Text(text="4. Loading 加载动画", type="primary", font_size=16, bold=True),
            SizedBox(height=10),
            Button(text="切换Loading", type="primary", on_click=toggle_loading),
            SizedBox(height=10),
            loading,
            
            SizedBox(height=20),
            
            # Tooltip 测试
            Text(text="5. Tooltip 文字提示", type="primary", font_size=16, bold=True),
            SizedBox(height=10),
            Tooltip(
                content="这是一个悬停提示，鼠标移上来查看效果",
                target=Button(text="悬停查看提示", type="default")
            ),
            
            SizedBox(height=20),
            Text(text="提示：点击右上角的通知，或查看顶部的消息提示", type="info"),
        ],
        spacing=10
    )
    
    # 创建窗口
    window = Window(
        title="反馈组件测试",
        width=800,
        height=700,
        children=[
            Padding(padding=20, child=content),
            message,  # 消息组件
            notification,  # 通知组件
            dialog,  # 对话框组件
        ]
    )
    
    return window


if __name__ == "__main__":
    window = create_test_window()
    window.run()
