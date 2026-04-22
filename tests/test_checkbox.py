"""
Checkbox 复选框组件测试程序
"""

from tiny_gui.ui import Window, Column, Checkbox, Text, SizedBox

def create_test_window():
    """创建测试窗口"""
    
    # 创建多个不同配置的复选框
    checkbox1 = Checkbox(
        value=False,
        label="未选中"
    )
    
    checkbox2 = Checkbox(
        value=True,
        label="已选中"
    )
    
    checkbox3 = Checkbox(
        value=False,
        label="半选中状�?,
        indeterminate=True
    )
    
    checkbox4 = Checkbox(
        value=True,
        label="自定义尺�?,
        box_size=24,
        border_width=2
    )
    
    checkbox5 = Checkbox(
        value=False,
        label=""  # 无标�?
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Checkbox 复选框组件测试", font_size=18),
            SizedBox(height=20),
            
            checkbox1,
            SizedBox(height=15),
            
            checkbox2,
            SizedBox(height=15),
            
            checkbox3,
            SizedBox(height=15),
            
            checkbox4,
            SizedBox(height=15),
            
            checkbox5,
            SizedBox(height=20),
            
            Text("提示：点击复选框可以切换状�?, font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Checkbox 复选框组件测试")
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础复选框功能")
    print("2. �?选中/未选中状�?)
    print("3. �?半选中状�?)
    print("4. �?自定义尺�?)
    print("5. �?带标�?无标�?)
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Checkbox测试", width=600, height=500, child=root)
    window.run()
