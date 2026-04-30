"""
测试 on_property_update 方法

验证组件基类提供统一的属性更新钩子
"""

import sys
sys.path.insert(0, 'src')

from tiny_gui import create_signal
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.layouts.column import Column


def test_on_property_update_hook():
    """测试组件的 on_property_update 钩子被正确调用"""
    
    print("=" * 60)
    print("测试 on_property_update 钩子")
    print("=" * 60)
    
    # 创建响应式信号
    count, set_count = create_signal(0)
    
    # 创建组件（直接传入 Signal getter）
    text_comp = Text(text=count, font_size=24)
    
    print(f"✅ 初始值: {text_comp.text}")
    assert text_comp.text == 0
    
    # 更新信号
    set_count(5)
    
    print(f"✅ 更新后: {text_comp.text}")
    assert text_comp.text == 5
    
    # 验证缓存已清除（Text 组件的特殊处理）
    assert text_comp._measured_size is None, "Text 组件的测量缓存应该被清除"
    assert text_comp._lines == [], "Text 组件的行缓存应该被清除"
    
    print("\n✅ 所有测试通过！")
    print("- 响应式组件正确调用了组件的 on_property_update 方法")
    print("- Text 组件正确清除了测量缓存")
    print("- 组件基类提供了统一的属性更新接口")


def test_custom_component_override():
    """测试自定义组件可以重写 on_property_update"""
    
    print("\n" + "=" * 60)
    print("测试自定义组件重写 on_property_update")
    print("=" * 60)
    
    # 创建一个自定义组件
    class CustomText(Text):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.update_log = []
        
        def on_property_update(self, prop_name, old_value, new_value):
            """记录所有属性更新"""
            self.update_log.append({
                'prop': prop_name,
                'old': old_value,
                'new': new_value
            })
            # 调用父类实现
            super().on_property_update(prop_name, old_value, new_value)
    
    # 创建响应式信号
    value, set_value = create_signal("initial")
    
    # 创建自定义组件（直接传入 Signal getter）
    custom = CustomText(text=value)
    
    print(f"✅ 初始值: {custom.text}")
    assert custom.text == "initial"
    assert len(custom.update_log) == 0  # 初始化时不会触发 on_property_update
    
    # 更新信号
    set_value("updated")
    
    print(f"✅ 更新后: {custom.text}")
    assert custom.text == "updated"
    assert len(custom.update_log) == 1
    assert custom.update_log[0]['prop'] == 'text'
    assert custom.update_log[0]['old'] == "initial"
    assert custom.update_log[0]['new'] == "updated"
    
    print("\n✅ 自定义组件测试通过！")
    print("- 自定义组件成功重写了 on_property_update")
    print("- 能够记录属性更新历史")
    print("- 仍然调用了父类的默认行为")


if __name__ == "__main__":
    test_on_property_update_hook()
    test_custom_component_override()
    
    print("\n" + "=" * 60)
    print("🎉 所有测试完成！")
    print("=" * 60)
    print("\n架构优势：")
    print("1. ✅ 响应式系统不依赖具体组件的实现细节")
    print("2. ✅ 组件基类提供统一的属性更新接口")
    print("3. ✅ 子类可以自定义属性更新逻辑")
    print("4. ✅ 符合开闭原则和单一职责原则")
