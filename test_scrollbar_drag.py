"""
测试滚动条拖拽功能
"""
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from tiny_gui.ui import Window, ListView, Container, Text


def create_test_items():
    """创建测试列表项"""
    items = []
    for i in range(50):
        item = Container(
            child=Text(text=f"项目 {i+1}: 这是第{i+1}个测试项目"),
            padding=10,
            margin=2
        )
        items.append(item)
    return items


def main():
    print("=" * 60)
    print("滚动条拖拽测试")
    print("=" * 60)
    print("请尝试以下操作：")
    print("1. 点击滚动条滑块并拖动")
    print("2. 将鼠标移出滑块区域，继续拖动")
    print("3. 点击滚动条轨道的其他位置")
    print("4. 使用鼠标滚轮滚动")
    print("=" * 60)
    print("观察控制台输出，查看坐标转换是否正确")
    print("=" * 60)
    
    # 创建ListView，启用滚动条
    list_view = ListView(
        children=create_test_items(),
        show_scrollbar=True,
        scroll_direction='vertical',
        padding=10
    )
    
    # 创建窗口
    window = Window(
        title="滚动条拖拽测试",
        width=600,
        height=400,
        children=[list_view]
    )
    
    window.run()


if __name__ == "__main__":
    main()
