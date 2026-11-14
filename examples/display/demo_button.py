#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Button 组件完整功能演示
展示所有按钮类型、样式和交互效果
"""


# 添加src目录到路径

from tiny_gui.ui import Button, ComponentSize, Container, HBox, ListView, SizedBox, Text, VBox, Window
from tiny_gui.ui.display.icons import Download, Search


def create_demo_window():
    """创建完整的按钮演示窗口"""

    # 构建UI
    content = VBox(
        children=[
            # ========== 标题 ==========
            Text(text="🎨 Button 组件完整演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="展示所有按钮类型、样式和交互效果", color="info", font_size=14),
            SizedBox(height=30),
            # ========== 第一部分：基础按钮类型 ==========
            Text(text="1  基础按钮类型", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="六种预设类型，适用于不同场景", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(text="Default", type="default"),
                    SizedBox(width=10),
                    Button(text="Primary", type="primary"),
                    SizedBox(width=10),
                    Button(color='success', variant='solid', text="Success"),
                    SizedBox(width=10),
                    Button(color='warning', variant='solid', text="Warning"),
                    SizedBox(width=10),
                    Button(color='danger', variant='solid', text="Error"),
                    SizedBox(width=10),
                    Button(color='info', variant='solid', text="Info"),
                ],
                spacing=10,
            ),
            SizedBox(height=30),
            # ========== 第二部分：按钮尺寸（size 参数） ==========
            Text(text="2️⃣  按钮尺寸（size 参数）", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="size 三档尺寸由主题 token 驱动（height/font_size/padding_x）；具体值优先于 size", color="info", font_size=12),
            SizedBox(height=15),
            Text(text="三种标准尺寸：", font_size=14, strong=True),
            SizedBox(height=5),
            Text(text="Small: height=24, font_size=12, padding_x=8", color="info", font_size=12),
            Text(text="Default: height=32, font_size=14, padding_x=12", color="info", font_size=12),
            Text(text="Large: height=40, font_size=16, padding_x=16", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                spacing=10,
                children=[
                    Button(text="Small", type="primary", size="small"),
                    Button(text="Default", type="primary"),
                    Button(text="Large", type="primary", size=ComponentSize.LARGE),
                    # 具体值优先于 size 档位（§17）：档位 large 的字号/内边距 + 覆盖高度 48
                    Button(text="Large + height=48", type="primary", size="large", height=48),
                ],
            ),
            SizedBox(height=10),
            Text(text="不同尺寸与类型的对比：", font_size=14, strong=True),
            SizedBox(height=5),
            HBox(
                spacing=5,
                children=[
                    Button(text="S", size="small"),
                    Button(text="S", type="primary", size="small"),
                    Button(color='success', variant='solid', text="S", size="small"),
                    Button(color='danger', variant='solid', text="S", size="small"),
                    SizedBox(width=10),
                    Button(text="M"),
                    Button(text="M", type="primary"),
                    Button(color='success', variant='solid', text="M"),
                    Button(color='danger', variant='solid', text="M"),
                    SizedBox(width=10),
                    Button(text="L", size="large"),
                    Button(text="L", type="primary", size="large"),
                    Button(color='success', variant='solid', text="L", size="large"),
                    Button(color='danger', variant='solid', text="L", size="large"),
                ],
            ),
            SizedBox(height=30),
            # ========== 第三部分：朴素按钮 ==========
            Text(text="3️⃣  朴素按钮（plain）", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="浅色背景，悬停时显示正常背景色，适合次要操作", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(type='default', variant='filled', text="Default"),
                    SizedBox(width=10),
                    Button(type='primary', variant='filled', text="Primary"),
                    SizedBox(width=10),
                    Button(color='success', variant='filled', text="Success"),
                    SizedBox(width=10),
                    Button(color='warning', variant='filled', text="Warning"),
                    SizedBox(width=10),
                    Button(color='danger', variant='filled', text="Error"),
                    SizedBox(width=10),
                    Button(color='info', variant='filled', text="Info"),
                ]
            ),
            SizedBox(height=30),
            # ========== 第四部分：文本按钮 ==========
            Text(text="4️⃣  文本按钮（only_text）", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="无边框无背景，悬停时仅文字变色，最轻量级", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(type='default', variant='text', text="Default"),
                    SizedBox(width=10),
                    Button(type='primary', variant='text', text="Primary"),
                    SizedBox(width=10),
                    Button(color='success', variant='text', text="Success"),
                    SizedBox(width=10),
                    Button(color='warning', variant='text', text="Warning"),
                    SizedBox(width=10),
                    Button(color='danger', variant='text', text="Error"),
                    SizedBox(width=10),
                    Button(color='info', variant='text', text="Info"),
                ]
            ),
            SizedBox(height=30),
            # ========== 第五部分：圆形按钮 ==========
            Text(text="5️⃣  圆形按钮（round）", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="两边为半圆形，视觉更柔和友好", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(type='default', shape='round', text="Default"),
                    SizedBox(width=10),
                    Button(type='primary', shape='round', text="Primary"),
                    SizedBox(width=10),
                    Button(color='success', variant='solid', shape='round', text="Success"),
                    SizedBox(width=10),
                    Button(color='warning', variant='solid', shape='round', text="Warning"),
                    SizedBox(width=10),
                    Button(color='danger', variant='solid', shape='round', text="Error"),
                    SizedBox(width=10),
                    Button(color='info', variant='solid', shape='round', text="Info"),
                ]
            ),
            SizedBox(height=30),
            # ========== 第六部分：禁用状态 ==========
            Text(text="6️⃣  禁用状态", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="按钮不可用时的视觉反馈", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(text="普通禁用", type="primary", disabled=True),
                    SizedBox(width=10),
                    Button(type='primary', variant='filled', text="朴素禁用", disabled=True),
                    SizedBox(width=10),
                    Button(type='primary', variant='text', text="文本禁用", disabled=True),
                    SizedBox(width=10),
                    Button(type='primary', shape='round', text="圆形禁用", disabled=True),
                ]
            ),
            SizedBox(height=30),
            # ========== 第七部分：组合使用 ==========
            Text(text="7️⃣  组合使用", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="多个参数可以组合使用，创造丰富的视觉效果", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(type='primary', variant='filled', shape='round', text="朴素+圆形"),
                    SizedBox(width=10),
                    Button(type='primary', variant='text', shape='round', text="文本+圆形"),
                    SizedBox(width=10),
                    Button(color='success', variant='filled', text="小尺寸+朴素", size="small"),
                    SizedBox(width=10),
                    Button(color='danger', variant='solid', shape='round', text="大尺寸+圆形", size="large"),
                ]
            ),
            SizedBox(height=30),
            # ========== 第八部分：实际应用场景 ==========
            Text(text="8️⃣  实际应用场景", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="常见 UI 场景中的按钮使用示例", color="info", font_size=12),
            SizedBox(height=15),
            # 对话框底部按钮
            Text(text="对话框操作：", font_size=14, strong=True),
            SizedBox(height=8),
            HBox(
                children=[
                    Button(type='default', variant='filled', text="取消"),
                    SizedBox(width=10),
                    Button(text="确认", type="primary"),
                ]
            ),
            SizedBox(height=15),
            # 工具栏
            Text(text="工具栏：", font_size=14, strong=True),
            SizedBox(height=8),
            HBox(
                children=[
                    Button(type='primary', variant='text', text="保存"),
                    SizedBox(width=5),
                    Button(type='primary', variant='text', text="编辑"),
                    SizedBox(width=5),
                    Button(color='danger', variant='text', text="删除"),
                    SizedBox(width=5),
                    Button(color='info', variant='text', text="分享"),
                ]
            ),
            SizedBox(height=15),
            # 表单操作
            Text(text="表单操作：", font_size=14, strong=True),
            SizedBox(height=8),
            HBox(
                children=[
                    Button(type='default', variant='filled', shape='round', text="重置"),
                    SizedBox(width=10),
                    Button(type='primary', shape='round', text="提交"),
                ]
            ),
            SizedBox(height=15),
            # 危险操作
            Text(text="危险操作：", font_size=14, strong=True),
            SizedBox(height=8),
            HBox(
                children=[
                    Button(type='default', variant='filled', text="取消"),
                    SizedBox(width=10),
                    Button(color='danger', variant='solid', text="删除"),
                ]
            ),
            SizedBox(height=30),
            # ========== 9. 图标 / 块级 / 链接 ==========
            Text(text="9  图标 / 块级 / 链接按钮", font_size=18, strong=True),
            SizedBox(height=10),
            Text(text="icon 插槽、block 撑满宽度、href 链接按钮（点击用默认浏览器打开）", color="info", font_size=12),
            SizedBox(height=15),
            HBox(
                children=[
                    Button(text="搜索", icon=Search(size=14), type="primary"),
                    SizedBox(width=10),
                    Button(text="下载", icon=Download(size=14), variant="filled"),
                    SizedBox(width=10),
                    Button(text="访问官网", href="https://example.com"),
                ]
            ),
            SizedBox(height=10),
            Container(width=420, child=Button(text="块级按钮（block=True）", block=True, type="primary")),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    # 创建窗口
    window = Window(
        title="Button 组件完整演示",
        width=1000,
        height=1200,
        children=[
            ListView(padding=20, child=content),
        ],
    )

    return window


if __name__ == "__main__":
    print("=" * 70)
    print("-> Button 组件完整演示")
    print("=" * 70)
    print()
    print(" 演示内容：")
    print("  1. 基础按钮类型 - 6种预设类型")
    print("  2. 按钮尺寸 - size 档位（small / default / large），具体值优先于 size")
    print("  3. 朴素按钮（plain） - 浅色背景，适合次要操作")
    print("  4. 文本按钮（only_text） - 无边框无背景，最轻量")
    print("  5. 圆形按钮（round） - 两边半圆，视觉柔和")
    print("  6. 禁用状态 - 不可用时的视觉反馈")
    print("  7. 组合使用 - 多参数组合创造丰富效果")
    print("  8. 实际应用场景 - 对话框、工具栏、表单等")
    print("  9. 图标 / 块级 / 链接按钮 - icon / block / href")
    print()
    print("-> 交互说明：")
    print("  * 鼠标悬停：查看悬停效果")
    print("  * 鼠标按下：查看按下效果")
    print("  * 观察对比：不同样式的视觉差异")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
