"""
Switch 开关组件测试程�?
"""

from tiny_gui.ui import Window, Column, Switch, Text, SizedBox, Row

def create_test_window():
    """创建测试窗口"""
    
    # 创建多个不同配置的开�?
    switch1 = Switch(
        value=False
    )
    
    switch2 = Switch(
        value=True
    )
    
    switch3 = Switch(
        value=False,
        width=60,
        height=30,
        thumb_size=26
    )
    
    switch4 = Switch(
        value=True,
        width=40,
        height=20,
        thumb_size=16
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Switch 开关组件测�?, font_size=18),
            SizedBox(height=20),
            
            Text("基础开�?- 关闭状�?, font_size=14),
            SizedBox(height=10),
            switch1,
            SizedBox(height=20),
            
            Text("基础开�?- 开启状�?, font_size=14),
            SizedBox(height=10),
            switch2,
            SizedBox(height=20),
            
            Text("大尺寸开�?(60x30, thumb=26)", font_size=14),
            SizedBox(height=10),
            switch3,
            SizedBox(height=20),
            
            Text("小尺寸开�?(40x20, thumb=16)", font_size=14),
            SizedBox(height=10),
            switch4,
            SizedBox(height=20),
            
            Text("提示：点击开关可以切换状�?, font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Switch 开关组件测�?)
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础开关功�?)
    print("2. �?开�?关闭状态显�?)
    print("3. �?自定义尺�?)
    print("4. �?鼠标点击交互")
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Switch测试", width=600, height=500, child=root)
    window.run()
