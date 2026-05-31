"""
响应式数据绑定演示（控制台 + 窗口）

Part 1 — bind() 显式绑定 API
  显式桥接 Signal/Computed 与组件属性，支持运行时切换、多属性绑定

Part 2 — 自动响应式订阅
  Signal 直接传入组件构造器，自动订阅，组件销毁时自动清理

Part 3 — 窗口演示
  完整的计数器窗口示例
"""

from tiny_gui import create_signal, create_computed
from tiny_gui.core.binding import bind
from tiny_gui.ui.display.text import Text
from tiny_gui.ui import Window, Column, Button


# ═══════════════════════════════════════════════════════════
#  Part 1: bind() 显式绑定 API
# ═══════════════════════════════════════════════════════════

def demo_1_bind_basic():
    print("=" * 60)
    print("演示 1: 显式 bind()")
    print("=" * 60)

    count, set_count = create_signal(0)
    comp = Text(text="等待中...")

    cleanup = bind(comp, text=count)
    print(f"bind 后初始值: '{comp.text}' (count={count()})")

    set_count(5)
    print(f"set_count(5) 后: '{comp.text}' (count={count()})")

    set_count(99)
    print(f"set_count(99) 后: '{comp.text}' (count={count()})")

    cleanup()
    set_count(100)
    print(f"unbind 后 set_count(100): '{comp.text}' (不再响应)")
    print()


def demo_2_convenience_init():
    print("=" * 60)
    print("演示 2: 便利初始化语法（Signal 直接传入构造器）")
    print("=" * 60)

    message, set_message = create_signal("Hello, World!")

    comp = Text(text=message, font_size=20)
    print(f"初始值: '{comp.text}'")

    set_message("自动更新成功")
    print(f"更新后: '{comp.text}'")

    comp.unmount()
    set_message("组件已卸载，不再更新")
    print(f"unmount 后: '{comp.text}' (保持不变)")
    print()


def demo_3_plain_attr():
    print("=" * 60)
    print("演示 3: 普通属性的响应式绑定（visible / enabled）")
    print("=" * 60)

    show, set_show = create_signal(True)
    comp = Text(text="可见的文本")

    bind(comp, visible=show)
    print(f"初始 visible={comp.visible}")

    set_show(False)
    print(f"set_show(False): visible={comp.visible}")

    set_show(True)
    print(f"set_show(True):  visible={comp.visible}")
    print()


def demo_4_runtime_switch():
    print("=" * 60)
    print("演示 4: 运行时切换绑定的 Signal")
    print("=" * 60)

    sig_a, set_a = create_signal("A")
    sig_b, set_b = create_signal("B")

    comp = Text(text="占位")

    cleanup_a = bind(comp, text=sig_a)
    print(f"绑定 sig_a: text='{comp.text}'")

    set_a("AAA")
    print(f"set_a('AAA'): text='{comp.text}'")

    cleanup_a()
    bind(comp, text=sig_b)
    print(f"切换到 sig_b: text='{comp.text}'")

    set_a("XXX")
    print(f"set_a('XXX'): text='{comp.text}' (不再跟随 sig_a)")

    set_b("BBB")
    print(f"set_b('BBB'): text='{comp.text}'")
    print()


def demo_5_multi_bind():
    print("=" * 60)
    print("演示 5: bind() 同时绑定多个属性")
    print("=" * 60)

    a, set_a = create_signal("Hello")
    b, set_b = create_signal(18)

    comp = Text(text="", font_size=10)
    cleanup = bind(comp, text=a, font_size=b)

    print(f"初始: text='{comp.text}' font_size={comp.font_size}")

    set_a("World")
    set_b(24)
    print(f"更新: text='{comp.text}' font_size={comp.font_size}")
    print()


def demo_6_computed():
    print("=" * 60)
    print("演示 6: bind() + Computed")
    print("=" * 60)

    first, set_first = create_signal("张")
    last, set_last = create_signal("三")
    full_name = create_computed(lambda: f"{first()} {last()}")

    comp = Text(text="")
    bind(comp, text=full_name)
    print(f"初始: '{comp.text}'")

    set_first("李")
    print(f"set_first('李'): '{comp.text}'")

    set_last("四")
    print(f"set_last('四'): '{comp.text}'")
    print()


# ═══════════════════════════════════════════════════════════
#  Part 2: 自动响应式订阅
# ═══════════════════════════════════════════════════════════

def demo_7_auto_subscription_basic():
    print("=" * 60)
    print("演示 7: 自动订阅 — Signal 直接传入组件")
    print("=" * 60)

    message, set_message = create_signal("Hello, World!")

    text_comp = Text(text=message, font_size=20)

    print(f"初始值: {text_comp.text}")

    set_message("响应式更新成功！")
    print(f"更新后: {text_comp.text}")
    print()


