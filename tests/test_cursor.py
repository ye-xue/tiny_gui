"""
测试鼠标光标切换功能
"""
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Button, Window, Column, Text, Input, Row
from tiny_gui.core import create_signal
from tiny_gui.platform.cursor import CursorType


def main():
    """主函数 - 运行可视化测试"""
    print("=" * 60)
    print("测试鼠标光标切换功能")
    print("=" * 60)
    print("\n请测试以下功能：")
    print("  1. 悬停在启用按钮上 → 应显示手型光标 (hand)")
    print("  2. 悬停在禁用按钮上 → 应显示禁止光标 (no)")
    print("  3. 悬停在输入框上 → 应显示文本输入光标 (ibeam)")
    print("  4. 移出组件 → 应恢复默认箭头光标 (arrow)")
    print("  5. 点击按钮 → 按钮状态切换\n")
    
    # 创建响应式信号
    button_enabled, set_button_enabled = create_signal(True)
    
    def toggle_button():
        """切换按钮启用状态"""
        set_button_enabled(not button_enabled())
        state = "启用" if button_enabled() else "禁用"
        print(f"按钮状态切换为: {state}")
    
    # 创建按钮
    btn_enabled = Button(
        text="✅ 启用按钮（悬停显示手型）",
        type="primary",
        height=40,
        enabled=True,
        on_click=toggle_button
    )
    
    btn_disabled = Button(
        text="❌ 禁用按钮（悬停显示禁止）",
        type="primary",
        height=40,
        enabled=False
    )
    
    btn_toggle = Button(
        text="🔄 切换按钮状态",
        type="warning",
        height=40,
        on_click=toggle_button
    )
    
    # 创建输入框
    text_input = Input(
        placeholder="在这里输入文本（悬停显示 I型光标）",
        height=40
    )
    
    # 创建UI
    ui = Column(
        children=[
            Text(text="鼠标光标切换测试", font_size=20, bold=True),
            Text(text="", font_size=10),  # 间距
            
            Text(text="按钮测试：", font_size=14, bold=True),
            btn_enabled,
            Text(text="", font_size=5),
            btn_disabled,
            Text(text="", font_size=10),
            btn_toggle,
            
            Text(text="", font_size=20),  # 间距
            
            Text(text="输入框测试：", font_size=14, bold=True),
            text_input,
            
            Text(text="", font_size=20),  # 间距
            
            Text(text="💡 提示：", font_size=12, type="info"),
            Text(text="• 悬停在按钮上查看手型/禁止光标", font_size=11),
            Text(text="• 悬停在输入框上查看 I型光标", font_size=11),
            Text(text="• 移出组件查看默认箭头光标", font_size=11),
        ],
        spacing=10,
        padding=40
    )
    
    # 创建窗口
    window = Window(
        title="鼠标光标测试",
        width=600,
        height=600,
        child=ui
    )
    
    print("\n" + "=" * 60)
    print("启动测试窗口...")
    print("=" * 60)
    
    window.run()


if __name__ == "__main__":
    main()
