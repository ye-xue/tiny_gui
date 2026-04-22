"""
Input 全面测试程序
测试所有输入框功能�?
1. 基本输入和中文IME
2. 光标和焦点管�?
3. 文本选择（鼠标拖拽、双击选词、三击全选）
4. 键盘操作（方向键、Home/End、Ctrl+A/C/V/X�?
5. 水平滚动和长文本
6. 密码模式 (input_type='password')
7. 只读模式 (readonly=True)
8. 占位�?
"""

from tiny_gui.ui import Window, Column, Input, Text, SizedBox, Divider

def create_test_window():
    """创建测试窗口"""
    
    # 1. 基本输入�?
    basic_field = Input(
        placeholder="请输入文�?..",
    )
    
    # 2. 已有文本的输入框
    text_field = Input(
        text="这是已有文本，可以编�?,
        placeholder="另一个输入框",
    )
    
    # 3. 自定义字体大�?
    custom_font_field = Input(
        placeholder="自定义字体大�?,
        font_size=20
    )
    
    # 4. 密码模式
    password_field = Input(
        text="password123",
        placeholder="请输入密�?,
        input_type='password'
    )
    
    # 5. 只读模式
    readonly_field = Input(
        text="这是只读文本，不能编辑但可以复制",
    )
    readonly_field.readonly = True
    
    # 6. 最大长度限�?
    limited_field = Input(
        placeholder="最多输�?0个字�?,
        max_length=20
    )
    
    # 7. 长文本测试（用于测试滚动�?
    long_text = "这是一个很长的文本，用于测试水平滚动功能。当文本超出输入框宽度时，应该自动滚动以显示光标位置。你可以通过方向键移动光标，或者用鼠标点击来定位�?
    long_text_field = Input(
        text=long_text,
        placeholder="长文本测�?
    )
    
    # 使用Column布局
    column = Column(
        children=[
            Text("Input 全面测试", font_size=18),
            SizedBox(height=20),
            
            Text("1. 基本输入�?, font_size=14),
            basic_field,
            SizedBox(height=15),
            
            Text("2. 已有文本", font_size=14),
            text_field,
            SizedBox(height=15),
            
            Text("3. 自定义字�?(20px)", font_size=14),
            custom_font_field,
            SizedBox(height=15),
            
            Text("4. 密码模式 (password=True)", font_size=14),
            password_field,
            SizedBox(height=15),
            
            Text("5. 只读模式 (readonly=True)", font_size=14),
            readonly_field,
            SizedBox(height=15),
            
            Text("6. 最大长度限�?(max_length=20)", font_size=14),
            limited_field,
            SizedBox(height=15),
            
            Text("7. 长文本测试（测试滚动�?, font_size=14),
            long_text_field,
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 70)
    print("Input 全面功能测试")
    print("=" * 70)
    print("\n请测试以下功能：")
    print("\n【基本功能�?)
    print("1. �?点击输入�?- 显示光标并获取焦�?)
    print("2. �?输入文本 - 正常显示")
    print("3. �?输入中文 - 输入法在光标位置")
    print("4. �?占位�?- 空输入框显示提示文本")
    print("\n【文本选择�?)
    print("5. �?鼠标拖拽选择 - 拖动鼠标选择文本")
    print("6. �?双击选词 - 快速双击选中一个单�?)
    print("7. �?三击全�?- 快速三击选中全部文本")
    print("8. �?Shift+方向�?- 扩展选择")
    print("9. �?Ctrl+A - 全�?)
    print("\n【键盘操作�?)
    print("10. �?方向�?- 移动光标")
    print("11. �?Home/End - 跳到开�?结尾")
    print("12. �?Backspace/Delete - 删除字符")
    print("13. �?Ctrl+C/V/X - 复制/粘贴/剪切")
    print("\n【特殊模式�?)
    print("14. �?密码模式 - 输入显示�?•••�?)
    print("15. �?只读模式 - 不能编辑，但可选中和复�?)
    print("16. �?最大长�?- 超过限制不能输入")
    print("\n【高级功能�?)
    print("17. �?水平滚动 - 长文本自动滚�?)
    print("18. �?拖拽超出边界 - 自动滚动并扩展选择")
    print("19. �?选中背景裁剪 - 不超出输入框边界")
    print("\n" + "=" * 70)
    
    root = create_test_window()
    window = Window(title="Input全面测试", width=800, height=700, child=root)
    window.run()
