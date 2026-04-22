"""
Progress 进度条组件测试程�?
"""

from tiny_gui.ui import Window, Column, Progress, Text, SizedBox, Row

def create_test_window():
    """创建测试窗口"""
    
    # 创建多个不同状态的进度�?
    progress1 = Progress(
        percentage=30,
        type="primary",
        height=10
    )
    
    progress2 = Progress(
        percentage=60,
        type="success",
        height=15
    )
    
    progress3 = Progress(
        percentage=85,
        type="warning",
        height=20
    )
    
    progress4 = Progress(
        percentage=100,
        type="danger",
        height=25
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Progress 进度条测�?, font_size=18),
            SizedBox(height=20),
            
            Text("Primary - 30%", font_size=14),
            SizedBox(height=5),
            progress1,
            SizedBox(height=15),
            
            Text("Success - 60% (高度15)", font_size=14),
            SizedBox(height=5),
            progress2,
            SizedBox(height=15),
            
            Text("Warning - 85% (高度20)", font_size=14),
            SizedBox(height=5),
            progress3,
            SizedBox(height=15),
            
            Text("Danger - 100% (高度25)", font_size=14),
            SizedBox(height=5),
            progress4,
            SizedBox(height=20),
            
            Text("自定义圆角和高度", font_size=16),
            SizedBox(height=10),
            Progress(percentage=45, type="primary", height=30, border_radius=15),
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 60)
    print("Progress 进度条组件测�?)
    print("=" * 60)
    print("\n测试内容�?)
    print("1. �?不同百分比显�?)
    print("2. �?不同颜色主题（primary/success/warning/danger�?)
    print("3. �?自定义高�?)
    print("4. �?自定义圆�?)
    print("\n" + "=" * 60)
    
    root = create_test_window()
    window = Window(title="Progress测试", width=600, height=500, child=root)
    window.run()
