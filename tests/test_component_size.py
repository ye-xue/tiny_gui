#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 ComponentSize 枚举
展示如何使用组件尺寸枚举
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui.enums import ComponentSize
from tiny_gui.ui import Button


def test_component_size():
    """测试 ComponentSize 枚举"""
    
    print("=" * 70)
    print("📏 ComponentSize 枚举测试")
    print("=" * 70)
    print()
    
    # 1. 查看所有可用的尺寸
    print("1️⃣  可用的组件尺寸：")
    for size in ComponentSize:
        print(f"   - {size.name}: '{size.value}'")
    print()
    
    # 2. 使用 Enum 创建按钮
    print("2️⃣  使用 Enum 创建按钮：")
    buttons = [
        Button(text="小按钮", size=ComponentSize.SMALL),
        Button(text="默认按钮", size=ComponentSize.DEFAULT),
        Button(text="大按钮", size=ComponentSize.LARGE),
    ]
    
    for btn in buttons:
        print(f"   ✅ Button('{btn.text}', size={btn.size})")
        print(f"      - 高度: {btn._base_height}px")
        print(f"      - 字体: {btn.font_size}px")
        print(f"      - 内边距: {btn.padding_x}px")
    print()
    
    # 3. 验证内部存储的是 Enum
    print("3️⃣  验证内部存储：")
    btn = Button(text="测试", size=ComponentSize.LARGE)
    print(f"   传入: ComponentSize.LARGE")
    print(f"   内部存储: {btn.size} (type: {type(btn.size).__name__})")
    print(f"   是否正确: {btn.size == ComponentSize.LARGE}")
    print()
    
    # 4. 使用 Enum 进行比较
    print("4️⃣  使用 Enum 进行比较：")
    sizes_check = [
        (ComponentSize.SMALL, Button(text="按钮1", size=ComponentSize.SMALL)),
        (ComponentSize.DEFAULT, Button(text="按钮2", size=ComponentSize.DEFAULT)),
        (ComponentSize.LARGE, Button(text="按钮3", size=ComponentSize.LARGE)),
    ]
    
    for expected_size, btn in sizes_check:
        is_match = btn.size == expected_size
        print(f"   [{expected_size.name}] Button('{btn.text}') - 匹配: {is_match}")
    print()
    
    # 5. IDE 自动补全优势
    print("5️⃣  IDE 自动补全优势：")
    print("   ❌ 错误方式: Button(size='smal')  # 拼写错误！")
    print("   ✅ 正确方式: Button(size=ComponentSize.SMALL)  # IDE 提示所有选项")
    print()
    
    print("=" * 70)
    print("✅ ComponentSize 枚举测试完成！")
    print("=" * 70)


if __name__ == "__main__":
    test_component_size()
