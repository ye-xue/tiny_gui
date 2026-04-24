#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试Input组件的文本裁剪和ComponentSize功能
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Text, Input, SizedBox
from tiny_gui.theme.tokens import ComponentSize


def create_test_window():
    """创建测试窗口"""
    
    content = Column(
        children=[
            Text(text="🧪 Input 功能测试", font_size=20, bold=True),
            SizedBox(height=20),
            
            # 测试1: 长文本裁剪
            Text(text="测试1: 长文本应该被裁剪，不会溢出输入框", font_size=14, bold=True),
            SizedBox(height=10),
            Input(
                text="这是一个非常长的文本内容，用于测试当文本超过输入框宽度时是否正确被裁剪，不应该显示在输入框外面",
                placeholder="请输入..."
            ),
            SizedBox(height=20),
            
            # 测试2: ComponentSize.SMALL
            Text(text="测试2: ComponentSize.SMALL (高度24px)", font_size=14, bold=True),
            SizedBox(height=10),
            Input(placeholder="小尺寸输入框", size=ComponentSize.SMALL),
            SizedBox(height=20),
            
            # 测试3: ComponentSize.DEFAULT
            Text(text="测试3: ComponentSize.DEFAULT (高度32px)", font_size=14, bold=True),
            SizedBox(height=10),
            Input(placeholder="默认尺寸输入框", size=ComponentSize.DEFAULT),
            SizedBox(height=20),
            
            # 测试4: ComponentSize.LARGE
            Text(text="测试4: ComponentSize.LARGE (高度40px)", font_size=14, bold=True),
            SizedBox(height=10),
            Input(placeholder="大尺寸输入框", size=ComponentSize.LARGE),
            SizedBox(height=20),
            
            # 测试5: 显式参数覆盖size
            Text(text="测试5: 显式height参数覆盖size配置", font_size=14, bold=True),
            SizedBox(height=10),
            Input(
                placeholder="自定义高度50px", 
                size=ComponentSize.SMALL,  # 这个会被height覆盖
                height=50
            ),
            SizedBox(height=20),
            
            Text(text="✅ 测试说明:", type="success", font_size=12),
            Text(text="• 长文本应该被限制在输入框内", type="info", font_size=12),
            Text(text="• 三种尺寸应该有不同的高度、字体和内边距", type="info", font_size=12),
            Text(text="• 显式参数优先级高于size配置", type="info", font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    window = Window(
        title="Input 功能测试 - 文本裁剪 & ComponentSize",
        width=600,
        height=600,
        child=content
    )
    
    return window


if __name__ == "__main__":
    print("=" * 60)
    print("🧪 Input 功能测试")
    print("=" * 60)
    print("\n测试内容:")
    print("  1. 长文本裁剪 - 文本不应溢出输入框")
    print("  2. ComponentSize.SMALL - 小尺寸")
    print("  3. ComponentSize.DEFAULT - 默认尺寸")
    print("  4. ComponentSize.LARGE - 大尺寸")
    print("  5. 显式参数覆盖 - height优先级高于size")
    print("=" * 60 + "\n")
    
    window = create_test_window()
    window.run()
