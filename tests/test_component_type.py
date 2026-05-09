#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 ComponentType 枚举
展示如何使用组件类型枚举来避免拼写错误
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui.enums import ComponentType


def test_component_type():
    """测试 ComponentType 枚举"""
    
    print("=" * 70)
    print("🎨 ComponentType 枚举测试")
    print("=" * 70)
    print()
    
    # 1. 查看所有可用的组件类型
    print("1️⃣  可用的组件类型：")
    for comp_type in ComponentType:
        print(f"   - {comp_type.name}: '{comp_type.value}'")
    print()
    
    # 2. 使用示例
    print("2️⃣  使用示例：")
    print(f"   Button(text='确认', type=ComponentType.PRIMARY)")
    print(f"   Button(text='取消', type=ComponentType.DEFAULT)")
    print(f"   Button(text='成功', type=ComponentType.SUCCESS)")
    print(f"   Button(text='警告', type=ComponentType.WARNING)")
    print(f"   Button(text='危险', type=ComponentType.DANGER)")
    print(f"   Button(text='信息', type=ComponentType.INFO)")
    print()
    
    # 3. 类型比较
    print("3️⃣  类型比较示例：")
    button_type = ComponentType.DANGER
    if button_type == ComponentType.DANGER:
        print(f"   ⚠️  这是危险操作按钮，需要二次确认")
    elif button_type == ComponentType.SUCCESS:
        print(f"   ✅ 这是成功操作按钮")
    print()
    
    # 4. 防止拼写错误
    print("4️⃣  防止拼写错误：")
    print("   ❌ 错误方式: Button(type='primay')  # 拼写错误，运行时才会发现")
    print("   ✅ 正确方式: Button(type=ComponentType.PRIMARY)  # IDE 自动补全，编译时检查")
    print()
    
    # 5. 遍历所有类型创建按钮
    print("5️⃣  遍历所有类型：")
    for comp_type in ComponentType:
        print(f"   Button(text='{comp_type.name}', type=ComponentType.{comp_type.name})")
    print()
    
    # 6. 获取类型的值
    print("6️⃣  获取类型值：")
    print(f"   ComponentType.PRIMARY = '{ComponentType.PRIMARY}' (Enum member)")
    print(f"   ComponentType.PRIMARY.value = '{ComponentType.PRIMARY.value}' (string value)")
    print(f"   ComponentType.DANGER = '{ComponentType.DANGER}' (Enum member)")
    print(f"   ComponentType.DANGER.value = '{ComponentType.DANGER.value}' (string value)")
    print()
    
    print("=" * 70)
    print("✅ ComponentType 枚举测试完成！")
    print("=" * 70)


if __name__ == "__main__":
    test_component_type()
