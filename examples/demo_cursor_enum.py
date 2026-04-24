"""
演示 CursorType 枚举的使用优势
"""
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.platform.cursor import CursorType


def demo_enum_benefits():
    """演示使用枚举的好处"""
    
    print("=" * 60)
    print("CursorType 枚举使用示例")
    print("=" * 60)
    
    # ✅ 1. IDE 自动补全支持
    print("\n1. IDE 自动补全:")
    print("   输入 CursorType. 后，IDE 会显示所有可用的光标类型")
    print(f"   - {CursorType.ARROW}")
    print(f"   - {CursorType.HAND}")
    print(f"   - {CursorType.IBEAM}")
    print(f"   - ...等等")
    
    # ✅ 2. 类型安全 - 编译时检查
    print("\n2. 类型安全:")
    print("   如果拼写错误，IDE 会立即提示错误")
    print("   ❌ 错误: cursor_type = 'hadn'  (运行时才发现)")
    print("   ✅ 正确: cursor_type = CursorType.HAND  (编写时就发现)")
    
    # ✅ 3. 遍历所有选项
    print("\n3. 遍历所有光标类型:")
    for cursor in CursorType:
        print(f"   - {cursor.name:15} → {cursor.value}")
    
    # ✅ 4. 安全的比较操作
    print("\n4. 安全的比较操作:")
    current_cursor = CursorType.HAND
    if current_cursor == CursorType.HAND:
        print(f"   ✓ 当前是手型光标")
    if current_cursor != CursorType.ARROW:
        print(f"   ✓ 当前不是箭头光标")
    
    # ✅ 5. 字典映射
    print("\n5. 作为字典键使用:")
    cursor_descriptions = {
        CursorType.ARROW: "默认箭头",
        CursorType.HAND: "可点击元素",
        CursorType.IBEAM: "文本输入",
        CursorType.NO: "禁止操作",
    }
    
    for cursor_type, desc in cursor_descriptions.items():
        print(f"   {cursor_type.name:15} → {desc}")
    
    # ✅ 6. 避免魔法字符串
    print("\n6. 避免魔法字符串:")
    print("   ❌ 不好: set_cursor('hand')")
    print("      - 拼写错误难以发现")
    print("      - 不知道有哪些可用值")
    print("      - 重构困难")
    print()
    print("   ✅ 好: set_cursor(CursorType.HAND)")
    print("      - 类型安全")
    print("      - IDE 自动补全")
    print("      - 易于重构和维护")
    
    print("\n" + "=" * 60)
    print("总结：使用枚举让代码更安全、更易维护！")
    print("=" * 60)


if __name__ == "__main__":
    demo_enum_benefits()
