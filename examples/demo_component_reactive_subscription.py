"""
演示组件自动响应式订阅功能

展示如何在不编写任何额外代码的情况下，让组件自动订阅响应式数据。
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import (
    create_signal, 
    create_computed,
    Window,
    Column,
)
from tiny_gui.ui.display.text import Text


def demo_basic_subscription():
    """演示1: 基本的 Signal 订阅"""
    print("=" * 70)
    print("演示1: 基本的 Signal 订阅")
    print("=" * 70)
    
    # 创建响应式信号
    message, set_message = create_signal("Hello, World!")
    
    # ✅ 直接传入 Signal getter，组件会自动订阅
    text_comp = Text(text=message, font_size=20)
    
    print(f"初始值: {text_comp.text}")
    
    # 更新 Signal
    set_message("响应式更新成功！")
    print(f"更新后: {text_comp.text}")
    print()


def demo_multiple_signals():
    """演示2: 同时订阅多个 Signal"""
    print("=" * 70)
    print("演示2: 同时订阅多个 Signal")
    print("=" * 70)
    
    # 创建多个响应式信号
    title, set_title = create_signal("用户信息")
    name, set_name = create_signal("张三")
    age, set_age = create_signal(25)
    
    # ✅ 组件可以同时订阅多个响应式属性
    title_text = Text(text=title, font_size=24, bold=True)
    name_text = Text(text=name, font_size=18)
    age_text = Text(text=age, font_size=18)
    
    print(f"标题: {title_text.text}")
    print(f"姓名: {name_text.text}")
    print(f"年龄: {age_text.text}")
    
    # 更新所有 Signal
    set_title("更新后的标题")
    set_name("李四")
    set_age(30)
    
    print(f"\n更新后:")
    print(f"标题: {title_text.text}")
    print(f"姓名: {name_text.text}")
    print(f"年龄: {age_text.text}")
    print()


def demo_computed():
    """演示3: 订阅 Computed"""
    print("=" * 70)
    print("演示3: 订阅 Computed（计算属性）")
    print("=" * 70)
    
    # 创建基础 Signal
    first_name, set_first = create_signal("张")
    last_name, set_last = create_signal("三")
    
    # 创建 Computed
    full_name = create_computed(lambda: f"{first_name()} {last_name()}")
    
    # ✅ 组件可以订阅 Computed
    name_text = Text(text=full_name, font_size=20)
    
    print(f"完整姓名: {name_text.text}")
    
    # 更新基础 Signal，Computed 会自动重新计算
    set_first("李")
    print(f"更新 first_name 后: {name_text.text}")
    
    set_last("四")
    print(f"更新 last_name 后: {name_text.text}")
    print()


def demo_mixed_reactive_static():
    """演示4: 混合使用响应式和静态值"""
    print("=" * 70)
    print("演示4: 混合使用响应式和静态值")
    print("=" * 70)
    
    # 创建响应式信号
    dynamic_text, set_dynamic = create_signal("这是响应式文本")
    
    # ✅ 某些属性是响应式的，某些是静态的
    text1 = Text(text=dynamic_text, font_size=16)  # text 是响应式
    text2 = Text(text="这是静态文本", font_size=16)  # 全部是静态
    
    print(f"响应式文本: {text1.text}")
    print(f"静态文本: {text2.text}")
    
    # 更新 Signal
    set_dynamic("响应式文本已更新")
    
    print(f"\n更新后:")
    print(f"响应式文本: {text1.text}")
    print(f"静态文本: {text2.text} (保持不变)")
    print()


def demo_cleanup():
    """演示5: 组件清理时自动取消订阅"""
    print("=" * 70)
    print("演示5: 组件清理时自动取消订阅")
    print("=" * 70)
    
    # 创建响应式信号
    counter, set_counter = create_signal(0)
    
    # 创建组件
    counter_text = Text(text=counter, font_size=18)
    
    print(f"初始计数: {counter_text.text}")
    print(f"订阅数量: {len(counter_text._reactive_subscriptions)}")
    
    # 更新几次
    set_counter(1)
    set_counter(2)
    print(f"更新后计数: {counter_text.text}")
    
    # ✅ 清理组件
    print("\n清理组件...")
    counter_text.unmount()
    print(f"清理后订阅数量: {len(counter_text._reactive_subscriptions)}")
    
    # 再次更新 Signal，组件不应再响应
    set_counter(999)
    print(f"Signal 更新为 999，但组件值保持: {counter_text.text}")
    print()


def demo_real_world_scenario():
    """演示6: 实际应用场景 - 用户资料卡片"""
    print("=" * 70)
    print("演示6: 实际应用场景 - 用户资料卡片")
    print("=" * 70)
    
    # 模拟用户数据（响应式）
    user_name, set_user_name = create_signal("王小明")
    user_email, set_user_email = create_signal("wang@example.com")
    user_level, set_user_level = create_signal(5)
    
    # 创建计算属性
    level_display = create_computed(lambda: f"等级: {'⭐' * user_level()}")
    
    # ✅ 创建用户资料卡片组件
    name_label = Text(text=user_name, font_size=20, bold=True)
    email_label = Text(text=user_email, font_size=14)
    level_label = Text(text=level_display, font_size=16)
    
    print("用户资料卡片:")
    print(f"  姓名: {name_label.text}")
    print(f"  邮箱: {email_label.text}")
    print(f"  {level_label.text}")
    
    # 模拟数据更新
    print("\n用户升级了！")
    set_user_level(10)
    print(f"  {level_label.text}")
    
    print("\n用户更新了邮箱！")
    set_user_email("new_wang@example.com")
    print(f"  邮箱: {email_label.text}")
    print()


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("🚀 Tiny GUI 组件自动响应式订阅功能演示")
    print("=" * 70 + "\n")
    
    demo_basic_subscription()
    demo_multiple_signals()
    demo_computed()
    demo_mixed_reactive_static()
    demo_cleanup()
    demo_real_world_scenario()
    
    print("=" * 70)
    print("✨ 演示完成！")
    print("=" * 70)
    print("\n核心优势:")
    print("  1. ✅ 零配置：只需传入 Signal/Computed，自动订阅")
    print("  2. ✅ 细粒度：每个属性独立订阅，精确更新")
    print("  3. ✅ 自动清理：组件销毁时自动取消订阅，无内存泄漏")
    print("  4. ✅ 简洁优雅：无需手动管理订阅，代码更清晰")
    print("=" * 70 + "\n")
