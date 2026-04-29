"""
h 函数简单示例 - 显示一个响应式计数器界面

这个示例展示了：
1. 使用 h 函数构建 UI
2. 响应式数据自动更新
3. 细粒度更新机制
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import h
from tiny_gui.core import create_signal
from tiny_gui.ui import Window, Column, Row, SizedBox, Text, Button


def main():
    """简单的 h 函数示例"""
    
    # ✅ 创建响应式状态
    count, set_count = create_signal(0)
    
    print("=" * 60)
    print("h 函数简单示例")
    print("=" * 60)
    print("\n提示:")
    print("- 点击按钮修改计数")
    print("- Text 组件会自动更新")
    print("- 关闭窗口退出程序\n")
    
    # ✅ 使用 h 函数构建 UI（混合方式）
    # 外层用 h(Window, ...)，内层直接用普通组件
    window = h(Window,
        title="h 函数示例",
        width=450,
        height=350,
        children=[
            # ✅ 直接使用 Column 组件对象，不用 h(Column, ...)
            Column(
                cross_axis_align='start',  # 左对齐
                padding=40,
                spacing=20,
                children=[
                    # 标题 - 普通 Text
                    Text(text="🎯 h 函数示例", font_size=22, bold=True),
                    
                    # 间距 - 普通 SizedBox
                    SizedBox(height=30),
                    
                    # ✅ 响应式文本 - 需要 h 函数包装
                    h(Text, 
                        text=count,  # 直接传入 getter，自动更新
                        font_size=32, 
                        bold=True,
                        type="primary"
                    ),
                    
                    # 间距 - 普通 SizedBox
                    SizedBox(height=20),
                    
                    # 按钮行 - 普通 Row
                    Row(
                        spacing=15,
                        children=[
                            # 普通 Button
                            Button(
                                text="-1",
                                on_click=lambda: set_count(count() - 1),
                                type="danger"
                            ),
                            Button(
                                text="+1",
                                on_click=lambda: set_count(count() + 1),
                                type="success"
                            ),
                            Button(
                                text="重置",
                                on_click=lambda: set_count(0)
                            ),
                        ]
                    ),
                    
                    # 间距 - 普通 SizedBox
                    SizedBox(height=30),
                    
                    # 提示信息 - 普通 Text
                    Text(
                        text="💡 h 函数自动识别响应式属性",
                        font_size=12,
                        type="info"
                    ),
                    Text(
                        text="   数据变化时自动更新组件",
                        font_size=12,
                        type="info"
                    ),
                ]
            )
        ]
    )
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
