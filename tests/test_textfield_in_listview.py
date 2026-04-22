"""
测试ListView中的Input焦点问题
"""

from tiny_gui.ui import Window, Column, Row, Text, Input, SizedBox, ListView

def test_input_in_listview():
    """测试ListView中的Input"""
    
    input1 = Input(placeholder="ListView中的输入�?")
    input2 = Input(placeholder="ListView中的输入�?")
    
    # 使用ListView包裹
    listview = ListView(
        children=[
            Text(text="测试ListView中的Input", font_size=16),
            SizedBox(height=10),
            input1,
            SizedBox(height=10),
            input2,
            SizedBox(height=10),
            Text(text="如果点击输入框无反应，说明有事件传递问�?),
        ],
        padding=20,
        spacing=5,
        show_scrollbar=True
    )
    
    window = Window(
        title="ListView Input测试",
        width=600,
        height=400,
        child=listview
    )
    
    print("=" * 60)
    print("测试：ListView中的Input是否能获得焦�?)
    print("=" * 60)
    print("\n请尝试：")
    print("1. 点击第一个输入框 - 应该显示光标")
    print("2. 点击第二个输入框 - 应该显示光标")
    print("3. 输入文本 - 应该能正常输�?)
    print("\n如果点击无反应，说明ListView的事件传递有问题")
    print("=" * 60)
    
    window.run()


def test_input_without_listview():
    """测试不使用ListView的Input（对照组�?""
    
    input1 = Input(placeholder="Column中的输入�?")
    input2 = Input(placeholder="Column中的输入�?")
    
    # 使用Column包裹（不使用ListView�?
    column = Column(
        children=[
            Text(text="测试Column中的Input", font_size=16),
            SizedBox(height=10),
            input1,
            SizedBox(height=10),
            input2,
            SizedBox(height=10),
            Text(text="这个应该能正常工�?),
        ],
        padding=20,
        spacing=5
    )
    
    window = Window(
        title="Column Input测试（对照）",
        width=600,
        height=400,
        child=column
    )
    
    print("=" * 60)
    print("测试：Column中的Input（对照组�?)
    print("=" * 60)
    print("\n这个应该能正常工�?)
    print("=" * 60)
    
    window.run()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'column':
        # 测试Column版本（对照）
        test_input_without_listview()
    else:
        # 测试ListView版本
        test_input_in_listview()
