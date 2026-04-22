"""
滚动条功能测试程�?
用于验证4个核心功能：
1. 拖动滑块滚动
2. 点击轨道跳转
3. 鼠标滚轮滚动
4. 窗口Resize适应
"""

from tiny_gui.ui import Window, ListView, Button, Text, SizedBox

def create_test_window():
    """创建测试窗口"""
    
    # 创建大量按钮用于测试滚动
    buttons = []
    for i in range(50):
        buttons.append(Button(text=f"Button {i+1}", type='primary'))
        buttons.append(SizedBox(height=10))
    
    # 创建ListView
    list_view = ListView(
        children=buttons,
        spacing=0,
        padding=20,
        show_scrollbar=True
    )
    
    return list_view


if __name__ == '__main__':
    print("=" * 60)
    print("滚动条功能测�?)
    print("=" * 60)
    print("\n请测试以下功能：")
    print("1. �?拖动滚动条滑�?- 内容应该跟随滚动")
    print("2. �?点击滚动条轨�?- 内容应该快速跳�?)
    print("3. �?鼠标滚轮滚动 - 内容应该平滑滚动")
    print("4. �?调整窗口大小 - 滚动条应该自动适应")
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="滚动条测�?, width=600, height=500, child=root)
    window.run()
