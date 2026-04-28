"""
Loading 组件刷新率自适应示例

演示 Loading 组件如何根据屏幕刷新率自动调整动画频率。
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import Window, Column, Row, Button, Loading, Text
from tiny_gui.core import create_signal


def main():
    print("=" * 60)
    print("Loading 组件刷新率自适应示例")
    print("=" * 60)
    
    # ✅ 创建响应式状态
    is_loading, set_loading = create_signal(True)
    
    # ✅ 使用 h 函数构建 UI
    from tiny_gui.core.h_function import h
    
    window = h(Window,
        title="Loading 刷新率自适应",
        width=500,
        height=400,
        children=[
            Column(
                cross_axis_align='center',
                main_axis_align='center',
                spacing=30,
                padding=40,
                children=[
                    # 标题
                    h(Text,
                        text="Loading 组件演示",
                        font_size=24,
                        bold=True,
                        type="primary"
                    ),
                    
                    # Loading 组件（带动画）
                    Loading(
                        loading=is_loading,
                        text="加载中...",
                        spinner_size=40,
                        font_size=14,
                        children=[
                            h(Text,
                                text="Loading 组件会根据屏幕刷新率自动调整动画频率",
                                font_size=12,
                                type="info"
                            )
                        ]
                    ),
                    
                    # 控制按钮
                    Row(
                        spacing=15,
                        children=[
                            Button(
                                text="开始加载",
                                on_click=lambda: set_loading(True),
                                type="success"
                            ),
                            Button(
                                text="停止加载",
                                on_click=lambda: set_loading(False),
                                type="danger"
                            ),
                        ]
                    ),
                    
                    # 说明文本
                    h(Text,
                        text="💡 Loading 组件会自动检测显示器刷新率并优化动画性能",
                        font_size=11,
                        type="info"
                    ),
                ]
            )
        ]
    )
    
    print("\n提示:")
    print("- Loading 组件已启动，观察旋转动画")
    print("- 点击按钮可以控制加载状态")
    print("- 查看控制台输出，确认刷新率检测结果")
    print("- 关闭窗口退出程序\n")
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
