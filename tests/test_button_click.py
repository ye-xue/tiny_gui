"""
简单测试按钮点击事�?
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import Window, Column, Text, Button


def main():
    print("=" * 60)
    print("测试按钮点击事件")
    print("=" * 60)
    
    click_count = [0]  # 使用列表以便在闭包中修改
    
    def on_button_click():
        """按钮点击回调"""
        click_count[0] += 1
        msg = f"\n�?按钮被点击了 {click_count[0]} 次！"
        print(msg, flush=True)
        
        # 更新显示的文�?
        status_text.text = f"点击次数: {click_count[0]}"
        if hasattr(status_text, '_trigger_repaint'):
            status_text._trigger_repaint()
    
    title = Text(text="按钮点击测试", type="primary", bold=True, font_size=20)
    instruction = Text(text="点击下面的按钮，控制台应该显示点击次�?)
    status_text = Text(text="点击次数: 0", type="info", font_size=16)
    
    test_btn = Button(
        text="点击我！",
        type="primary",
        on_click=on_button_click
    )
    
    content = Column(
        children=[
            title,
            instruction,
            status_text,
            test_btn
        ],
        spacing=15,
        padding=30
    )
    
    window = Window(
        title="按钮点击测试",
        width=500,
        height=300,
        child=content
    )
    
    print("\n提示�?)
    print("  - 点击'点击我！'按钮")
    print("  - 控制台应该显示点击次�?)
    print("  - 窗口中的文本也应该更�?)
    print("\n如果控制台没有输出，说明按钮点击事件有问题\n")
    
    window.run()


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import Window, Column, Text, Button


def main():
    print("=" * 60)
    print("测试按钮点击事件")
    print("=" * 60)
    
    click_count = [0]  # 使用列表以便在闭包中修改
    
    def on_button_click():
        """按钮点击回调"""
        click_count[0] += 1
        msg = f"\n�?按钮被点击了 {click_count[0]} 次！"
        print(msg, flush=True)
        
        # 更新显示的文�?
        status_text.text = f"点击次数: {click_count[0]}"
        if hasattr(status_text, '_trigger_repaint'):
            status_text._trigger_repaint()
    
    title = Text(text="按钮点击测试", type="primary", bold=True, font_size=20)
    instruction = Text(text="点击下面的按钮，控制台应该显示点击次�?)
    status_text = Text(text="点击次数: 0", type="info", font_size=16)
    
    test_btn = Button(
        text="点击我！",
        type="primary",
        on_click=on_button_click
    )
    
    content = Column(
        children=[
            title,
            instruction,
            status_text,
            test_btn
        ],
        spacing=15,
        padding=30
    )
    
    window = Window(
        title="按钮点击测试",
        width=500,
        height=300,
        child=content
    )
    
    print("\n提示�?)
    print("  - 点击'点击我！'按钮")
    print("  - 控制台应该显示点击次�?)
    print("  - 窗口中的文本也应该更�?)
    print("\n如果控制台没有输出，说明按钮点击事件有问题\n")
    
    window.run()


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import Window, Column, Text, Button


def main():
    print("=" * 60)
    print("测试按钮点击事件")
    print("=" * 60)
    
    click_count = [0]  # 使用列表以便在闭包中修改
    
    def on_button_click():
        """按钮点击回调"""
        click_count[0] += 1
        msg = f"\n�?按钮被点击了 {click_count[0]} 次！"
        print(msg, flush=True)
        
        # 更新显示的文�?
        status_text.text = f"点击次数: {click_count[0]}"
        if hasattr(status_text, '_trigger_repaint'):
            status_text._trigger_repaint()
    
    title = Text(text="按钮点击测试", type="primary", bold=True, font_size=20)
    instruction = Text(text="点击下面的按钮，控制台应该显示点击次�?)
    status_text = Text(text="点击次数: 0", type="info", font_size=16)
    
    test_btn = Button(
        text="点击我！",
        type="primary",
        on_click=on_button_click
    )
    
    content = Column(
        children=[
            title,
            instruction,
            status_text,
            test_btn
        ],
        spacing=15,
        padding=30
    )
    
    window = Window(
        title="按钮点击测试",
        width=500,
        height=300,
        child=content
    )
    
    print("\n提示�?)
    print("  - 点击'点击我！'按钮")
    print("  - 控制台应该显示点击次�?)
    print("  - 窗口中的文本也应该更�?)
    print("\n如果控制台没有输出，说明按钮点击事件有问题\n")
    
    window.run()


if __name__ == "__main__":
    main()
