"""
Radio 单选按钮组件测试程�?
"""

from tiny_gui.ui import Window, Column, Radio, Text, SizedBox

def create_test_window():
    """创建测试窗口"""
    
    # 第一组单选按�?
    radio1 = Radio(
        label="选项A",
        group="group1",
        radio_value="A"
    )
    
    radio2 = Radio(
        label="选项B",
        group="group1",
        radio_value="B"
    )
    
    radio3 = Radio(
        label="选项C",
        group="group1",
        radio_value="C"
    )
    
    # 第二组单选按钮（自定义尺寸）
    radio4 = Radio(
        label="大尺�?",
        group="group2",
        radio_value="large1",
        outer_size=24,
        inner_size=14
    )
    
    radio5 = Radio(
        label="大尺�?",
        group="group2",
        radio_value="large2",
        outer_size=24,
        inner_size=14
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Radio 单选按钮组件测�?, font_size=18),
            SizedBox(height=20),
            
            Text("第一组（基础尺寸�?, font_size=14),
            SizedBox(height=10),
            radio1,
            SizedBox(height=10),
            radio2,
            SizedBox(height=10),
            radio3,
            SizedBox(height=20),
            
            Text("第二组（自定义尺寸）", font_size=14),
            SizedBox(height=10),
            radio4,
            SizedBox(height=10),
            radio5,
            SizedBox(height=20),
            
            Text("提示：每组只能选择一个选项", font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Radio 单选按钮组件测�?)
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础单选功�?)
    print("2. �?单选组管理")
    print("3. �?自定义尺�?)
    print("4. �?多组独立选择")
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Radio测试", width=600, height=500, child=root)
    window.run()
