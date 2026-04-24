#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Input 输入框组件基础功能测试
快速测试Input的核心功能
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Input, SizedBox
from tiny_gui.core.reactive_enhanced import Signal
from tiny_gui.theme.tokens import ComponentSize


def create_test_window():
    """创建Input基础功能测试窗口"""
    
    # 创建响应式变量
    text_value = Signal("")
    password_value = Signal("")
    
    # 构建UI
    content = Column(
        children=[
            Text(text="📝 Input 基础功能测试", font_size=20, bold=True),
            SizedBox(height=20),
            
            # 基础文本输入
            Text(text="1. 基础文本输入:", font_size=14, bold=True),
            Input(
                text=text_value,
                placeholder="请输入文本...",
                on_change=lambda t: print(f"文本变化: {t}")
            ),
            SizedBox(height=15),
            Text(text=f"当前值: '{text_value.value}'", type="info", font_size=12),
            SizedBox(height=20),
            
            # 密码输入
            Text(text="2. 密码输入:", font_size=14, bold=True),
            Input(
                text=password_value,
                placeholder="请输入密码...",
                input_type='password',
                on_change=lambda t: print(f"密码长度: {len(t)}")
            ),
            SizedBox(height=15),
            Text(text=f"密码长度: {len(password_value.value)}", type="warning", font_size=12),
            SizedBox(height=20),
            
            # 带长度限制
            Text(text="3. 长度限制(最多10字符):", font_size=14, bold=True),
            Input(
                placeholder="最多输入10个字符",
                max_length=10,
                on_change=lambda t: print(f"受限文本: {t} (长度: {len(t)})")
            ),
            SizedBox(height=20),
            
            # 不同尺寸（使用ComponentSize枚举）
            Text(text="4. 不同尺寸(ComponentSize):", font_size=14, bold=True),
            Input(placeholder="小尺寸", size=ComponentSize.SMALL),
            SizedBox(height=10),
            Input(placeholder="默认尺寸", size=ComponentSize.DEFAULT),
            SizedBox(height=10),
            Input(placeholder="大尺寸", size=ComponentSize.LARGE),
            SizedBox(height=20),
            
            # 多行文本
            Text(text="5. 多行文本输入:", font_size=14, bold=True),
            Input(
                placeholder="支持多行输入...\n按Enter换行",
                input_type='textarea',
                height=80,
                on_change=lambda t: print(f"多行文本: {t[:30]}...")
            ),
            SizedBox(height=20),
            
            Text(text="💡 测试提示:", type="info", font_size=12),
            Text(text="• 点击输入框获得焦点", type="info", font_size=12),
            Text(text="• 尝试输入、删除、选择文本", type="info", font_size=12),
            Text(text="• 测试键盘快捷键(Ctrl+A全选等)", type="info", font_size=12),
            Text(text="• 观察光标闪烁和定位", type="info", font_size=12),
        ],
        spacing=10
    )
    
    # 创建窗口
    window = Window(
        title="Input 基础功能测试",
        width=600,
        height=700,
        child=content
    )
    
    return window


if __name__ == "__main__":
    print("=" * 50)
    print("📝 Input 基础功能测试")
    print("=" * 50)
    print("\n测试内容:")
    print("  • 基础文本输入")
    print("  • 密码输入(掩码显示)")
    print("  • 长度限制")
    print("  • 不同尺寸")
    print("  • 多行文本输入")
    print("\n交互测试:")
    print("  • 点击输入框")
    print("  • 输入/删除文本")
    print("  • 鼠标拖拽选择")
    print("  • 键盘快捷键操作")
    print("=" * 50 + "\n")
    
    window = create_test_window()
    window.run()