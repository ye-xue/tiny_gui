"""
测试窗口背景色随主题切换
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager


def main():
    print("=" * 60)
    print("测试窗口背景色随主题切换")
    print("=" * 60)
    
    # 创建UI
    title = Text(text="主题切换测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换深色/浅色主题，观察窗口背景色变化")
    
    # 创建一个显示当前主题的文本组件
    from tiny_gui.theme import get_color
    current_theme_text = Text(
        text=f"当前: {'深色' if get_theme_manager().is_dark_mode() else '浅色'}",
        type="info"
    )
    
    def on_toggle_theme():
        """切换主题"""
        print("\n[DEBUG] on_toggle_theme 被调�?)
        manager = get_theme_manager()
        print(f"[DEBUG] 当前主题管理�? {manager}")
        manager.toggle_dark_mode()
        current = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[TEST] 已切换到 {current} 主题")
        print(f"[DEBUG] is_dark_mode: {manager.is_dark_mode()}")
        print('[DEBUG] 当前背景�?', manager.get_color('bg_page'))

        
        # 更新显示的文�?
        current_theme_text.text = f"当前: {current}"
        # 触发重绘
        if hasattr(current_theme_text, '_trigger_repaint'):
            current_theme_text._trigger_repaint()
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            current_theme_text,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题背景色测�?,
        width=600,
        height=400,
        child=content
    )
    
    print("\n提示�?)
    print("  - 初始为浅色主题，背景应为纯白�?(#FFFFFF)")
    print("  - 点击'切换主题'按钮后，背景应变为深黑色 (#141414)")
    print("  - 再次点击可切换回浅色主题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager


def main():
    print("=" * 60)
    print("测试窗口背景色随主题切换")
    print("=" * 60)
    
    # 创建UI
    title = Text(text="主题切换测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换深色/浅色主题，观察窗口背景色变化")
    
    # 创建一个显示当前主题的文本组件
    from tiny_gui.theme import get_color
    current_theme_text = Text(
        text=f"当前: {'深色' if get_theme_manager().is_dark_mode() else '浅色'}",
        type="info"
    )
    
    def on_toggle_theme():
        """切换主题"""
        print("\n[DEBUG] on_toggle_theme 被调�?)
        manager = get_theme_manager()
        print(f"[DEBUG] 当前主题管理�? {manager}")
        manager.toggle_dark_mode()
        current = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[TEST] 已切换到 {current} 主题")
        print(f"[DEBUG] is_dark_mode: {manager.is_dark_mode()}")
        print('[DEBUG] 当前背景�?', manager.get_color('bg_page'))

        
        # 更新显示的文�?
        current_theme_text.text = f"当前: {current}"
        # 触发重绘
        if hasattr(current_theme_text, '_trigger_repaint'):
            current_theme_text._trigger_repaint()
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            current_theme_text,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题背景色测�?,
        width=600,
        height=400,
        child=content
    )
    
    print("\n提示�?)
    print("  - 初始为浅色主题，背景应为纯白�?(#FFFFFF)")
    print("  - 点击'切换主题'按钮后，背景应变为深黑色 (#141414)")
    print("  - 再次点击可切换回浅色主题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager


def main():
    print("=" * 60)
    print("测试窗口背景色随主题切换")
    print("=" * 60)
    
    # 创建UI
    title = Text(text="主题切换测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换深色/浅色主题，观察窗口背景色变化")
    
    # 创建一个显示当前主题的文本组件
    from tiny_gui.theme import get_color
    current_theme_text = Text(
        text=f"当前: {'深色' if get_theme_manager().is_dark_mode() else '浅色'}",
        type="info"
    )
    
    def on_toggle_theme():
        """切换主题"""
        print("\n[DEBUG] on_toggle_theme 被调�?)
        manager = get_theme_manager()
        print(f"[DEBUG] 当前主题管理�? {manager}")
        manager.toggle_dark_mode()
        current = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[TEST] 已切换到 {current} 主题")
        print(f"[DEBUG] is_dark_mode: {manager.is_dark_mode()}")
        print('[DEBUG] 当前背景�?', manager.get_color('bg_page'))

        
        # 更新显示的文�?
        current_theme_text.text = f"当前: {current}"
        # 触发重绘
        if hasattr(current_theme_text, '_trigger_repaint'):
            current_theme_text._trigger_repaint()
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            current_theme_text,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题背景色测�?,
        width=600,
        height=400,
        child=content
    )
    
    print("\n提示�?)
    print("  - 初始为浅色主题，背景应为纯白�?(#FFFFFF)")
    print("  - 点击'切换主题'按钮后，背景应变为深黑色 (#141414)")
    print("  - 再次点击可切换回浅色主题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
