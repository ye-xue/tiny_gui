"""
测试 before_mount 生命周期钩子
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Window, Column, Text
from tiny_gui.core import create_signal


class TestComponent(Text):
    """测试组件 - 验证生命周期执行顺序"""
    
    def __init__(self, name: str, **kwargs):
        super().__init__(text=f"{name}: Init", **kwargs)
        self.name = name
        self.events = []
    
    def before_mount(self):
        """挂载前"""
        self.events.append("before_mount")
        print(f"[{self.name}] before_mount() called")
        self.text = f"{self.name}: Before Mount"
    
    def on_mount(self):
        """挂载后"""
        self.events.append("on_mount")
        print(f"[{self.name}] on_mount() called")
        self.text = f"{self.name}: Mounted ✓"
    
    def on_unmount(self):
        """卸载前"""
        self.events.append("on_unmount")
        print(f"[{self.name}] on_unmount() called")


def main():
    """测试生命周期"""
    
    print("=" * 60)
    print("测试 before_mount 生命周期")
    print("=" * 60)
    print("\n预期执行顺序:")
    print("1. before_mount()")
    print("2. on_mount()")
    print("3. 关闭窗口时调用 on_unmount()\n")
    
    # 创建测试组件
    comp1 = TestComponent("Component-1", font_size=18)
    comp2 = TestComponent("Component-2", font_size=18)
    
    # 创建窗口
    window = Window(
        title="生命周期测试",
        width=400,
        height=300,
        children=[
            Column(
                children=[
                    Text(text="🧪 生命周期测试", font_size=22, bold=True),
                    comp1,
                    comp2,
                    Text(text="\n观察控制台输出，验证执行顺序", font_size=12, type="info"),
                ],
                padding=30
            )
        ]
    )
    
    # 运行窗口
    window.run()
    
    # 验证生命周期调用顺序
    print("\n" + "=" * 60)
    print("生命周期调用验证:")
    print("=" * 60)
    
    for comp in [comp1, comp2]:
        expected = ["before_mount", "on_mount"]
        actual = comp.events
        
        print(f"\n{comp.name}:")
        print(f"  期望: {expected}")
        print(f"  实际: {actual}")
        
        if actual == expected:
            print(f"  ✅ 通过")
        else:
            print(f"  ❌ 失败")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
