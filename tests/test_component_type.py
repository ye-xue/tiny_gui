#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 ComponentType 枚举
展示如何使用组件类型枚举来避免拼写错误
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui.enums import ComponentType


def test_component_type():
    """测试 ComponentType 枚举"""

    print("=" * 70)
    print("[TYPE] ComponentType 枚举测试")
    print("=" * 70)
    print()

    print("1. 可用的组件类型：")
    for comp_type in ComponentType:
        print(f"   - {comp_type.name}: '{comp_type.value}'")
    print()

    print("2. 使用示例：")
    print("   Button(text='确认', type=ComponentType.PRIMARY)")
    print("   Button(text='取消', type=ComponentType.DEFAULT)")
    print("   Button(text='成功', type=ComponentType.SUCCESS)")
    print("   Button(text='警告', type=ComponentType.WARNING)")
    print("   Button(text='危险', type=ComponentType.DANGER)")
    print("   Button(text='信息', type=ComponentType.INFO)")
    print()

    print("3. 类型比较示例：")
    button_type = ComponentType.DANGER
    if button_type == ComponentType.DANGER:
        print("   [!] 这是危险操作按钮，需要二次确认")
    elif button_type == ComponentType.SUCCESS:
        print("   [OK] 这是成功操作按钮")
    print()

    print("4. 防止拼写错误：")
    print("   [OK] Button(type=ComponentType.PRIMARY)  // IDE 自动补全，编译时检查")
    print()

    print("5. 遍历所有类型：")
    for comp_type in ComponentType:
        print(f"   Button(text='{comp_type.name}', type=ComponentType.{comp_type.name})")
    print()

    print("6. 获取类型值：")
    print(f"   ComponentType.PRIMARY = '{ComponentType.PRIMARY}' (Enum member)")
    print(f"   ComponentType.PRIMARY.value = '{ComponentType.PRIMARY.value}' (string value)")
    print(f"   ComponentType.DANGER = '{ComponentType.DANGER}' (Enum member)")
    print(f"   ComponentType.DANGER.value = '{ComponentType.DANGER.value}' (string value)")
    print()

    print("=" * 70)
    print("[OK] ComponentType 枚举测试完成！")
    print("=" * 70)


if __name__ == "__main__":
    test_component_type()
