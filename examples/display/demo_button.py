#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Button 组件完整功能演示
展示所有按钮类型、样式和交互效果
"""


# 添加src目录到路径

from tiny_gui.ui import Button, Column, ComponentSize, ListView, Row, SizedBox, Text, Window


def create_demo_window():
    """创建完整的按钮演示窗口"""

    # 构建UI
    content = Column(
        children=[
            # ========== 标题 ==========
            Text(text="🎨 Button 组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示所有按钮类型、样式和交互效果", type="info", font_size=14),
            SizedBox(height=30),
            # ========== 第一部分：基础按钮类型 ==========
            Text(text="1  基础按钮类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="六种预设类型，适用于不同场景", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="Default", type="default"),
                    SizedBox(width=10),
                    Button(text="Primary", type="primary"),
                    SizedBox(width=10),
                    Button(text="Success", type="success"),
                    SizedBox(width=10),
                    Button(text="Warning", type="warning"),
                    SizedBox(width=10),
                    Button(text="Danger", type="danger"),
                    SizedBox(width=10),
                    Button(text="Info", type="info"),
                ],
                spacing=10,
            ),
            SizedBox(height=30),
            # ========== 第二部分：按钮尺寸（size 参数） ==========
            Text(text="2️⃣  按钮尺寸（size 参数）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="size 三档尺寸由主题 token 驱动（height/font_size/padding_x）；具体值优先于 size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Text(text="三种标准尺寸：", font_size=14, bold=True),
            SizedBox(height=5),
            Text(text="Small: height=24, font_size=12, padding_x=8", type="info", font_size=12),
            Text(text="Default: height=32, font_size=14, padding_x=12", type="info", font_size=12),
            Text(text="Large: height=40, font_size=16, padding_x=16", type="info", font_size=12),
            SizedBox(height=15),
            Row(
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
            Text(text="不同尺寸与类型的对比：", font_size=14, bold=True),
            SizedBox(height=5),
            Row(
                spacing=5,
                children=[
                    Button(text="S", size="small"),
                    Button(text="S", type="primary", size="small"),
                    Button(text="S", type="success", size="small"),
                    Button(text="S", type="danger", size="small"),
                    SizedBox(width=10),
                    Button(text="M"),
                    Button(text="M", type="primary"),
                    Button(text="M", type="success"),
                    Button(text="M", type="danger"),
                    SizedBox(width=10),
                    Button(text="L", size="large"),
                    Button(text="L", type="primary", size="large"),
                    Button(text="L", type="success", size="large"),
                    Button(text="L", type="danger", size="large"),
                ],
            ),
            SizedBox(height=30),
            # ========== 第三部分：朴素按钮 ==========
            Text(text="3️⃣  朴素按钮（plain）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="浅色背景，悬停时显示正常背景色，适合次要操作", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="Default", type="default", plain=True),
                    SizedBox(width=10),
                    Button(text="Primary", type="primary", plain=True),
                    SizedBox(width=10),
                    Button(text="Success", type="success", plain=True),
                    SizedBox(width=10),
                    Button(text="Warning", type="warning", plain=True),
                    SizedBox(width=10),
                    Button(text="Danger", type="danger", plain=True),
                    SizedBox(width=10),
                    Button(text="Info", type="info", plain=True),
                ]
            ),
            SizedBox(height=30),
            # ========== 第四部分：文本按钮 ==========
            Text(text="4️⃣  文本按钮（only_text）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="无边框无背景，悬停时仅文字变色，最轻量级", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="Default", type="default", only_text=True),
                    SizedBox(width=10),
                    Button(text="Primary", type="primary", only_text=True),
                    SizedBox(width=10),
                    Button(text="Success", type="success", only_text=True),
                    SizedBox(width=10),
                    Button(text="Warning", type="warning", only_text=True),
                    SizedBox(width=10),
                    Button(text="Danger", type="danger", only_text=True),
                    SizedBox(width=10),
                    Button(text="Info", type="info", only_text=True),
                ]
            ),
            SizedBox(height=30),
            # ========== 第五部分：圆形按钮 ==========
            Text(text="5️⃣  圆形按钮（round）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="两边为半圆形，视觉更柔和友好", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="Default", type="default", round=True),
                    SizedBox(width=10),
                    Button(text="Primary", type="primary", round=True),
                    SizedBox(width=10),
                    Button(text="Success", type="success", round=True),
                    SizedBox(width=10),
                    Button(text="Warning", type="warning", round=True),
                    SizedBox(width=10),
                    Button(text="Danger", type="danger", round=True),
                    SizedBox(width=10),
                    Button(text="Info", type="info", round=True),
                ]
            ),
            SizedBox(height=30),
            # ========== 第六部分：禁用状态 ==========
            Text(text="6️⃣  禁用状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="按钮不可用时的视觉反馈", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="普通禁用", type="primary", enabled=False),
                    SizedBox(width=10),
                    Button(text="朴素禁用", type="primary", plain=True, enabled=False),
                    SizedBox(width=10),
                    Button(text="文本禁用", type="primary", only_text=True, enabled=False),
                    SizedBox(width=10),
                    Button(text="圆形禁用", type="primary", round=True, enabled=False),
                ]
            ),
            SizedBox(height=30),
            # ========== 第七部分：组合使用 ==========
            Text(text="7️⃣  组合使用", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="多个参数可以组合使用，创造丰富的视觉效果", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="朴素+圆形", type="primary", plain=True, round=True),
                    SizedBox(width=10),
                    Button(text="文本+圆形", type="primary", only_text=True, round=True),
                    SizedBox(width=10),
                    Button(
                        text="小尺寸+朴素",
                        type="success",
                        size="small",
                        plain=True,
                    ),
                    SizedBox(width=10),
                    Button(
                        text="大尺寸+圆形",
                        type="danger",
                        size="large",
                        round=True,
                    ),
                ]
            ),
            SizedBox(height=30),
            # ========== 第八部分：实际应用场景 ==========
            Text(text="8️⃣  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="常见 UI 场景中的按钮使用示例", type="info", font_size=12),
            SizedBox(height=15),
            # 对话框底部按钮
            Text(text="对话框操作：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="取消", type="default", plain=True),
                    SizedBox(width=10),
                    Button(text="确认", type="primary"),
                ]
            ),
            SizedBox(height=15),
            # 工具栏
            Text(text="工具栏：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="保存", type="primary", only_text=True),
                    SizedBox(width=5),
                    Button(text="编辑", type="primary", only_text=True),
                    SizedBox(width=5),
                    Button(text="删除", type="danger", only_text=True),
                    SizedBox(width=5),
                    Button(text="分享", type="info", only_text=True),
                ]
            ),
            SizedBox(height=15),
            # 表单操作
            Text(text="表单操作：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="重置", type="default", plain=True, round=True),
                    SizedBox(width=10),
                    Button(text="提交", type="primary", round=True),
                ]
            ),
            SizedBox(height=15),
            # 危险操作
            Text(text="危险操作：", font_size=14, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="取消", type="default", plain=True),
                    SizedBox(width=10),
                    Button(text="删除", type="danger"),
                ]
            ),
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
    print("🎨 Button 组件完整演示")
    print("=" * 70)
    print()
    print(" 演示内容：")
    print("  1. 基础按钮类型 - 6种预设类型")
    print(
        "  2. 按钮尺寸 - SizedBox + font_size / padding_x / border_radius",
    )
    print("  3. 朴素按钮（plain） - 浅色背景，适合次要操作")
    print("  4. 文本按钮（only_text） - 无边框无背景，最轻量")
    print("  5. 圆形按钮（round） - 两边半圆，视觉柔和")
    print("  6. 禁用状态 - 不可用时的视觉反馈")
    print("  7. 组合使用 - 多参数组合创造丰富效果")
    print("  8. 实际应用场景 - 对话框、工具栏、表单等")
    print()
    print("🎯 交互说明：")
    print("  • 鼠标悬停：查看悬停效果")
    print("  • 鼠标按下：查看按下效果")
    print("  • 观察对比：不同样式的视觉差异")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
