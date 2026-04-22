"""
Loading 加载组件测试程序
"""

from tiny_gui.ui import Window, Column, Loading, Text, SizedBox, Button

def create_test_window():
    """创建测试窗口"""
    
    # 基础Loading组件
    loading1 = Loading(
        loading=True,
        text="加载�?.."
    )
    
    # 自定义尺寸的Loading
    loading2 = Loading(
        loading=True,
        text="大尺寸加�?,
        spinner_size=50,
        font_size=18
    )
    
    # 小尺寸Loading
    loading3 = Loading(
        loading=True,
        text="小尺�?,
        spinner_size=20,
        font_size=12
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Loading 加载组件测试", font_size=18),
            SizedBox(height=20),
            
            Text("基础Loading（默认尺寸）", font_size=14),
            SizedBox(height=10),
            loading1,
            SizedBox(height=20),
            
            Text("大尺寸Loading (spinner=50, font=18)", font_size=14),
            SizedBox(height=10),
            loading2,
            SizedBox(height=20),
            
            Text("小尺寸Loading (spinner=20, font=12)", font_size=14),
            SizedBox(height=10),
            loading3,
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Loading 加载组件测试")
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础加载动画")
    print("2. �?自定义旋转圆圈大�?)
    print("3. �?自定义字体大�?)
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Loading测试", width=600, height=500, child=root)
    window.run()
