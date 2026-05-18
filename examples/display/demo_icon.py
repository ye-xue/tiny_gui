#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Icon 图标组件完整功能演示
展示文本图标、SVG 路径图标、多路径组合等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Icon, SizedBox, Divider, ListView


def create_demo_window():
    content = Column(
        children=[
            Text(text="Icon 图标组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="支持文本图标（emoji）和 SVG 路径图标（多路径 + 丰富命令）", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  文本图标（emoji / unicode）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="直接使用 emoji 字符作为图标，支持任意颜色和尺寸", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(text="🏠", size=32, color="#1890ff"),
                    SizedBox(width=12),
                    Icon(text="📅", size=32, color="#ff4d4f"),
                    SizedBox(width=12),
                    Icon(text="⚙", size=32, color="#52c41a"),
                    SizedBox(width=12),
                    Icon(text="⭐", size=32, color="#faad14"),
                    SizedBox(width=12),
                    Icon(text="🔍", size=32, color="#1890ff"),
                    SizedBox(width=12),
                    Icon(text="📧", size=32, color="#722ed1"),
                    SizedBox(width=12),
                    Icon(text="📁", size=32, color="#13c2c2"),
                    SizedBox(width=12),
                    Icon(text="❤", size=32, color="#ff4d4f"),
                ],
                spacing=8,
            ),
            SizedBox(height=30),

            Text(text="2  基础 SVG 路径（直线 / 贝塞尔曲线）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="M/L 命令绘制直线折线，C/S/Q/T 命令绘制贝塞尔曲线", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(
                        path="M12 2L2 22h20L12 2z",
                        size=32,
                        color="#1890ff",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M4 6h16M4 12h16M4 18h16",
                        size=32,
                        color="#ff4d4f",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M6 2v20M18 2v20M2 6h20M2 18h20",
                        size=32,
                        color="#1890ff",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2 M9 5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v0a2 2 0 0 1-2 2h-2a2 2 0 0 1-2-2z",
                        size=32,
                        color="#722ed1",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M20 6L9 17l-5-5",
                        size=32,
                        color="#52c41a",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M18 6L6 18M6 6l12 12",
                        size=32,
                        color="#ff4d4f",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Icon(
                        path="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5",
                        size=32,
                        color="#13c2c2",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=30),

            Text(text="3  弧线命令 (A/a)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="A rx ry x-axis-rotation large-arc-flag sweep-flag x y  画椭圆弧",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(
                        path="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z",
                        size=40,
                        color="#1890ff",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M12 2a10 10 0 1 1 10 10A10 10 0 0 1 12 2z",
                        size=40,
                        color="#52c41a",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M12 16a4 4 0 1 0 4 4 4 4 0 0 0-4-4zm0 4a1 1 0 0 1 1 1 1 1 0 0 1-2 0 1 1 0 0 1 1-1z M10 8a2 2 0 0 1 4 0H10z",
                        size=40,
                        color="#faad14",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
                        size=40,
                        color="#52c41a",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z",
                        size=40,
                        color="#ff4d4f",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=30),

            Text(text="4  多路径组合图标", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="一条 Icon 可由多条 path 字符串组合而成，每条各自独立解析填充",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(
                        path=[
                            "M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z",
                            "M12 6a1 1 0 0 0-1 1v6a1 1 0 0 0 2 0V7a1 1 0 0 0-1-1z",
                            "M12 17a1.25 1.25 0 1 0 1.25 1.25A1.25 1.25 0 0 0 12 17z",
                        ],
                        size=36,
                        color="#1890ff",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path=[
                            "M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z",
                        ],
                        size=36,
                        color="#ff4d4f",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path=[
                            "M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        ],
                        size=36,
                        color="#faad14",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path=[
                            "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z",
                        ],
                        size=36,
                        color="#13c2c2",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path=[
                            "M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58a.49.49 0 0 0 .12-.61l-1.92-3.32a.488.488 0 0 0-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94L14.4 2.81a.484.484 0 0 0-.41-.38h-3.84c-.17 0-.32.09-.41.21l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96a.488.488 0 0 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.07.62-.07.94s.02.64.07.94l-2.03 1.58a.49.49 0 0 0-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.16.19.27.36.27h3.84c.17 0 .32-.11.37-.26l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96a.488.488 0 0 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z",
                            "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z",
                        ],
                        size=36,
                        color="#666",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=30),

            Text(text="5  不同尺寸与颜色", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="size 控制整体大小，color 控制填充色", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(text="🏠", size=16, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=20, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=24, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=28, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=32, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=36, color="#1890ff"),
                    SizedBox(width=8),
                    Icon(text="🏠", size=40, color="#1890ff"),
                ],
                spacing=8,
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=24,
                        color="#ff4d4f",
                    ),
                    SizedBox(width=8),
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=24,
                        color="#faad14",
                    ),
                    SizedBox(width=8),
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=24,
                        color="#52c41a",
                    ),
                    SizedBox(width=8),
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=24,
                        color="#1890ff",
                    ),
                    SizedBox(width=8),
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=24,
                        color="#722ed1",
                    ),
                ],
                spacing=8,
            ),
            SizedBox(height=30),

            Text(text="6  自定义 viewBox 尺寸（自动缩放）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="view_box_size 指定 SVG 坐标空间大小，图标自动缩放：scale = target_size / view_box_size",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Icon(
                        path="M128 64l384 192-384 192z",
                        size=36,
                        view_box_size=512,
                        color="#1890ff",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M432 128L256 304 176 224l-48 48 128 128 224-224z",
                        size=36,
                        view_box_size=512,
                        color="#52c41a",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M256 48C141.31 48 48 141.31 48 256s93.31 208 208 208 208-93.31 208-208S370.69 48 256 48zm-32 320h64v-64h-64v64zm0-96h64V128h-64v144z",
                        size=36,
                        view_box_size=512,
                        color="#faad14",
                    ),
                    SizedBox(width=12),
                    Icon(
                        path="M464 256A208 208 0 1 0 48 256a208 208 0 1 0 416 0zM0 256a256 256 0 1 1 512 0A256 256 0 1 1 0 256zm256-96a96 96 0 1 1 0 192 96 96 0 1 1 0-192zm0 64a32 32 0 1 0 0 64 32 32 0 1 0 0-64z",
                        size=36,
                        view_box_size=512,
                        color="#ff4d4f",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=8),
            Text(
                text="同一图标在默认 viewBox=24 与自定义 viewBox=512 下的对比（target size 相同）：",
                type="info",
                font_size=12,
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Icon(
                        path="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z",
                        size=40,
                        color="#1890ff",
                    ),
                    SizedBox(width=16),
                    Icon(
                        path=[
                            "M256 32l66.19 134.11L469.36 192l-106.68 104.02L387.86 448 256 378.68 124.14 448l25.18-151.98L42.64 192l147.17-25.89L256 32z",
                            "M168.14 316.02L256 269.84l87.86 46.18-16.79-100.64 71.06-69.35-98.17-14.27L256 48l-43.96 88.77-98.17 14.27 71.06 69.35L168.14 316.02z",
                        ],
                        size=40,
                        view_box_size=512,
                        color="#faad14",
                    ),
                ],
                spacing=12,
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Icon 图标组件完整演示",
        width=820,
        height=1180,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Icon 图标组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 文本图标（emoji / unicode 字符）")
    print("  2. 基础 SVG 路径（直线 / 贝塞尔曲线）")
    print("  3. 弧线命令 (A/a)")
    print("  4. 多路径组合图标")
    print("  5. 不同尺寸与颜色")
    print("  6. 自定义 viewBox 尺寸（自动缩放）")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()