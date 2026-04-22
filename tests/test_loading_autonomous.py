"""
Loading组件自治测试
验证Loading组件自己管理动画，Window不再耦合
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox
from tiny_gui.ui.feedback import Loading
from tiny_gui.core.reactive import ReactiveValue


def test_loading_autonomous():
    """测试Loading组件自治"""
    
    title = Text(text="Loading组件自治测试", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="Loading现在自己管理动画，Window不再耦合\n点击按钮切换加载状�?,
        font_size=13
    )
    
    # 创建响应式加载状�?
    is_loading = ReactiveValue(False)
    
    # 创建Loading组件（带子内容）
    content_text = Text(text="这是主要内容", font_size=14)
    
    loading = Loading(
        loading=is_loading,
        text="数据加载�?..",
        children=[content_text],
        spinner_size=40,
        font_size=14
    )
    
    # 控制按钮
    def toggle_loading():
        is_loading.value = not is_loading.value
        print(f"[TEST] 加载状�? {is_loading.value}")
    
    buttons = Row(
        children=[
            Button(
                text="开始加�?,
                type="primary",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', True)
            ),
            Button(
                text="停止加载",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', False)
            ),
            Button(
                text="切换状�?,
                height=36,
                on_click=toggle_loading
            )
        ],
        spacing=10
    )
    
    status_text = Text(
        text="",
        font_size=12
    )
    
    # 监听状态变化更新文�?
    def update_status(value):
        status_text.text = f"当前状�? {'加载�?..' if value else '空闲'}"
        status_text.mark_layout_dirty()
    
    is_loading.subscribe(update_status)
    update_status(is_loading.value)
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            description,
            SizedBox(height=20),
            buttons,
            SizedBox(height=15),
            status_text,
            SizedBox(height=20),
            loading
        ],
        padding=20,
        spacing=10
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Loading组件自治测试")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - Loading组件自己管理动画定时�?)
    print("  - Window不再包含Loading特定逻辑")
    print("  - 响应式数据控制加载状�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = test_loading_autonomous()
    
    # 创建窗口
    window = Window(
        title="Loading自治测试",
        width=600,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试Loading动画")
    print("  - Loading会自动启�?停止动画")
    print("  - Window._on_paint()已简化，不再查找Loading")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox
from tiny_gui.ui.feedback import Loading
from tiny_gui.core.reactive import ReactiveValue


def test_loading_autonomous():
    """测试Loading组件自治"""
    
    title = Text(text="Loading组件自治测试", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="Loading现在自己管理动画，Window不再耦合\n点击按钮切换加载状�?,
        font_size=13
    )
    
    # 创建响应式加载状�?
    is_loading = ReactiveValue(False)
    
    # 创建Loading组件（带子内容）
    content_text = Text(text="这是主要内容", font_size=14)
    
    loading = Loading(
        loading=is_loading,
        text="数据加载�?..",
        children=[content_text],
        spinner_size=40,
        font_size=14
    )
    
    # 控制按钮
    def toggle_loading():
        is_loading.value = not is_loading.value
        print(f"[TEST] 加载状�? {is_loading.value}")
    
    buttons = Row(
        children=[
            Button(
                text="开始加�?,
                type="primary",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', True)
            ),
            Button(
                text="停止加载",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', False)
            ),
            Button(
                text="切换状�?,
                height=36,
                on_click=toggle_loading
            )
        ],
        spacing=10
    )
    
    status_text = Text(
        text="",
        font_size=12
    )
    
    # 监听状态变化更新文�?
    def update_status(value):
        status_text.text = f"当前状�? {'加载�?..' if value else '空闲'}"
        status_text.mark_layout_dirty()
    
    is_loading.subscribe(update_status)
    update_status(is_loading.value)
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            description,
            SizedBox(height=20),
            buttons,
            SizedBox(height=15),
            status_text,
            SizedBox(height=20),
            loading
        ],
        padding=20,
        spacing=10
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Loading组件自治测试")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - Loading组件自己管理动画定时�?)
    print("  - Window不再包含Loading特定逻辑")
    print("  - 响应式数据控制加载状�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = test_loading_autonomous()
    
    # 创建窗口
    window = Window(
        title="Loading自治测试",
        width=600,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试Loading动画")
    print("  - Loading会自动启�?停止动画")
    print("  - Window._on_paint()已简化，不再查找Loading")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox
from tiny_gui.ui.feedback import Loading
from tiny_gui.core.reactive import ReactiveValue


def test_loading_autonomous():
    """测试Loading组件自治"""
    
    title = Text(text="Loading组件自治测试", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="Loading现在自己管理动画，Window不再耦合\n点击按钮切换加载状�?,
        font_size=13
    )
    
    # 创建响应式加载状�?
    is_loading = ReactiveValue(False)
    
    # 创建Loading组件（带子内容）
    content_text = Text(text="这是主要内容", font_size=14)
    
    loading = Loading(
        loading=is_loading,
        text="数据加载�?..",
        children=[content_text],
        spinner_size=40,
        font_size=14
    )
    
    # 控制按钮
    def toggle_loading():
        is_loading.value = not is_loading.value
        print(f"[TEST] 加载状�? {is_loading.value}")
    
    buttons = Row(
        children=[
            Button(
                text="开始加�?,
                type="primary",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', True)
            ),
            Button(
                text="停止加载",
                height=36,
                on_click=lambda: setattr(is_loading, 'value', False)
            ),
            Button(
                text="切换状�?,
                height=36,
                on_click=toggle_loading
            )
        ],
        spacing=10
    )
    
    status_text = Text(
        text="",
        font_size=12
    )
    
    # 监听状态变化更新文�?
    def update_status(value):
        status_text.text = f"当前状�? {'加载�?..' if value else '空闲'}"
        status_text.mark_layout_dirty()
    
    is_loading.subscribe(update_status)
    update_status(is_loading.value)
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            description,
            SizedBox(height=20),
            buttons,
            SizedBox(height=15),
            status_text,
            SizedBox(height=20),
            loading
        ],
        padding=20,
        spacing=10
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Loading组件自治测试")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - Loading组件自己管理动画定时�?)
    print("  - Window不再包含Loading特定逻辑")
    print("  - 响应式数据控制加载状�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = test_loading_autonomous()
    
    # 创建窗口
    window = Window(
        title="Loading自治测试",
        width=600,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试Loading动画")
    print("  - Loading会自动启�?停止动画")
    print("  - Window._on_paint()已简化，不再查找Loading")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
