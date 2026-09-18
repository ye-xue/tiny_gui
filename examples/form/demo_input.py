#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Input 输入框组件完整功能演示
展示所有输入类型、样式和交互效果
"""


# 添加src目录到路径

from tiny_gui.core import create_computed, create_signal
from tiny_gui.ui import Button, Column, ComponentSize, Divider, Input, ListView, Row, SizedBox, Text, Window


def create_demo_window():
    """创建完整的输入框演示窗口"""

    reactive_text, set_reactive_text = create_signal("")
    password_text, set_password_text = create_signal("")
    textarea_text, set_textarea_text = create_signal("")
    submit_text, set_submit_text = create_signal("")
    clearable_text, set_clearable_text = create_signal("ddd")

    reactive_display = create_computed(lambda: f"当前值: {reactive_text()}")
    password_display = create_computed(lambda: f"密码长度: {len(password_text())}")
    textarea_display = create_computed(lambda: f"字符数: {len(textarea_text())}")
    submit_display, set_submit_display = create_signal("")
    clearable_display = create_computed(lambda: f"当前值: {clearable_text()}")

    content = Column(
        children=[
            Text(text="Input 输入框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示所有输入类型、样式和交互效果", type="info", font_size=14),
            SizedBox(height=30),
            # ========== 1. 基础文本输入 ==========
            Text(text="1 基础文本输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="默认的单行文本输入框", type="info", font_size=12),
            SizedBox(height=15),
            Input(text=reactive_text, placeholder="请输入文本内容...", on_change=lambda text: set_reactive_text(text)),
            SizedBox(height=10),
            Text(text=reactive_display, type="success", font_size=12),
            SizedBox(height=30),
            # ========== 2. 密码输入（带显隐切换） ==========
            Text(text="2 密码输入（显隐切换）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="密码默认隐藏，点击右侧眼睛图标切换显隐", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=password_text,
                placeholder="请输入密码...",
                input_type="password",
                password_toggle=True,
                on_change=set_password_text,
            ),
            SizedBox(height=10),
            Text(text=password_display, type="warning", font_size=12),
            SizedBox(height=30),
            # ========== 3. 密码输入（默认显示） ==========
            Text(text="3 密码输入（默认显示）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="show_password=True 默认显示密码内容", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text="123456",
                input_type="password",
                password_toggle=True,
                show_password=True,
                on_change=lambda text: print(f"密码变化: {text}"),
            ),
            SizedBox(height=30),
            # ========== 4. 带清除按钮的输入 ==========
            Text(text="4 带清除按钮的输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="输入文本后右侧出现 X 按钮，点击可清除内容", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=clearable_text,
                placeholder="输入内容后会出现清除按钮...",
                clearable=True,
                on_change=lambda text: print(f"内容变化: {text}"),
            ),
            SizedBox(height=10),
            Text(text=clearable_display, type="info", font_size=12),
            SizedBox(height=30),
            # ========== 5. 带清除按钮的密码 ==========
            Text(text="5 密码 + 清除 + 显隐切换", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="同时启用清除按钮和密码显隐切换", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="密码...",
                input_type="password",
                clearable=True,
                password_toggle=True,
                on_change=lambda text: print(f"密码变化: {'*' * len(text)}"),
            ),
            SizedBox(height=30),
            # ========== 6. Enter 提交 ==========
            Text(text="6 Enter 提交回调", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="输入内容后按 Enter 触发 on_submit 回调", type="info", font_size=12),
            SizedBox(height=15),
            Input(placeholder="输入后按 Enter 提交...", on_submit=lambda text: set_submit_display(f"已提交: {text}")),
            SizedBox(height=10),
            Text(text=submit_display, type="success", font_size=12),
            SizedBox(height=30),
            # ========== 7. 多行文本输入 ==========
            Text(text="7 多行文本输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="支持多行输入的文本区域", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text=textarea_text,
                placeholder="请输入多行文本...\n支持换行输入",
                input_type="textarea",
                on_change=lambda text: print(f"多行文本变化: {text[:50]}..."),
            ),
            SizedBox(height=10),
            Text(text=textarea_display, type="info", font_size=12),
            SizedBox(height=30),
            # ========== 8. 多行文本自动换行 ==========
            Text(text="8 多行文本自动换行", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="单行内容超出宽度时自动换行显示，支持滚动", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text="这是一段非常非常长的文本用来测试自动换行功能，当文本内容超出输入框宽度时会自动折行显示。你可以继续输入更多内容来观察换行效果。",
                input_type="textarea",
                on_change=lambda text: print(f"换行文本变化, 长度: {len(text)}"),
            ),
            SizedBox(height=30),
            # ========== 9. 带长度限制的输入 ==========
            Text(text="9 带长度限制的输入", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="限制最大输入长度为20个字符", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="最多输入20个字符...",
                max_length=20,
                on_change=lambda text: print(f"受限文本: {text} (长度: {len(text)})"),
            ),
            SizedBox(height=30),
            # ========== 10. 只读输入框 ==========
            Text(text="10 只读输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="不可编辑的输入框，用于显示信息", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                text="这是只读文本，无法编辑",
                readonly=True,
            ),
            SizedBox(height=30),
            # ========== 11. 最大行数限制（仅限制显示行数） ==========
            Text(text="11 最大显示行数 (max_lines=3)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="输入框最大显示3行，超出内容可滚动查看", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="可以输入任意多行...\n最多同时显示3行",
                input_type="textarea",
                max_lines=3,
                on_change=lambda text: print(f"行数受限文本: {len(text)}字符, {text.count(chr(10)) + 1}行"),
            ),
            SizedBox(height=30),
            # ========== 12. 最小显示行数限制 ==========
            Text(text="12 最小显示行数 (min_lines=2)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="输入框至少显示2行高度，即使没有内容", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="至少2行高度...",
                input_type="textarea",
                min_lines=2,
                max_lines=5,
                on_change=lambda text: print(f"min_lines文本: {len(text)}字符"),
            ),
            SizedBox(height=30),
            # ========== 13. 可拖动调整高度 ==========
            Text(text="13 可拖动调整高度 (resizable)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="拖动右下角把手可调整输入框高度", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="拖动右下角调整高度...\n可以输入多行内容",
                input_type="textarea",
                min_lines=2,
                resizable=True,
                on_change=lambda text: print(f"resizable文本: {len(text)}字符"),
            ),
            SizedBox(height=30),
            # ========== 14. 不同尺寸的输入框 ==========
            Text(text="14 不同尺寸的输入框（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（height/font_size/padding_x）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Column(
                children=[
                    Input(placeholder="Small 尺寸输入框", size="small"),
                    SizedBox(height=10),
                    Input(placeholder="Default 尺寸输入框"),
                    SizedBox(height=10),
                    Input(placeholder="Large 尺寸输入框", size=ComponentSize.LARGE),
                    SizedBox(height=10),
                    # 具体值优先于 size 档位（§17）：档位 large 的高度 + 覆盖字号
                    Input(placeholder="Large + 自定义字号 18", size="large", font_size=18),
                ]
            ),
            SizedBox(height=30),
            # ========== 15. 自定义样式的输入框 ==========
            Text(text="15 自定义样式的输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="自定义内边距和边框圆角", type="info", font_size=12),
            SizedBox(height=15),
            Input(placeholder="自定义样式...", padding_x=15, padding_y=8, border_radius=8, font_size=14),
            SizedBox(height=30),
            # ========== 16. 禁用状态 ==========
            Text(text="16 禁用输入框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="enabled=False 禁用输入框，无法编辑、灰底显示", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Input(
                        text="这是禁用的输入框，无法编辑",
                        enabled=False,
                    ),
                    SizedBox(height=10),
                    Input(
                        placeholder="禁用的密码输入框...",
                        input_type="password",
                        enabled=False,
                    ),
                    SizedBox(height=10),
                    Input(
                        text="禁用的多行文本框\n第二行内容",
                        input_type="textarea",
                        enabled=False,
                    ),
                ]
            ),
            SizedBox(height=30),
            # ========== 17. 实际应用场景 ==========
            Text(text="17 实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见表单场景中的输入框使用示例", type="info", font_size=12),
            SizedBox(height=15),
            Text(text="登录表单：", font_size=14, bold=True),
            SizedBox(height=8),
            Column(
                children=[
                    Input(placeholder="用户名/邮箱", clearable=True),
                    SizedBox(height=10),
                    Input(placeholder="密码", input_type="password", password_toggle=True),
                    SizedBox(height=15),
                    Row(
                        children=[
                            Button(text="登录", type="primary"),
                            SizedBox(width=10),
                            Button(text="注册", type="default", plain=True),
                        ]
                    ),
                ]
            ),
            SizedBox(height=20),
            Text(text="搜索框：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Input(placeholder="搜索内容...", clearable=True, on_submit=lambda t: print(f"搜索: {t}")),
                    SizedBox(width=10),
                    Button(text="搜索", type="primary"),
                ]
            ),
            SizedBox(height=20),
            Text(text="备注输入：", font_size=14, bold=True),
            SizedBox(height=8),
            Input(
                placeholder="请输入备注信息...",
                input_type="textarea",
            ),
            SizedBox(height=30),
            # ========== 18. 编辑增强：撤销重做 / 按词移动 ==========
            Text(text="18 编辑增强（撤销重做 / 按词移动）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="Ctrl+Z 撤销、Ctrl+Y 重做；Ctrl+←/→ 按词移动，Ctrl+Shift+←/→ 按词选择；Home/End 行首行尾",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Input(text="尝试输入后用 Ctrl+Z 撤销", on_change=lambda t: print(f"编辑: {t}")),
            SizedBox(height=30),
            # ========== 19. 字数统计 + 清空回调 ==========
            Text(text="19 字数统计 + 清空回调 (show_word_limit / on_clear)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="右侧显示当前字数/上限；点击清除按钮触发 on_clear", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="最多输入 20 个字符...",
                max_length=20,
                show_word_limit=True,
                clearable=True,
                on_clear=lambda: print("已清空输入框"),
            ),
            SizedBox(height=30),
            # ========== 20. 自动高度多行输入 ==========
            Text(text="20 自动高度 (autosize)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="textarea 高度随内容自动增长，受 min_lines/max_lines 约束", type="info", font_size=12),
            SizedBox(height=15),
            Input(
                placeholder="输入多行内容，高度会自动增长...",
                input_type="textarea",
                autosize=True,
                min_lines=2,
                max_lines=6,
            ),
            SizedBox(height=30),
            # ========== 21. 前缀 / 后缀组件 ==========
            Text(text="21 前缀 / 后缀组件 (prefix / suffix)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="prefix/suffix 可放置任意组件，可参与命中测试", type="info", font_size=12),
            SizedBox(height=15),
            Column(
                children=[
                    Input(text="100", prefix=Text("¥"), suffix=Text("元")),
                    SizedBox(height=10),
                    Input(placeholder="网站域名", prefix=Text("https://"), suffix=Text(".com")),
                ]
            ),
            SizedBox(height=30),
            Divider(),
            SizedBox(height=10),
            Text(text="提示：尝试在不同输入框中输入文本，体验各种交互效果", type="info", font_size=12),
            Text(text="- 鼠标拖拽选择文本", type="info", font_size=12),
            Text(text="- 键盘快捷键（Ctrl+A全选，Ctrl+C复制等）", type="info", font_size=12),
            Text(text="- 中文输入法", type="info", font_size=12),
            Text(text="- 密码显隐切换、清除按钮、Enter提交", type="info", font_size=12),
            Text(text="- 只读模式、禁用状态", type="info", font_size=12),
            Text(text="- 多行文本自动换行、鼠标滚轮滚动", type="info", font_size=12),
        ],
        spacing=10,
    )

    window = Window(
        title="Input 输入框组件完整演示",
        width=800,
        height=1350,
        children=[
            ListView(padding=20, child=content),
        ],
    )

    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Input 输入框组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础文本输入 - 默认单行文本输入")
    print("  2. 密码输入（显隐切换）- 点击眼睛图标切换显示")
    print("  3. 密码输入（默认显示）- show_password=True")
    print("  4. 带清除按钮的输入 - 输入后出现 X 按钮")
    print("  5. 密码 + 清除 + 显隐切换 - 组合使用")
    print("  6. Enter 提交回调 - 按 Enter 触发 on_submit")
    print("  7. 多行文本输入 - 支持换行的文本区域")
    print("  8. 多行文本自动换行 - 超长内容自动折行")
    print("  9. 带长度限制的输入 - 限制最大字符数")
    print("  10. 只读输入框 - 不可编辑的显示框")
    print("  11. 最大显示行数 - max_lines 限制")
    print("  12. 最小显示行数 - min_lines 设置")
    print("  13. 可拖动调整高度 - resizable")
    print("  14. 不同尺寸的输入框 - 高度可调")
    print("  15. 自定义样式的输入框 - 自定义内边距和圆角")
    print("  16. 禁用输入框 - enabled=False 无法编辑")
    print("  17. 实际应用场景 - 登录表单、搜索框等")
    print()
    print("交互说明：")
    print("  - 点击输入框获得焦点并输入文本")
    print("  - 鼠标拖拽选择文本")
    print("  - 鼠标滚轮滚动多行文本")
    print("  - 键盘快捷键操作（Ctrl+A全选等）")
    print("  - 密码显隐切换、清除按钮、Enter提交")
    print("  - 只读模式、禁用状态（enabled=False）")
    print("  - 观察不同输入类型的视觉效果")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
