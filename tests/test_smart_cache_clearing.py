"""
测试基类的智能缓存清除功能

验证 Component.on_property_update 能够自动清除常见缓存
"""

import sys
sys.path.insert(0, 'src')

from tiny_gui import create_signal
from tiny_gui.ui.core import Component


def test_base_class_auto_cache_clearing():
    """测试基类自动清除缓存的功能"""
    
    print("=" * 60)
    print("测试基类智能缓存清除")
    print("=" * 60)
    
    # 创建一个有缓存的自定义组件
    class CachedComponent(Component):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            # 在初始化后设置缓存（避免被 on_property_update 清除）
        
        def setup_cache(self):
            """手动设置缓存用于测试"""
            self._measured_size = (100, 50)
            self._lines = ["line1", "line2"]
            self._cache = {"key": "value"}
    
    # 创建响应式信号
    text_value, set_text = create_signal("initial")
    
    # 创建组件（直接传入 Signal getter）
    comp = CachedComponent(text=text_value)
    
    # 手动设置缓存
    comp.setup_cache()
    
    print(f"✅ 初始缓存状态:")
    print(f"   _measured_size: {comp._measured_size}")
    print(f"   _lines: {comp._lines}")
    print(f"   _cache: {comp._cache}")
    
    assert comp._measured_size == (100, 50)
    assert comp._lines == ["line1", "line2"]
    assert comp._cache == {"key": "value"}
    
    # 更新 text 属性（应该触发缓存清除）
    set_text("updated")
    
    print(f"\n✅ 更新后的缓存状态:")
    print(f"   _measured_size: {comp._measured_size}")
    print(f"   _lines: {comp._lines}")
    print(f"   _cache: {comp._cache}")
    
    # 验证缓存已被清除
    assert comp._measured_size is None, "_measured_size 应该被清除"
    assert comp._lines == [], "_lines 应该被清除"
    assert comp._cache == {}, "_cache 应该被清除"
    
    print("\n✅ 基类智能缓存清除测试通过！")
    print("- text 属性更新时，_measured_size 被清除")
    print("- text 属性更新时，_lines 被清除")
    print("- text 属性更新时，_cache 被清除")


def test_font_size_cache_clearing():
    """测试 font_size 属性更新时的缓存清除"""
    
    print("\n" + "=" * 60)
    print("测试 font_size 属性更新时的缓存清除")
    print("=" * 60)
    
    class CachedComponent(Component):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
        
        def setup_cache(self):
            """手动设置缓存用于测试"""
            self.font_size = 14
            self._measured_size = (100, 50)
            self._lines = ["line1"]
    
    # 创建响应式信号
    size_value, set_size = create_signal(14)
    
    # 创建组件（直接传入 Signal getter）
    comp = CachedComponent(font_size=size_value)
    
    # 手动设置缓存
    comp.setup_cache()
    
    print(f"✅ 初始 font_size: {comp.font_size}")
    print(f"   _measured_size: {comp._measured_size}")
    
    assert comp._measured_size == (100, 50)
    
    # 更新 font_size
    set_size(24)
    
    print(f"\n✅ 更新后 font_size: {comp.font_size}")
    print(f"   _measured_size: {comp._measured_size}")
    
    # 验证缓存已被清除
    assert comp._measured_size is None, "font_size 变化时 _measured_size 应该被清除"
    
    print("\n✅ font_size 缓存清除测试通过！")


def test_width_height_cache_clearing():
    """测试 width/height 属性更新时的缓存清除"""
    
    print("\n" + "=" * 60)
    print("测试 width/height 属性更新时的缓存清除")
    print("=" * 60)
    
    class CachedComponent(Component):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
        
        def setup_cache(self):
            """手动设置缓存用于测试"""
            self.width = 100
            self.height = 50
            self._measured_size = (100, 50)
    
    # 创建响应式信号
    width_value, set_width = create_signal(100)
    
    # 创建组件（直接传入 Signal getter）
    comp = CachedComponent(width=width_value)
    
    # 手动设置缓存
    comp.setup_cache()
    
    print(f"✅ 初始 width: {comp.width}")
    print(f"   _measured_size: {comp._measured_size}")
    
    assert comp._measured_size == (100, 50)
    
    # 更新 width
    set_width(200)
    
    print(f"\n✅ 更新后 width: {comp.width}")
    print(f"   _measured_size: {comp._measured_size}")
    
    # 验证缓存已被清除
    assert comp._measured_size is None, "width 变化时 _measured_size 应该被清除"
    
    print("\n✅ width/height 缓存清除测试通过！")


def test_non_cached_props_no_clearing():
    """测试不影响测量的属性不会清除缓存"""
    
    print("\n" + "=" * 60)
    print("测试不影响测量的属性")
    print("=" * 60)
    
    class CachedComponent(Component):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
        
        def setup_cache(self):
            """手动设置缓存用于测试"""
            self.custom_prop = "value"
            self._measured_size = (100, 50)
            self._lines = ["line1"]
    
    # 创建响应式信号
    custom_value, set_custom = create_signal("value")
    
    # 创建组件（直接传入 Signal getter）
    comp = CachedComponent(custom_prop=custom_value)
    
    # 手动设置缓存
    comp.setup_cache()
    
    print(f"✅ 初始 custom_prop: {comp.custom_prop}")
    print(f"   _measured_size: {comp._measured_size}")
    print(f"   _lines: {comp._lines}")
    
    assert comp._measured_size == (100, 50)
    assert comp._lines == ["line1"]
    
    # 更新 custom_prop（不应该清除缓存）
    set_custom("new_value")
    
    print(f"\n✅ 更新后 custom_prop: {comp.custom_prop}")
    print(f"   _measured_size: {comp._measured_size}")
    print(f"   _lines: {comp._lines}")
    
    # 验证缓存没有被清除（因为 custom_prop 不在影响测量的属性列表中）
    assert comp._measured_size == (100, 50), "custom_prop 变化时不应该清除 _measured_size"
    assert comp._lines == ["line1"], "custom_prop 变化时不应该清除 _lines"
    
    print("\n✅ 不影响测量的属性测试通过！")
    print("- custom_prop 变化时，缓存保持不变")


if __name__ == "__main__":
    test_base_class_auto_cache_clearing()
    test_font_size_cache_clearing()
    test_width_height_cache_clearing()
    test_non_cached_props_no_clearing()
    
    print("\n" + "=" * 60)
    print("🎉 所有测试完成！")
    print("=" * 60)
    print("\n架构优势：")
    print("1. ✅ 基类提供智能的默认缓存清除逻辑")
    print("2. ✅ 自动处理常见的测量相关属性")
    print("3. ✅ 减少子类的重复代码")
    print("4. ✅ 保持统一和可扩展性")
