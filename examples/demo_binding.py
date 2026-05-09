"""
bind() API 演示 — 独立的响应式数据绑定层

核心设计：
- 组件本身不感知响应式系统（无需 import create_signal / create_effect）
- bind() 函数桥接 Signal/Computed 与组件属性
- 便利初始化语法：Text(text=count_signal) 自动调用 bind()

对比旧方案的优势：
- 运行时随时切换绑定的 Signal
- 支持任意属性（包括 visible、enabled 等普通属性）
- 组件完全纯化，测试时不需要响应式系统
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal, create_computed
from tiny_gui.core.binding import bind
from tiny_gui.ui.display.text import Text
from tiny_gui.ui import Window, Column, Button


def demo_1_bind_basic():
    """演示 1: 显式 bind() 用法"""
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
    """演示 2: 便利初始化语法（Signal 直接传入构造器）"""
    print("=" * 60)
    print("演示 2: 便利初始化语法")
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
    """演示 3: 普通属性也支持响应式（visible / enabled）"""
    print("=" * 60)
    print("演示 3: 普通属性的响应式绑定")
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
    """演示 4: 运行时切换绑定的 Signal"""
    print("=" * 60)
    print("演示 4: 运行时切换 Signal")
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
    """演示 5: 一次 bind() 绑定多个属性"""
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
    """演示 6: bind() 绑定 Computed"""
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


def demo_7_mixed_static_reactive():
    """演示 7: 混合静态值和响应式值"""
    print("=" * 60)
    print("演示 7: 混合静态值和响应式值")
    print("=" * 60)

    dynamic, set_dynamic = create_signal("动态文本")

    comp = Text(text=dynamic, font_size=16)
    print(f"text (响应式) = '{comp.text}'")
    print(f"font_size (静态) = {comp.font_size}")

    set_dynamic("已更新")
    print(f"text (响应式) = '{comp.text}'")
    print(f"font_size (静态) = {comp.font_size} (不变)")
    print()


def demo_8_window():
    """演示 8: 完整 Window 示例 — 计数器"""
    print("=" * 60)
    print("演示 8: 完整 Window 示例")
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


def main():
    """主入口：无窗演示（控制台输出）+ 可选的窗口演示"""
    print()
    print("=" * 60)
    print("bind() API 演示")
    print("=" * 60)
    print()

    demo_1_bind_basic()
    demo_2_convenience_init()
    demo_3_plain_attr()
    demo_4_runtime_switch()
    demo_5_multi_bind()
    demo_6_computed()
    demo_7_mixed_static_reactive()

    print("=" * 60)
    print("控制台演示全部完成")
    print("=" * 60)

    # 窗口演示（按 Ctrl+C 或关闭窗口退出）
    print()
    print("启动窗口演示...")
    demo_8_window()


if __name__ == "__main__":
    main()
