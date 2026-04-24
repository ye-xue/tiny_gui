#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Text 组件完整功能演示
展示所有文本类型、尺寸和交互效果
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.theme.tokens import ComponentType, ComponentSize
from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox, Divider, ListView


def create_demo_window():
    """创建完整的文本演示窗口"""

    # 构建UI
    content = Column(
        children=[
            # ========== 标题 ==========
            Text(text="📝 Text 组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示所有文本类型、尺寸和交互效果", type=ComponentType.INFO,
                 size=ComponentSize.DEFAULT),
            SizedBox(height=30),

            # ========== 第一部分：基础文本类型 ==========
            Text(text="1️⃣  基础文本类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="六种预设类型，使用不同颜色表达语义", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Default - 默认文本样式", type=ComponentType.DEFAULT),
                    SizedBox(height=8),
                    Text(text="Primary - 主要信息文本", type=ComponentType.PRIMARY),
                    SizedBox(height=8),
                    Text(text="Success - 成功状态文本", type=ComponentType.SUCCESS),
                    SizedBox(height=8),
                    Text(text="Warning - 警告提示文本", type=ComponentType.WARNING),
                    SizedBox(height=8),
                    Text(text="Danger - 危险错误文本", type=ComponentType.DANGER),
                    SizedBox(height=8),
                    Text(text="Info - 信息说明文本", type=ComponentType.INFO),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            # ========== 第二部分：文本尺寸 ==========
            Text(text="2️⃣  文本尺寸（size）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="三种标准尺寸，基于设计令牌自动配置字体大小",
                 type=ComponentType.INFO, size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="Small Size - 小号文本 (12px)",
                         size=ComponentSize.SMALL),
                    SizedBox(height=8),
                    Text(text="Default Size - 默认文本 (14px)",
                         size=ComponentSize.DEFAULT),
                    SizedBox(height=8),
                    Text(text="Large Size - 大号文本 (16px)",
                         size=ComponentSize.LARGE),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            # ========== 第三部分：粗体文本 ==========
            Text(text="3️⃣  粗体文本", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 bold 参数控制文本粗细", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="普通文本 (Regular)", bold=False),
                    SizedBox(height=8),
                    Text(text="粗体文本 (Bold)", bold=True),
                    SizedBox(height=8),
                    Text(text="主要粗体文本", type=ComponentType.PRIMARY, bold=True),
                    SizedBox(height=8),
                    Text(text="危险粗体文本", type=ComponentType.DANGER, bold=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            # ========== 第四部分：组合使用 ==========
            Text(text="4️⃣  类型与尺寸组合", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="可以同时指定 type 和 size 参数",
                 type=ComponentType.INFO, size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="小号主要文本", type=ComponentType.PRIMARY,
                         size=ComponentSize.SMALL),
                    SizedBox(height=8),
                    Text(text="默认成功文本", type=ComponentType.SUCCESS,
                         size=ComponentSize.DEFAULT),
                    SizedBox(height=8),
                    Text(text="大号警告文本", type=ComponentType.WARNING,
                         size=ComponentSize.LARGE, bold=True),
                    SizedBox(height=8),
                    Text(text="小号危险文本", type=ComponentType.DANGER,
                         size=ComponentSize.SMALL, bold=True),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            # ========== 第五部分：实际应用场景 ==========
            Text(text="5️⃣  实际应用场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="在实际界面中的文本使用示例", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    # 表单标签
                    Row(
                        children=[
                            Text(text="用户名:", type=ComponentType.DEFAULT, bold=True),
                            SizedBox(width=10),
                            Text(text="admin", type=ComponentType.PRIMARY),
                        ]
                    ),
                    SizedBox(height=10),

                    # 状态提示
                    Row(
                        children=[
                            Text(text="● ", type=ComponentType.SUCCESS, bold=True),
                            Text(text="系统运行正常", type=ComponentType.SUCCESS),
                        ]
                    ),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Text(text="● ", type=ComponentType.WARNING, bold=True),
                            Text(text="磁盘空间不足", type=ComponentType.WARNING),
                        ]
                    ),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Text(text="● ", type=ComponentType.DANGER, bold=True),
                            Text(text="服务连接失败", type=ComponentType.DANGER),
                        ]
                    ),
                    SizedBox(height=15),

                    # 帮助信息
                    Text(text="💡 提示：点击按钮可以查看更多详情",
                         type=ComponentType.INFO, size=ComponentSize.SMALL),
                    SizedBox(height=10),

                    # 统计信息
                    Row(
                        children=[
                            Text(text="总用户数: ", type=ComponentType.DEFAULT),
                            Text(text="1,234", type=ComponentType.PRIMARY,
                                 bold=True, size=ComponentSize.LARGE),
                        ]
                    ),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Text(text="今日活跃: ", type=ComponentType.DEFAULT),
                            Text(text="567", type=ComponentType.SUCCESS,
                                 bold=True, size=ComponentSize.LARGE),
                        ]
                    ),
                ],
                spacing=5,
            ),
            SizedBox(height=30),

            # ========== 第六部分：长文本与自动换行 ==========
            Text(text="6️⃣  长文本与自动换行", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="测试长文本的自动换行和显示效果", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            
            # 启用自动换行的长文本
            Text(
                text="这是一段较长的文本内容，用于测试Text组件在处理长文本时的表现。Text组件支持自动测量文本尺寸，并根据父容器的约束进行布局。您可以选择这段文本来测试复制功能（右键点击选中文本）。",
                type=ComponentType.DEFAULT,
                max_width=800,  # ✅ 设置最大宽度以触发换行
                wrap=True,      # ✅ 启用自动换行
                selectable=True
            ),
            SizedBox(height=20),
            
            # 不换行的长文本（对比）
            Text(text="以下是不换行的效果（wrap=False）：", type=ComponentType.INFO, size=ComponentSize.SMALL, bold=True),
            SizedBox(height=10),
            Text(
                text="这是一段较长的文本内容，用于测试Text组件在不换行模式下的表现。Text组件会保持单行显示。",
                type=ComponentType.WARNING,
                max_width=800,
                wrap=False,     # ✅ 禁用自动换行
                selectable=True
            ),
            SizedBox(height=30),
            
            # ========== 第七部分：手动换行符支持 ==========
            Text(text="7️⃣  手动换行符（\\n）支持", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 \\n 在文本中插入换行符，支持空行", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            
            # 基本换行
            Text(text="基本换行示例：", type=ComponentType.DEFAULT, bold=True, size=ComponentSize.SMALL),
            SizedBox(height=8),
            Text(
                text="第一行文本\n第二行文本\n第三行文本",
                type=ComponentType.PRIMARY,
                max_width=600,
                wrap=True,
                selectable=True
            ),
            SizedBox(height=15),
            
            # 空行示例
            Text(text="空行示例（连续\\n）：", type=ComponentType.DEFAULT, bold=True, size=ComponentSize.SMALL),
            SizedBox(height=8),
            Text(
                text="第一段\n\n第二段（上面有一个空行）\n\n\n第三段（上面有两个空行）",
                type=ComponentType.SUCCESS,
                max_width=600,
                wrap=True,
                selectable=True
            ),
            SizedBox(height=15),
            
            # 诗歌格式
            Text(text="诗歌格式示例：", type=ComponentType.DEFAULT, bold=True, size=ComponentSize.SMALL),
            SizedBox(height=8),
            Text(
                text="床前明月光，\n疑是地上霜。\n举头望明月，\n低头思故乡。",
                type=ComponentType.INFO,
                max_width=600,
                wrap=True,
                bold=True,
                selectable=True
            ),
            SizedBox(height=30),
            
            # ========== 第八部分：自定义字体大小 ==========
            Text(text="8️⃣  自定义字体大小", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 font_size 参数覆盖默认尺寸", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            Column(
                children=[
                    Text(text="10px 小字体", font_size=10),
                    SizedBox(height=5),
                    Text(text="14px 默认字体", font_size=14),
                    SizedBox(height=5),
                    Text(text="18px 中等字体", font_size=18),
                    SizedBox(height=5),
                    Text(text="24px 大字体", font_size=24, bold=True),
                    SizedBox(height=5),
                    Text(text="32px 超大字体", font_size=32, bold=True, type=ComponentType.PRIMARY),
                ],
                spacing=5,
            ),
            SizedBox(height=30),
            
            # ========== 第九部分：禁用选择 ==========
            Text(text="9️⃣  禁用文本选择", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 selectable=False 禁用选择功能", type=ComponentType.INFO,
                 size=ComponentSize.SMALL),
            SizedBox(height=15),
            Row(
                children=[
                    Text(text="可选择文本", selectable=True, type=ComponentType.SUCCESS),
                    SizedBox(width=30),
                    Text(text="不可选择文本", selectable=False, type=ComponentType.DANGER),
                ]
            ),
            SizedBox(height=30),

            # ========== 底部说明 ==========
            Divider(),
            SizedBox(height=15),
            Text(text="💡 完整功能说明:", type=ComponentType.INFO,
                 bold=True, size=ComponentSize.SMALL),
            SizedBox(height=8),
            Text(text="• 类型：6种预设颜色（default/primary/success/warning/danger/info）", 
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 尺寸：3种标准尺寸（small/default/large）+ 自定义font_size",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 样式：bold参数控制粗体，type参数控制颜色",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 换行：wrap=True启用自动换行，max_width控制换行宽度",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 换行符：使用\\n手动换行，连续\\n创建空行",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 选择：selectable=True启用选择（默认），左键拖拽选择",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 复制：右键点击 或 Ctrl+C 复制选中文本到剪贴板",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            Text(text="• 响应式：支持Signal和Computed数据绑定",
                 type=ComponentType.DEFAULT, size=ComponentSize.SMALL),
            SizedBox(height=15),
        ],
        spacing=10,
    )

    # 创建窗口
    window = Window(
        title="Text 组件完整功能演示",
        width=950,
        height=900,
        child=Padding(
            padding=30,
            child=ListView(
                child=content,
                show_scrollbar=True
            )
        )
    )

    return window


if __name__ == "__main__":
    print("=" * 60)
    print("Text 组件完整功能演示")
    print("=" * 60)
    print()
    print("功能特性：")
    print("  ✓ 6种文本类型（default, primary, success, warning, danger, info）")
    print("  ✓ 3种文本尺寸（small, default, large）")
    print("  ✓ 粗体/常规文本切换")
    print("  ✓ 自定义字体大小（font_size参数）")
    print("  ✓ 自动换行（wrap + max_width）")
    print("  ✓ 手动换行符（\\n）支持")
    print("  ✓ 空行支持（连续\\n）")
    print("  ✓ 文本选择与复制功能")
    print("  ✓ 禁用选择（selectable=False）")
    print("  ✓ 响应式文本支持（Signal/Computed）")
    print("  ✓ 基于设计令牌的统一风格")
    print()
    print("使用说明：")
    print("  • 左键拖拽选择文本（支持多行）")
    print("  • 右键点击 或 Ctrl+C 复制选中文本")
    print("  • 滚动鼠标查看完整内容")
    print("  • 使用\\n在文本中插入换行符")
    print("  • 连续\\n创建空行")
    print("=" * 60)
    print()

    window = create_demo_window()
    window.run()
