"""
详细测试主题切换和背景色更新
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager, get_color


def main():
    print("=" * 70)
    print("详细测试主题切换和背景色更新")
    print("=" * 70)
    
    # 获取主题管理�?
    manager = get_theme_manager()
    
    def on_toggle_theme():
        """切换主题"""
        current_before = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[BEFORE] 当前主题: {current_before}")
        print(f"[BEFORE] 背景�? {get_color('bg_page')}")
        
        # 切换主题
        manager.toggle_dark_mode()
        
        current_after = "深色" if manager.is_dark_mode() else "浅色"
        print(f"[AFTER]  当前主题: {current_after}")
        print(f"[AFTER]  背景�? {get_color('bg_page')}")
        print("[INFO] 窗口应该已自动更新背景色\n")
    
    # 创建UI
    title = Text(text="主题切换详细测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换主题，观察控制台输出和窗口背景变�?)
    
    # 显示当前主题信息
    current_theme = "深色" if manager.is_dark_mode() else "浅色"
    current_bg = get_color('bg_page')
    theme_info = Text(text=f"当前主题: {current_theme} | 背景�? {current_bg}", type="info")
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            theme_info,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题切换详细测试",
        width=600,
        height=400,
        child=content
    )
    
    print("\n初始状�?")
    print(f"  - 主题: {current_theme}")
    print(f"  - 背景�? {current_bg}")
    print(f"  - _custom_background: {window._custom_background}")
    print("\n提示�?)
    print("  1. 点击'切换主题'按钮")
    print("  2. 观察控制台输出的主题和背景色变化")
    print("  3. 观察窗口背景色是否实时更�?)
    print("  4. 如果背景色没有变化，说明监听器有问题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager, get_color


def main():
    print("=" * 70)
    print("详细测试主题切换和背景色更新")
    print("=" * 70)
    
    # 获取主题管理�?
    manager = get_theme_manager()
    
    def on_toggle_theme():
        """切换主题"""
        current_before = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[BEFORE] 当前主题: {current_before}")
        print(f"[BEFORE] 背景�? {get_color('bg_page')}")
        
        # 切换主题
        manager.toggle_dark_mode()
        
        current_after = "深色" if manager.is_dark_mode() else "浅色"
        print(f"[AFTER]  当前主题: {current_after}")
        print(f"[AFTER]  背景�? {get_color('bg_page')}")
        print("[INFO] 窗口应该已自动更新背景色\n")
    
    # 创建UI
    title = Text(text="主题切换详细测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换主题，观察控制台输出和窗口背景变�?)
    
    # 显示当前主题信息
    current_theme = "深色" if manager.is_dark_mode() else "浅色"
    current_bg = get_color('bg_page')
    theme_info = Text(text=f"当前主题: {current_theme} | 背景�? {current_bg}", type="info")
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            theme_info,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题切换详细测试",
        width=600,
        height=400,
        child=content
    )
    
    print("\n初始状�?")
    print(f"  - 主题: {current_theme}")
    print(f"  - 背景�? {current_bg}")
    print(f"  - _custom_background: {window._custom_background}")
    print("\n提示�?)
    print("  1. 点击'切换主题'按钮")
    print("  2. 观察控制台输出的主题和背景色变化")
    print("  3. 观察窗口背景色是否实时更�?)
    print("  4. 如果背景色没有变化，说明监听器有问题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import Window, Column, Text, Button, Row
from tiny_gui.theme import get_theme_manager, get_color


def main():
    print("=" * 70)
    print("详细测试主题切换和背景色更新")
    print("=" * 70)
    
    # 获取主题管理�?
    manager = get_theme_manager()
    
    def on_toggle_theme():
        """切换主题"""
        current_before = "深色" if manager.is_dark_mode() else "浅色"
        print(f"\n[BEFORE] 当前主题: {current_before}")
        print(f"[BEFORE] 背景�? {get_color('bg_page')}")
        
        # 切换主题
        manager.toggle_dark_mode()
        
        current_after = "深色" if manager.is_dark_mode() else "浅色"
        print(f"[AFTER]  当前主题: {current_after}")
        print(f"[AFTER]  背景�? {get_color('bg_page')}")
        print("[INFO] 窗口应该已自动更新背景色\n")
    
    # 创建UI
    title = Text(text="主题切换详细测试", type="primary", bold=True, font_size=20)
    subtitle = Text(text="点击按钮切换主题，观察控制台输出和窗口背景变�?)
    
    # 显示当前主题信息
    current_theme = "深色" if manager.is_dark_mode() else "浅色"
    current_bg = get_color('bg_page')
    theme_info = Text(text=f"当前主题: {current_theme} | 背景�? {current_bg}", type="info")
    
    toggle_btn = Button(text="切换主题", type="primary", on_click=on_toggle_theme)
    
    content = Column(
        children=[
            title,
            subtitle,
            theme_info,
            toggle_btn
        ],
        spacing=15,
        padding=30
    )
    
    # 创建窗口（不设置background_color，使用主题默认值）
    window = Window(
        title="主题切换详细测试",
        width=600,
        height=400,
        child=content
    )
    
    print("\n初始状�?")
    print(f"  - 主题: {current_theme}")
    print(f"  - 背景�? {current_bg}")
    print(f"  - _custom_background: {window._custom_background}")
    print("\n提示�?)
    print("  1. 点击'切换主题'按钮")
    print("  2. 观察控制台输出的主题和背景色变化")
    print("  3. 观察窗口背景色是否实时更�?)
    print("  4. 如果背景色没有变化，说明监听器有问题")
    print("\n启动窗口...\n")
    
    window.run()


if __name__ == "__main__":
    main()
