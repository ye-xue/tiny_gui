"""
Slider 滑块组件测试程序
"""

from tiny_gui.ui import Window, Column, Slider, Text, SizedBox

def create_test_window():
    """创建测试窗口"""
    
    # 创建多个不同配置的滑�?
    slider1 = Slider(
        value=30,
        min_value=0,
        max_value=100,
        step=1
    )
    
    slider2 = Slider(
        value=50,
        min_value=0,
        max_value=100,
        step=10,
        track_height=8,
        thumb_size=20
    )
    
    slider3 = Slider(
        value=75,
        min_value=0,
        max_value=100,
        step=5,
        track_height=10,
        thumb_size=24
    )
    
    slider4 = Slider(
        value=60,
        min_value=-50,
        max_value=50,
        step=2
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Slider 滑块组件测试", font_size=18),
            SizedBox(height=20),
            
            Text("基础滑块 (0-100, step=1, value=30)", font_size=14),
            SizedBox(height=10),
            slider1,
            SizedBox(height=20),
            
            Text("自定义尺�?(track_height=8, thumb_size=20, step=10)", font_size=14),
            SizedBox(height=10),
            slider2,
            SizedBox(height=20),
            
            Text("大尺寸滑�?(track_height=10, thumb_size=24, step=5)", font_size=14),
            SizedBox(height=10),
            slider3,
            SizedBox(height=20),
            
            Text("负数范围 (-50�?0, step=2, value=60)", font_size=14),
            SizedBox(height=10),
            slider4,
            SizedBox(height=20),
            
            Text("提示：拖动滑块可以改变�?, font_size=12),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Slider 滑块组件测试")
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?基础滑块功能")
    print("2. �?自定义轨道高度和滑块大小")
    print("3. �?不同步长设置")
    print("4. �?负数范围支持")
    print("5. �?鼠标拖动交互")
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Slider测试", width=600, height=500, child=root)
    window.run()
