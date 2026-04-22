"""
简单测试Window背景�?
"""
from tiny_gui.ui.window import Window
from tiny_gui.theme import get_theme_manager, get_color

def main():
    tm = get_theme_manager()
    
    print("=" * 60)
    print("测试Window背景�?)
    print("=" * 60)
    print(f"初始主题: {'深色' if tm.is_dark_mode() else '浅色'}")
    print(f"bg_white: {get_color('bg_white')}")
    print(f"bg_page: {get_color('bg_page')}")
    print("=" * 60)
    
    # 创建一个没有任何子组件的窗口，这样只能看到Window的背景色
    window = Window(
        title="纯背景测�?,
        width=400,
        height=300,
        # 不设置child，只测试背景�?
    )
    
    print("\n提示�?)
    print(f"  - 当前主题: {'深色' if tm.is_dark_mode() else '浅色'}")
    print(f"  - 应该看到的背景色: {get_color('bg_white')}")
    print("\n关闭窗口后会自动切换主题并重新打开...")
    
    def on_close():
        print("\n窗口关闭，切换主�?..")
        tm.toggle_dark_mode()
        print(f"新主�? {'深色' if tm.is_dark_mode() else '浅色'}")
        print(f"新背景色: {get_color('bg_white')}")
        
        # 重新创建窗口
        window2 = Window(
            title=f"纯背景测�?- {'深色' if tm.is_dark_mode() else '浅色'}主题",
            width=400,
            height=300,
        )
        window2.run()
    
    window.on_close = on_close
    window.run()


if __name__ == "__main__":
    main()
