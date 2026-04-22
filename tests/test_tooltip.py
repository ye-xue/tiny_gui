"""
Tooltip组件测试程序
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Tooltip
)


def test_tooltip():
    """测试Tooltip组件"""
    
    title = Text(text="Tooltip - 文字提示", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="将鼠标悬停在按钮上查看提�?,
        font_size=13
    )
    
    # 不同位置的Tooltip
    btn_top = Button(text="上方提示", height=36)
    tooltip_top = Tooltip(
        target=btn_top,
        content="这是上方的提�?,
        position="top"
    )
    
    btn_bottom = Button(text="下方提示", height=36)
    tooltip_bottom = Tooltip(
        target=btn_bottom,
        content="这是下方的提�?,
        position="bottom"
    )
    
    btn_left = Button(text="左侧提示", height=36)
    tooltip_left = Tooltip(
        target=btn_left,
        content="这是左侧的提�?,
        position="left"
    )
    
    btn_right = Button(text="右侧提示", height=36)
    tooltip_right = Tooltip(
        target=btn_right,
        content="这是右侧的提�?,
        position="right"
    )
    
    # 布局
    buttons_row1 = Row(
        children=[tooltip_top, SizedBox(width=20), tooltip_bottom],
        spacing=0
    )
    
    buttons_row2 = Row(
        children=[tooltip_left, SizedBox(width=20), tooltip_right],
        spacing=0
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=10),
            description,
            SizedBox(height=20),
            buttons_row1,
            SizedBox(height=15),
            buttons_row2
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Tooltip组件测试程序")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - 不同位置的Tooltip（上、下、左、右�?)
    print("  - 鼠标悬停显示，移开隐藏")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_tooltip(),
            SizedBox(height=20)
        ],
        padding=30,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="Tooltip组件测试",
        width=700,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 将鼠标悬停在按钮上查看Tooltip")
    print("  - Tooltip会在300ms后显�?)
    print("  - 鼠标移开�?00ms隐藏")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Tooltip
)


def test_tooltip():
    """测试Tooltip组件"""
    
    title = Text(text="Tooltip - 文字提示", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="将鼠标悬停在按钮上查看提�?,
        font_size=13
    )
    
    # 不同位置的Tooltip
    btn_top = Button(text="上方提示", height=36)
    tooltip_top = Tooltip(
        target=btn_top,
        content="这是上方的提�?,
        position="top"
    )
    
    btn_bottom = Button(text="下方提示", height=36)
    tooltip_bottom = Tooltip(
        target=btn_bottom,
        content="这是下方的提�?,
        position="bottom"
    )
    
    btn_left = Button(text="左侧提示", height=36)
    tooltip_left = Tooltip(
        target=btn_left,
        content="这是左侧的提�?,
        position="left"
    )
    
    btn_right = Button(text="右侧提示", height=36)
    tooltip_right = Tooltip(
        target=btn_right,
        content="这是右侧的提�?,
        position="right"
    )
    
    # 布局
    buttons_row1 = Row(
        children=[tooltip_top, SizedBox(width=20), tooltip_bottom],
        spacing=0
    )
    
    buttons_row2 = Row(
        children=[tooltip_left, SizedBox(width=20), tooltip_right],
        spacing=0
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=10),
            description,
            SizedBox(height=20),
            buttons_row1,
            SizedBox(height=15),
            buttons_row2
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Tooltip组件测试程序")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - 不同位置的Tooltip（上、下、左、右�?)
    print("  - 鼠标悬停显示，移开隐藏")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_tooltip(),
            SizedBox(height=20)
        ],
        padding=30,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="Tooltip组件测试",
        width=700,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 将鼠标悬停在按钮上查看Tooltip")
    print("  - Tooltip会在300ms后显�?)
    print("  - 鼠标移开�?00ms隐藏")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Tooltip
)


def test_tooltip():
    """测试Tooltip组件"""
    
    title = Text(text="Tooltip - 文字提示", type="primary", bold=True, font_size=18)
    
    description = Text(
        text="将鼠标悬停在按钮上查看提�?,
        font_size=13
    )
    
    # 不同位置的Tooltip
    btn_top = Button(text="上方提示", height=36)
    tooltip_top = Tooltip(
        target=btn_top,
        content="这是上方的提�?,
        position="top"
    )
    
    btn_bottom = Button(text="下方提示", height=36)
    tooltip_bottom = Tooltip(
        target=btn_bottom,
        content="这是下方的提�?,
        position="bottom"
    )
    
    btn_left = Button(text="左侧提示", height=36)
    tooltip_left = Tooltip(
        target=btn_left,
        content="这是左侧的提�?,
        position="left"
    )
    
    btn_right = Button(text="右侧提示", height=36)
    tooltip_right = Tooltip(
        target=btn_right,
        content="这是右侧的提�?,
        position="right"
    )
    
    # 布局
    buttons_row1 = Row(
        children=[tooltip_top, SizedBox(width=20), tooltip_bottom],
        spacing=0
    )
    
    buttons_row2 = Row(
        children=[tooltip_left, SizedBox(width=20), tooltip_right],
        spacing=0
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=10),
            description,
            SizedBox(height=20),
            buttons_row1,
            SizedBox(height=15),
            buttons_row2
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("Tooltip组件测试程序")
    print("=" * 60)
    print()
    print("测试内容�?)
    print("  - 不同位置的Tooltip（上、下、左、右�?)
    print("  - 鼠标悬停显示，移开隐藏")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_tooltip(),
            SizedBox(height=20)
        ],
        padding=30,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="Tooltip组件测试",
        width=700,
        height=400,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 将鼠标悬停在按钮上查看Tooltip")
    print("  - Tooltip会在300ms后显�?)
    print("  - 鼠标移开�?00ms隐藏")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
