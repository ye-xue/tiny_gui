#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Tree 树形控件组件完整功能演示
展示基础树、展开折叠、节点选中等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Tree, TreeNode, SizedBox, Divider, ListView


def create_demo_window():
    content = Column(
        children=[
            Text(text="Tree 树形控件组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基础树、展开折叠、节点选中等效果", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础树形结构", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="展示层级结构数据", type="info", font_size=12),
            SizedBox(height=15),
            Tree(
                nodes=[
                    TreeNode(
                        "根节点 1",
                        children=[
                            TreeNode("子节点 1-1"),
                            TreeNode(
                                "子节点 1-2",
                                children=[
                                    TreeNode("子节点 1-2-1"),
                                    TreeNode("子节点 1-2-2"),
                                ],
                            ),
                            TreeNode("子节点 1-3"),
                        ],
                    ),
                    TreeNode(
                        "根节点 2",
                        children=[
                            TreeNode("子节点 2-1"),
                            TreeNode("子节点 2-2"),
                        ],
                    ),
                    TreeNode("根节点 3"),
                ],
            ),
            SizedBox(height=30),
            Text(text="2  带禁用节点的树", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="disabled=True 禁用指定节点", type="info", font_size=12),
            SizedBox(height=15),
            Tree(
                nodes=[
                    TreeNode(
                        "可用节点",
                        children=[
                            TreeNode("子节点 A"),
                            TreeNode("禁用节点", disabled=True),
                            TreeNode("子节点 B"),
                        ],
                    ),
                    TreeNode("另一个可用节点"),
                ],
            ),
            SizedBox(height=30),
            Text(text="3  大数据量树", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="支持虚拟滚动，高效渲染大数据量", type="info", font_size=12),
            SizedBox(height=15),
            Tree(
                nodes=[
                    TreeNode("部门 A", children=[TreeNode(f"员工 {i}") for i in range(1, 6)]),
                    TreeNode("部门 B", children=[TreeNode(f"员工 {i}") for i in range(6, 11)]),
                    TreeNode("部门 C", children=[TreeNode(f"员工 {i}") for i in range(11, 16)]),
                ],
            ),
            SizedBox(height=30),
            Text(text="4  文件目录结构示例", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="模拟文件目录", type="info", font_size=12),
            SizedBox(height=15),
            Tree(
                indent=24,
                nodes=[
                    TreeNode(
                        "src",
                        children=[
                            TreeNode(
                                "components",
                                children=[
                                    TreeNode("Button.tsx"),
                                    TreeNode("Card.tsx"),
                                    TreeNode("Table.tsx"),
                                ],
                            ),
                            TreeNode(
                                "utils",
                                children=[
                                    TreeNode("helpers.ts"),
                                    TreeNode("validators.ts"),
                                ],
                            ),
                            TreeNode("App.tsx"),
                            TreeNode("main.tsx"),
                        ],
                    ),
                    TreeNode(
                        "public",
                        children=[
                            TreeNode("index.html"),
                            TreeNode("favicon.ico"),
                        ],
                    ),
                    TreeNode("package.json"),
                ],
            ),
            SizedBox(height=30),
        ],
        spacing=10,
    )

    window = Window(
        title="Tree 树形控件组件完整演示",
        width=800,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Tree 树形控件组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础树形结构")
    print("  2. 带禁用节点的树")
    print("  3. 大数据量树")
    print("  4. 文件目录结构示例")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
