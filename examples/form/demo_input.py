#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Input 输入框组件完整功能演示
展示所有输入类型、样式和交互效果
"""


# 添加src目录到路径

from tiny_gui.ui import Window, Column, Row, Text, Input, SizedBox, Divider, ListView, Button
from tiny_gui.core import create_signal, create_computed


def create_demo_window():
    """创建完整的输入框演示窗口"""
    
    # 创建响应式变量用于演示
    reactive_text, set_reactive_text = create_signal("")
    password_text, set_password_text = create_signal("")
    textarea_text, set_textarea_text = create_signal("")
    
    reactive_display = create_computed(lambda: f"当前值: {reactive_text()}")
    password_display = create_computed(lambda: f"密码长度: {len(password_text())}")
    textarea_display = create_computed(lambda: f"字符数: {len(textarea_text())}")
    
    # 构建UI
    content = Column(
        children=[
            # ========== 标题 ==========
            Text(text="📝 Input 输入框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示所有输入类型、样式和交互效果", type="info", font_size=14),
            SizedBox(height=30),
            
            # ========== 第一部分：基础文本输入 ==========
            Text(text="1️⃣  基础文本输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="默认的单行文本输入框", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=reactive_text,
                placeholder="请输入文本内容...",
                on_change=lambda text: print(f"文本变化: {text}")
            ),
            SizedBox(height=10),
            Text(text=reactive_display, type="success", font_size=12),
            SizedBox(height=30),
            
            # ========== 第二部分：密码输入 ==========
            Text(text="2️⃣  密码输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="隐藏输入内容，显示为掩码字符", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=password_text,
                placeholder="请输入密码...",
                input_type='password',
                on_change=lambda text: print(f"密码变化: {'*' * len(text)}")
            ),
            SizedBox(height=10),
            Text(text=password_display, type="warning", font_size=12),
            SizedBox(height=30),
            
            # ========== 第三部分：多行文本输入 ==========
            Text(text="3️⃣  多行文本输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="支持多行输入的文本区域", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=textarea_text,
                placeholder="请输入多行文本...\n支持换行输入",
                input_type='textarea',
                height=100,
                on_change=lambda text: print(f"多行文本变化: {text[:50]}...")
            ),
            SizedBox(height=10),
            Text(text=textarea_display, type="info", font_size=12),
            SizedBox(height=30),
            
            # ========== 第四部分：带长度限制的输入 ==========
            Text(text="4️⃣  带长度限制的输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="限制最大输入长度为20个字符", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="最多输入20个字符...",
                max_length=20,
                on_change=lambda text: print(f"受限文本: {text} (长度: {len(text)})")
            ),
            SizedBox(height=30),
            
            # ========== 第五部分：只读输入框 ==========
            Text(text="5️⃣  只读输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="不可编辑的输入框，用于显示信息", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text="这是只读文本，无法编辑",
                readonly=True,
                on_change=lambda text: print("这个回调不应该被触发")
            ),
            SizedBox(height=30),
            
            # ========== 第六部分：不同尺寸的输入框 ==========
            Text(text="6️⃣  不同尺寸的输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过height参数控制输入框高度", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Input(placeholder="小尺寸输入框", height=30, font_size=12),
                    SizedBox(height=10),
                    Input(placeholder="中等尺寸输入框", height=40, font_size=14),
                    SizedBox(height=10),
                    Input(placeholder="大尺寸输入框", height=50, font_size=16),
                ]
            ),
            SizedBox(height=30),
            
            # ========== 第七部分：自定义样式的输入框 ==========
            Text(text="7️⃣  自定义样式的输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="自定义内边距和边框圆角", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="自定义样式...",
                padding_x=15,
                padding_y=8,
                border_radius=8,
                font_size=14
            ),
            SizedBox(height=30),
            
            # ========== 第八部分：占位符文本 ==========
            Text(text="8️⃣  占位符文本", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="显示提示信息，输入时自动消失", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="请输入您的姓名...",
                on_change=lambda text: print(f"姓名: {text}")
            ),
            SizedBox(height=15),
            Input(
                placeholder="请输入邮箱地址...",
                on_change=lambda text: print(f"邮箱: {text}")
            ),
            SizedBox(height=30),
            
            # ========== 第九部分：实际应用场景 ==========
            Text(text="9️⃣  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见表单场景中的输入框使用示例", type="info", font_size=12),
            SizedBox(height=15),
            
            # 登录表单
            Text(text="登录表单：", font_size=14, bold=True),
            SizedBox(height=8),
            Column(
                children=[
                    Input(placeholder="用户名/邮箱", on_change=lambda t: None),
                    SizedBox(height=10),
                    Input(placeholder="密码", input_type='password', on_change=lambda t: None),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Button(text="登录", type="primary"),
                            SizedBox(width=10),
                            Button(text="注册", type="default", plain=True),
                        ]
                    )
                ]
            ),
            SizedBox(height=20),
            
            # 搜索框
            Text(text="搜索框：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Input(placeholder="搜索内容...", on_change=lambda t: None),
                    SizedBox(width=10),
                    Button(text="搜索", type="primary"),
                ]
            ),
            SizedBox(height=20),
            
            # 备注输入
            Text(text="备注输入：", font_size=14, bold=True),
            SizedBox(height=8),
            Input(
                placeholder="请输入备注信息...",
                input_type='textarea',
                height=80,
                on_change=lambda t: None
            ),
            
            SizedBox(height=30),
            Divider(),
            SizedBox(height=10),
            Text(text="💡 提示：尝试在不同输入框中输入文本，体验各种交互效果", type="info", font_size=12),
            Text(text="• 支持鼠标拖拽选择文本", type="info", font_size=12),
            Text(text="• 支持键盘快捷键（Ctrl+A全选，Ctrl+C复制等）", type="info", font_size=12),
            Text(text="• 支持中文输入法", type="info", font_size=12),
            Text(text="• 支持光标闪烁和精确定位", type="info", font_size=12),
        ],
        spacing=10
    )
    
    # 创建窗口
    window = Window(
        title="Input 输入框组件完整演示",
        width=800,
        height=1200,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Input 输入框组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础文本输入 - 默认单行文本输入")
    print("  2. 密码输入 - 隐藏输入内容")
    print("  3. 多行文本输入 - 支持换行的文本区域")
    print("  4. 带长度限制的输入 - 限制最大字符数")
    print("  5. 只读输入框 - 不可编辑的显示框")
    print("  6. 不同尺寸的输入框 - 高度可调")
    print("  7. 自定义样式的输入框 - 自定义内边距和圆角")
    print("  8. 占位符文本 - 提示信息")
    print("  9. 实际应用场景 - 登录表单、搜索框等")
    print()
    print("交互说明：")
    print("  - 点击输入框获得焦点并输入文本")
    print("  - 鼠标拖拽选择文本")
    print("  - 键盘快捷键操作（Ctrl+A全选等）")
    print("  - 观察不同输入类型的视觉效果")
    print()
    print("=" * 70)
    print()
    
    window = create_demo_window()
    window.run()