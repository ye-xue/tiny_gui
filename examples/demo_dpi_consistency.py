"""
演示 DPI 缩放的一致性

验证窗口尺寸、事件坐标和渲染都使用逻辑像素
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from tiny_gui import Window, Column, Text, Button, DesignTokens


class DpiTestComponent(Column):
    """DPI 测试组件"""
    
    def __init__(self):
        super().__init__()
        
        # 添加一些子组件用于测试
        self.add_child(Text("DPI 缩放测试", font_size=20))
        self.add_child(Text("窗口尺寸应该保持为逻辑像素"))
        self.add_child(Text("尝试调整窗口大小或移动鼠标查看坐标"))
    
    def on_mount(self):
        """组件挂载时打印信息"""
        print(f"[DpiTest] Component mounted")
        print(f"[DpiTest] Window size: {self.parent.width} x {self.parent.height} (logical pixels)")
    
    def get_preferred_size(self):
        return (400, 300)
    
    def render(self, context):
        from tiny_gui.platform.rendering import Rect, Color
        
        # 绘制背景
        bg_color = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(rect, fill_color=bg_color)
        
        # 渲染子组件
        super().render(context)


def main():
    """主函数"""
    print("=" * 60)
    print("演示：DPI 缩放一致性")
    print("=" * 60)
    
    # 创建窗口（使用逻辑像素）
    window = Window(
        title="DPI 缩放测试",
        width=500,   # 逻辑像素
        height=400   # 逻辑像素
    )
    
    # 创建测试组件
    test = DpiTestComponent()
    window.add_child(test)
    
    print("\n提示：")
    print("1. 窗口尺寸在代码中使用逻辑像素（500x400）")
    print("2. 平台层会自动将逻辑像素转换为物理像素")
    print("3. 事件坐标已经是逻辑像素（平台层已转换）")
    print("4. 渲染时使用逻辑像素，渲染层负责转换")
    print("\n运行窗口...")
    
    # 运行窗口
    window.run()
    
    print("\n窗口已关闭")


if __name__ == "__main__":
    main()
