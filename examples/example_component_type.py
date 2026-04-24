#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ComponentType 枚举使用示例
展示在实际项目中如何使用组件类型枚举
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.theme import ComponentType


def example_dialog_buttons():
    """示例：对话框按钮"""
    print("=" * 70)
    print("💬 对话框按钮示例")
    print("=" * 70)
    print()
    
    # 确认对话框
    print("确认删除操作：")
    print(f"  - 取消按钮: type={ComponentType.DEFAULT}")
    print(f"  - 确认按钮: type={ComponentType.DANGER}")
    print()
    
    # 保存对话框
    print("保存更改：")
    print(f"  - 取消按钮: type={ComponentType.DEFAULT}")
    print(f"  - 保存按钮: type={ComponentType.PRIMARY}")
    print()


def example_toolbar_buttons():
    """示例：工具栏按钮"""
    print("=" * 70)
    print("🛠️  工具栏按钮示例")
    print("=" * 70)
    print()
    
    print("文件操作工具栏：")
    print(f"  - 新建: type={ComponentType.DEFAULT}")
    print(f"  - 保存: type={ComponentType.PRIMARY}")
    print(f"  - 分享: type={ComponentType.INFO}")
    print()


def example_form_validation():
    """示例：表单验证状态"""
    print("=" * 70)
    print("📝 表单验证状态示例")
    print("=" * 70)
    print()
    
    print("根据验证结果显示不同颜色的提示：")
    print(f"  - 验证成功: type={ComponentType.SUCCESS}")
    print(f"  - 验证警告: type={ComponentType.WARNING}")
    print(f"  - 验证失败: type={ComponentType.DANGER}")
    print(f"  - 信息提示: type={ComponentType.INFO}")
    print()


def example_type_checking():
    """示例：类型检查"""
    print("=" * 70)
    print("🔍 类型检查示例")
    print("=" * 70)
    print()
    
    def get_button_style(button_type):
        """根据按钮类型返回样式描述"""
        if button_type == ComponentType.PRIMARY:
            return "主要操作按钮，蓝色背景"
        elif button_type == ComponentType.SUCCESS:
            return "成功操作按钮，绿色背景"
        elif button_type == ComponentType.WARNING:
            return "警告操作按钮，橙色背景"
        elif button_type == ComponentType.DANGER:
            return "危险操作按钮，红色背景"
        elif button_type == ComponentType.INFO:
            return "信息提示按钮，灰色背景"
        else:
            return "默认按钮，白色背景"
    
    # 测试各种类型
    for comp_type in ComponentType:
        style = get_button_style(comp_type)
        print(f"  {comp_type.name:10s} -> {style}")
    print()


def example_ide_autocomplete():
    """示例：IDE 自动补全优势"""
    print("=" * 70)
    print("💡 IDE 自动补全优势")
    print("=" * 70)
    print()
    
    print("❌ 使用字符串（容易出错）：")
    print("   Button(type='primay')  # 拼写错误！运行时才会发现")
    print("   Button(type='sucess')  # 拼写错误！运行时才会发现")
    print()
    
    print("✅ 使用 Enum（IDE 自动补全）：")
    print("   Button(type=ComponentType.PRIMARY)  # IDE 提示所有可用选项")
    print("   Button(type=ComponentType.SUCCESS)  # 编译时就能发现错误")
    print()
    
    print("优势：")
    print("  1. IDE 自动补全，不需要记忆字符串")
    print("  2. 编译时检查，避免运行时错误")
    print("  3. 重构安全，修改枚举名称会同步更新所有引用")
    print("  4. 类型安全，可以静态分析")
    print()


if __name__ == "__main__":
    example_dialog_buttons()
    example_toolbar_buttons()
    example_form_validation()
    example_type_checking()
    example_ide_autocomplete()
    
    print("=" * 70)
    print("✅ 所有示例完成！")
    print("=" * 70)
