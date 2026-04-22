"""
Divider 分割线组件测试程�?
"""

from tiny_gui.ui import Window, Column, Divider, Text, SizedBox

def create_test_window():
    """创建测试窗口"""
    
    # 基础水平分割�?
    divider1 = Divider()
    
    # 带文字的水平分割�?
    divider2 = Divider(text="分隔�?)
    
    # 虚线分割�?
    divider3 = Divider(text="虚线", dashed=True)
    
    # 自定义宽度和颜色的分割线
    divider4 = Divider(
        text="粗线�?,
        line_width=3,
        line_color="#FF0000"
    )
    
    # 垂直分割�?
    divider5 = Divider(direction="vertical")
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Divider 分割线组件测�?, font_size=18),
            SizedBox(height=20),
            
            Text("基础水平分割�?, font_size=14),
            divider1,
            SizedBox(height=10),
            
            Text("带文字的分割�?, font_size=14),
            divider2,
            SizedBox(height=10),
            
            Text("虚线分割�?, font_size=14),
            divider3,
            SizedBox(height=10),
            
            Text("自定义宽度（3px）和颜色（红色）", font_size=14),
            divider4,
            SizedBox(height=20),
            
            Text("提示：垂直分割线需要配合Row布局使用", font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Divider 分割线组件测�?)
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础水平分割�?)
    print("2. �?带文字分割线")
    print("3. �?虚线分割�?)
    print("4. �?自定义宽度和颜色")
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Divider测试", width=600, height=500, child=root)
    window.run()
