"""
测试 Button 的 enabled 参数
"""
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Button, Window, Column, Text


def test_button_enabled():
    """测试Button的enabled参数"""
    print("=" * 60)
    print("测试 Button enabled 参数")
    print("=" * 60)
    
    # 测试1: 创建启用的按钮（默认）
    btn1 = Button(text="启用按钮", type="primary")
    assert btn1.enabled == True, "默认应该是启用的"
    print("✅ 测试1通过: 默认enabled=True")
    
    # 测试2: 创建禁用的按钮
    btn2 = Button(text="禁用按钮", type="primary", enabled=False)
    assert btn2.enabled == False, "应该被禁用"
    print("✅ 测试2通过: enabled=False")
    
    # 测试3: 动态修改enabled状态
    btn3 = Button(text="可切换按钮", type="success")
    assert btn3.enabled == True
    btn3.enabled = False
    assert btn3.enabled == False
    print("✅ 测试3通过: 可以动态修改enabled状态")
    
    # 测试4: 禁用按钮不会响应点击
    click_count = 0
    
    def on_click():
        nonlocal click_count
        click_count += 1
    
    btn4 = Button(text="禁用按钮", on_click=on_click, enabled=False)
    # 模拟点击事件（这里只是验证enabled属性存在）
    assert btn4.enabled == False
    print("✅ 测试4通过: 禁用按钮的enabled属性正确")
    
    print("\n" + "=" * 60)
    print("🎉 所有Button enabled测试通过！")
    print("=" * 60)


def main():
    """主函数 - 运行可视化测试"""
    print("\n启动可视化测试窗口...")
    print("窗口中包含：")
    print("  - 启用的按钮（可以点击）")
    print("  - 禁用的按钮（灰色，不可点击）")
    print("  - 可以切换状态的按钮\n")
    
    click_count = 0
    
    def on_enabled_click():
        nonlocal click_count
        click_count += 1
        print(f"✅ 启用按钮被点击了 {click_count} 次")
    
    def toggle_button_state():
        btn_disabled.enabled = not btn_disabled.enabled
        state = "启用" if btn_disabled.enabled else "禁用"
        btn_toggle.text = f"切换状态 (当前: {state})"
        print(f"按钮状态切换为: {state}")
    
    # 创建按钮
    btn_enabled = Button(
        text="✅ 启用按钮",
        type="primary",
        height=40,
        on_click=on_enabled_click
    )
    
    btn_disabled = Button(
        text="❌ 禁用按钮",
        type="primary",
        height=40,
        enabled=False
    )
    
    btn_toggle = Button(
        text="切换状态 (当前: 禁用)",
        type="warning",
        height=40,
        on_click=toggle_button_state
    )
    
    # 创建UI
    ui = Column(
        children=[
            Text(text="Button enabled 参数测试", font_size=20, bold=True),
            Text(text="", font_size=10),  # 间距
            btn_enabled,
            Text(text="", font_size=10),
            btn_disabled,
            Text(text="", font_size=10),
            btn_toggle,
        ],
        spacing=10,
        padding=40
    )
    
    # 创建窗口
    window = Window(
        title="Button Enabled 测试",
        width=500,
        height=400,
        child=ui
    )
    
    window.run()


if __name__ == "__main__":
    # 先运行单元测试
    test_button_enabled()
    
    # 再运行可视化测试
    print("\n按 Enter 键启动可视化测试窗口...")
    input()
    main()
