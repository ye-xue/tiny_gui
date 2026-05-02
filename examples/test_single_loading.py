"""
测试单个Loading按钮的流畅度
"""
import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Window, Column, Button, SizedBox, Text


def create_test_window():
    """创建简单的测试窗口"""
    
    def on_click():
        """点击按钮切换loading状态"""
        btn.loading = not btn.loading
        if btn.loading:
            btn.text = "加载中..."
        else:
            btn.text = "点击我"
        print(f"Button loading: {btn.loading}")
    
    # 创建一个初始为loading状态的按钮
    btn = Button(text="加载中...", type="primary", loading=True, on_click=on_click)
    
    window = Window(
        title="Single Loading Button Test",
        width=400,
        height=300,
        children=[
            Column(
                children=[
                    SizedBox(height=50),
                    Text(text="测试单个Loading按钮的流畅度", font_size=16, bold=True),
                    SizedBox(height=20),
                    Text(text="点击按钮可以切换loading状态", font_size=12, type="info"),
                    SizedBox(height=30),
                    btn,
                    SizedBox(height=20),
                    Text(text="观察动画是否流畅，界面是否卡顿", font_size=12, type="warning"),
                ],
                spacing=10
            )
        ]
    )
    
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("🧪 单个Loading按钮流畅度测试")
    print("=" * 70)
    print("测试内容：")
    print("  • 单个Spinner动画是否流畅")
    print("  • 界面是否有卡顿")
    print("  • CPU占用是否正常")
    print("\n操作说明：")
    print("  • 观察旋转动画是否流畅")
    print("  • 点击按钮切换loading状态")
    print("  • 移动鼠标测试交互响应")
    print("=" * 70)
    
    window = create_test_window()
    window.run()
