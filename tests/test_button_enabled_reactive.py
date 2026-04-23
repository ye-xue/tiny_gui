"""
测试 Button 的 enabled 响应式支持
"""
import sys
import os
import time

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Button, Window, Column, Text, Row
from tiny_gui.core.reactive_enhanced import Signal


def test_button_enabled_reactive():
    """测试Button的enabled响应式支持"""
    print("=" * 60)
    print("测试 Button enabled 响应式支持")
    print("=" * 60)
    
    # 测试1: 创建带响应式 enabled 的按钮
    enabled_signal = Signal(True)
    btn1 = Button(text="响应式按钮", type="primary", enabled=enabled_signal)
    assert btn1.enabled == True, "初始状态应该是启用"
    print("✅ 测试1通过: 创建响应式enabled按钮")
    
    # 测试2: 修改 Signal 值，按钮状态应该自动更新
    enabled_signal.value = False
    assert btn1.enabled == False, "Signal变化后应该是禁用"
    print("✅ 测试2通过: Signal变化自动更新按钮状态")
    
    # 测试3: 再次启用
    enabled_signal.value = True
    assert btn1.enabled == True, "应该重新启用"
    print("✅ 测试3通过: 可以重新启用按钮")
    
    # 测试4: 普通布尔值仍然有效
    btn2 = Button(text="普通按钮", enabled=False)
    assert btn2.enabled == False
    print("✅ 测试4通过: 普通布尔值enabled仍然有效")
    
    print("\n" + "=" * 60)
    print("🎉 所有Button enabled响应式测试通过！")
    print("=" * 60)


def main():
    """主函数 - 运行可视化测试"""
    print("\n启动可视化测试窗口...")
    print("窗口中包含：")
    print("  - 一个由开关控制的响应式按钮")
    print("  - 点击开关可以动态启用/禁用按钮\n")
    
    # 创建响应式信号
    button_enabled = Signal(True)
    
    click_count = 0
    
    def on_button_click():
        nonlocal click_count
        click_count += 1
        print(f"✅ 按钮被点击了 {click_count} 次")
    
    def toggle_enabled():
        """切换按钮启用状态"""
        button_enabled.value = not button_enabled.value
        state = "启用" if button_enabled.value else "禁用"
        status_text.text = f"当前状态: {state}"
        print(f"按钮状态切换为: {state}")
    
    # 创建响应式按钮
    reactive_button = Button(
        text="🚀 我是响应式按钮",
        type="primary",
        height=50,
        font_size=16,
        enabled=button_enabled,  # ✅ 使用响应式Signal
        on_click=on_button_click
    )
    
    # 状态显示文本
    status_text = Text(
        text="当前状态: 启用",
        font_size=14,
        type="success"
    )
    
    # 切换开关按钮
    toggle_button = Button(
        text="🔄 切换启用状态",
        type="warning",
        height=40,
        on_click=toggle_enabled
    )
    
    # 创建UI
    ui = Column(
        children=[
            Text(text="Button enabled 响应式测试", font_size=20, bold=True),
            Text(text="", font_size=10),  # 间距
            
            Text(text="点击下方按钮可以切换下面按钮的启用状态:", font_size=12),
            Text(text="", font_size=5),
            
            toggle_button,
            Text(text="", font_size=10),
            
            status_text,
            Text(text="", font_size=10),
            
            reactive_button,
            Text(text="", font_size=10),
            
            Text(text="💡 提示：当按钮禁用时（灰色），无法点击", font_size=11, type="info"),
        ],
        spacing=10,
        padding=40
    )
    
    # 创建窗口
    window = Window(
        title="Button Enabled 响应式测试",
        width=600,
        height=500,
        child=ui
    )
    
    window.run()


if __name__ == "__main__":
    # 先运行单元测试
    test_button_enabled_reactive()
    
    # 再运行可视化测试
    print("\n按 Enter 键启动可视化测试窗口...")
    input()
    main()