def demo_8_auto_subscription_multiple():
    print("=" * 60)
    print("演示 8: 同时订阅多个 Signal")
    print("=" * 60)

    title, set_title = create_signal("用户信息")
    name, set_name = create_signal("张三")
    age, set_age = create_signal(25)

    title_text = Text(text=title, font_size=24, bold=True)
    name_text = Text(text=name, font_size=18)
    age_text = Text(text=age, font_size=18)

    print(f"标题: {title_text.text}")
    print(f"姓名: {name_text.text}")
    print(f"年龄: {age_text.text}")

    set_title("更新后的标题")
    set_name("李四")
    set_age(30)

    print(f"\n更新后:")
    print(f"标题: {title_text.text}")
    print(f"姓名: {name_text.text}")
    print(f"年龄: {age_text.text}")
    print()


def demo_9_auto_subscription_computed():
    print("=" * 60)
    print("演示 9: 自动订阅 Computed（计算属性）")
    print("=" * 60)

    first_name, set_first = create_signal("张")
    last_name, set_last = create_signal("三")

    full_name = create_computed(lambda: f"{first_name()} {last_name()}")

    name_text = Text(text=full_name, font_size=20)

    print(f"完整姓名: {name_text.text}")

    set_first("李")
    print(f"更新 first_name 后: {name_text.text}")

    set_last("四")
    print(f"更新 last_name 后: {name_text.text}")
    print()


def demo_10_auto_subscription_mixed():
    print("=" * 60)
    print("演示 10: 混合使用响应式和静态值")
    print("=" * 60)

    dynamic_text, set_dynamic = create_signal("这是响应式文本")

    text1 = Text(text=dynamic_text, font_size=16)
    text2 = Text(text="这是静态文本", font_size=16)

    print(f"响应式文本: {text1.text}")
    print(f"静态文本: {text2.text}")

    set_dynamic("响应式文本已更新")

    print(f"\n更新后:")
    print(f"响应式文本: {text1.text}")
    print(f"静态文本: {text2.text} (保持不变)")
    print()


def demo_11_auto_subscription_cleanup():
    print("=" * 60)
    print("演示 11: 组件清理时自动取消订阅")
    print("=" * 60)

    counter, set_counter = create_signal(0)

    counter_text = Text(text=counter, font_size=18)

    print(f"初始计数: {counter_text.text}")
    print(f"订阅数量: {len(counter_text._reactive_subscriptions)}")

    set_counter(1)
    set_counter(2)
    print(f"更新后计数: {counter_text.text}")

    print("\n清理组件...")
    counter_text.unmount()
    print(f"清理后订阅数量: {len(counter_text._reactive_subscriptions)}")

    set_counter(999)
    print(f"Signal 更新为 999，但组件值保持: {counter_text.text}")
    print()


def demo_12_auto_subscription_real_world():
    print("=" * 60)
    print("演示 12: 实际应用场景 — 用户资料卡片")
    print("=" * 60)

    user_name, set_user_name = create_signal("王小明")
    user_email, set_user_email = create_signal("wang@example.com")
    user_level, set_user_level = create_signal(5)

    level_display = create_computed(lambda: f"等级: {'⭐' * user_level()}")

    name_label = Text(text=user_name, font_size=20, bold=True)
    email_label = Text(text=user_email, font_size=14)
    level_label = Text(text=level_display, font_size=16)

    print("用户资料卡片:")
    print(f"  姓名: {name_label.text}")
    print(f"  邮箱: {email_label.text}")
    print(f"  {level_label.text}")

    print("\n用户升级了！")
    set_user_level(10)
    print(f"  {level_label.text}")

    print("\n用户更新了邮箱！")
    set_user_email("new_wang@example.com")
    print(f"  邮箱: {email_label.text}")
    print()


# ═══════════════════════════════════════════════════════════
#  Part 3: 窗口演示
# ═══════════════════════════════════════════════════════════

def demo_window():
    print("=" * 60)
    print("演示: 完整 Window 示例 — 计数器")
    print("=" * 60)

    count, set_count = create_signal(0)

    window = Window(
        title="bind() Demo - Counter",
        width=450,
        height=250,
        children=[
            Column(
                padding=24,
                spacing=16,
                children=[
                    Text(text="计数器示例", font_size=22, bold=True),
                    Text(text=count, font_size=32),
                    Button(
                        text="+1",
                        type="primary",
                        on_click=lambda: set_count(count() + 1)
                    ),
                ]
            )
        ]
    )

    window.run()


# ═══════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════

def main():
    print()
    print("=" * 60)
    print("响应式数据绑定演示")
    print("=" * 60)
    print()

    print(">>> Part 1: bind() 显式绑定 API\n")
    demo_1_bind_basic()
    demo_2_convenience_init()
    demo_3_plain_attr()
    demo_4_runtime_switch()
    demo_5_multi_bind()
    demo_6_computed()

    print(">>> Part 2: 自动响应式订阅\n")
    demo_7_auto_subscription_basic()
    demo_8_auto_subscription_multiple()
    demo_9_auto_subscription_computed()
    demo_10_auto_subscription_mixed()
    demo_11_auto_subscription_cleanup()
    demo_12_auto_subscription_real_world()

    print("=" * 60)
    print("控制台演示全部完成")
    print("=" * 60)

    print()
    print("启动窗口演示...")
    demo_window()


if __name__ == "__main__":
    main()
