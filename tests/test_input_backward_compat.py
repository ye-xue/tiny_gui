"""
测试Input组件的向后兼容�?
确保旧的TextField代码仍然可以正常工作
"""

from tiny_gui.ui import Window, Column, Input, TextField, Text, SizedBox

def test_backward_compatibility():
    """测试向后兼容�?""
    
    # 1. 使用新的Input API
    input_field = Input(
        placeholder="使用Input�?,
        input_type='text'
    )
    
    # 2. 使用旧的TextField别名（应该完全相同）
    textfield_alias = TextField(
        placeholder="使用TextField别名"
    )
    
    # 3. 密码模式 - 新API
    password_new = Input(
        text="secret123",
        input_type='password',
        placeholder="密码模式（新API�?
    )
    
    # 4. 只读模式 - 通过属性设�?
    readonly_field = Input(
        text="只读文本"
    )
    readonly_field.readonly = True
    
    column = Column(
        children=[
            Text("向后兼容性测�?, font_size=18),
            SizedBox(height=20),
            
            Text("1. 使用Input类（新API�?, font_size=14),
            input_field,
            SizedBox(height=15),
            
            Text("2. 使用TextField别名（旧代码兼容�?, font_size=14),
            textfield_alias,
            SizedBox(height=15),
            
            Text("3. 密码模式（input_type='password'�?, font_size=14),
            password_new,
            SizedBox(height=15),
            
            Text("4. 只读模式（readonly=True�?, font_size=14),
            readonly_field,
        ],
        padding=20,
        spacing=10
    )
    
    return column


if __name__ == '__main__':
    print("=" * 70)
    print("Input/TextField 向后兼容性测�?)
    print("=" * 70)
    print("\n此测试验证：")
    print("1. �?新的Input类可以正常使�?)
    print("2. �?旧的TextField别名仍然有效（向后兼容）")
    print("3. �?input_type参数支持 'text' | 'password' | 'textarea'")
    print("4. �?readonly属性可以通过实例属性设�?)
    print("\n两个输入框都应该能正常工作，功能完全相同�?)
    print("=" * 70)
    
    root = test_backward_compatibility()
    window = Window(title="向后兼容性测�?, width=600, height=500, child=root)
    window.run()
