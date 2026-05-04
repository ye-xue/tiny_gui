"""
自定义 DPI 缩放功能演示
展示如何通过 window.scale_factor 动态调整界面大小
"""
import sys
import os

# 获取项目根目录和 src 目录
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_path = os.path.join(project_root, 'src')

# 将 src 目录加入系统路径
if src_path not in sys.path:
    sys.path.insert(0, src_path)

from tiny_gui import Window, Column, Text, Button, DesignTokens, create_signal


text, set_text = create_signal('当前缩放比例: 1.0x')

def demo_custom_dpi():
    # 创建一些基础组件
    content = Column(
        children=[
            Text(text, font_size=20),
            Text("尝试使用快捷键或代码修改 scale_factor", font_size=14, type="secondary"),
            Button(text="放大 (1.2x)", on_click=lambda: on_scale_factor_changed(1.2)),
            Button(text="缩小 (0.8x)", on_click=lambda: on_scale_factor_changed(0.8)),
            Button(text="重置 (1.0x)", on_click=lambda: on_scale_factor_changed()),
        ],
        spacing=20,
        padding=40
    )

    # 创建窗口
    win = Window(
        title="Custom DPI Scaling Demo",
        width=600,
        height=400,
        child=content
    )

    def on_scale_factor_changed(scale_factor=None):
        if scale_factor is not None:
            win.scale_factor = win.scale_factor * scale_factor
        else:
            win.scale_factor = 1.0
        set_text(f'当前缩放比例: {win.scale_factor:.1f}x')
    
    win.run()

if __name__ == "__main__":
    demo_custom_dpi()
