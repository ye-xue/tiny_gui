"""
响应式标识功能示例

展示如何使用 is_reactive() 和 get_reactive_type() 来识别响应式数据
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, create_computed, is_reactive, get_reactive_type


def main():
    print("=" * 60)
    print("响应式标识功能示例")
    print("=" * 60)
    
    # ✅ 创建 Signal 和 Computed
    count, set_count = create_signal(0)
    double = create_computed(lambda: count() * 2)
    message = create_computed(lambda: f"Count is {count()}")
    
    print("\n1️⃣  使用 is_reactive() 判断是否是响应式")
    print("-" * 60)
    print(f"   count (Signal):     {is_reactive(count)}")
    print(f"   double (Computed):  {is_reactive(double)}")
    print(f"   message (Computed): {is_reactive(message)}")
    print(f"   'Hello' (字符串):   {is_reactive('Hello')}")
    print(f"   123 (整数):         {is_reactive(123)}")
    print(f"   lambda: 1 (函数):   {is_reactive(lambda: 1)}")
    
    print("\n2️⃣  使用 get_reactive_type() 获取类型")
    print("-" * 60)
    print(f"   count:     {get_reactive_type(count)}")
    print(f"   double:    {get_reactive_type(double)}")
    print(f"   message:   {get_reactive_type(message)}")
    print(f"   'Hello':   {get_reactive_type('Hello')}")
    
    print("\n3️⃣  直接访问标识属性（高级用法）")
    print("-" * 60)
    print(f"   count._is_reactive_getter: {getattr(count, '_is_reactive_getter', None)}")
    print(f"   count._reactive_type:      {getattr(count, '_reactive_type', None)}")
    print(f"   double._is_reactive_getter: {getattr(double, '_is_reactive_getter', None)}")
    print(f"   double._reactive_type:      {getattr(double, '_reactive_type', None)}")
    
    print("\n4️⃣  实际应用场景")
    print("-" * 60)
    print("   场景：在组件中判断传入的属性是否需要订阅")
    print()
    print("   def __init__(self, text=\"\", **kwargs):")
    print("       # 检查 text 是否是响应式 getter")
    print("       if is_reactive(text):")
    print("           # 创建订阅，自动更新")
    print("           self._subscribe_to_reactive('text', text)")
    print("       else:")
    print("           # 直接设置普通值")
    print("           self._text = text")
    
    print("\n5️⃣  区分 Signal 和 Computed")
    print("-" * 60)
    values = [
        ("count (Signal)", count),
        ("double (Computed)", double),
        ("静态文本", "Hello"),
    ]
    
    for name, value in values:
        reactive_type = get_reactive_type(value)
        if reactive_type == 'signal':
            print(f"   {name:20s} → 📡 Signal (可读写)")
        elif reactive_type == 'computed':
            print(f"   {name:20s} → 🔢 Computed (只读计算)")
        else:
            print(f"   {name:20s} → 📝 静态值")
    
    print("\n" + "=" * 60)
    print("✅ 响应式标识让框架能够准确识别和管理响应式数据！")
    print("=" * 60)


if __name__ == "__main__":
    main()
