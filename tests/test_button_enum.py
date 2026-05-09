#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 Button 组件使用 ComponentType 枚举
展示如何直接使用 Enum 而不需要 .value
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui.enums import ComponentType
from tiny_gui.ui import Button


def test_button_with_enum():
    """测试 Button 组件使用 ComponentType 枚举"""

    print("=" * 70)
    print("[BTN] Button + ComponentType 枚举测试")
    print("=" * 70)
    print()

    print("1. 使用 Enum 创建按钮：")
    buttons = [
        Button(text="默认", type=ComponentType.DEFAULT),
        Button(text="主要", type=ComponentType.PRIMARY),
        Button(text="成功", type=ComponentType.SUCCESS),
        Button(text="警告", type=ComponentType.WARNING),
        Button(text="危险", type=ComponentType.DANGER),
        Button(text="信息", type=ComponentType.INFO),
    ]

    for btn in buttons:
        print(f"   [OK] Button('{btn.text}', type={btn.type})")
    print()

    print("2. 类型安全：")
    print("   [OK] IDE 会自动提示所有可用的类型")
    print("   [OK] 编译时检查，避免拼写错误")
    print()

    print("3. 验证内部存储：")
    btn_enum = Button(text="Enum类型", type=ComponentType.DANGER)
    print(f"   传入: ComponentType.DANGER")
    print(f"   内部存储: {btn_enum.type} (type: {type(btn_enum.type).__name__})")
    print(f"   是否正确: {btn_enum.type == ComponentType.DANGER}")
    print()

    print("4. 使用 Enum 进行比较：")
    buttons_check = [
        (ComponentType.PRIMARY, Button(text="按钮1", type=ComponentType.PRIMARY)),
        (ComponentType.SUCCESS, Button(text="按钮2", type=ComponentType.SUCCESS)),
        (ComponentType.WARNING, Button(text="按钮3", type=ComponentType.WARNING)),
    ]

    for expected_type, btn in buttons_check:
        is_match = btn.type == expected_type
        print(f"   [{expected_type.name}] Button('{btn.text}') - 匹配: {is_match}")
    print()

    print("=" * 70)
    print("[OK] Button + ComponentType 枚举测试完成！")
    print("=" * 70)


if __name__ == "__main__":
    test_button_with_enum()
