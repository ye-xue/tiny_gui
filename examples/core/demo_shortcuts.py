#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Shortcut / Shortcuts / Actions 快捷键系统完整演示

演示内容：
1. 基本快捷键绑定 - Shortcut + Shortcuts + Actions
2. 多组快捷键 - Ctrl+S 保存、Ctrl+Z 撤销、Escape 取消
3. 快捷键字符串形式 - "ctrl+s" vs Shortcut(ctrl=True, key="S")
4. 实际应用 - 文本编辑器快捷键

组件树层级：Actions(外层) → Shortcuts(内层) → Content
Shortcuts 沿组件树向上查找 Actions 执行回调
"""

from tiny_gui.ui import (
    Window, Column, Row, Text, SizedBox,
    Container, Button, Divider, ListView, Console,
    Shortcut, Shortcuts, Actions,
)
from tiny_gui.ui.enums import ComponentType, ScrollbarMode


# 全局 Console 实例
_console = None


def _log(msg: str, type=None):
    """写入日志到 Console"""
    global _console
    if _console:
        _console.write(text=msg, type=type or ComponentType.DEFAULT)


def create_demo_window():
    global _console

    _console = Console(
        max_lines=200,
        selectable=True,
        scrollbar_mode=ScrollbarMode.THUMB_ONLY,
        bg_color="#1E1E1E",
        border_radius=4,
    )
    _console.write(text="按下快捷键试试...", type=ComponentType.INFO)

    # ===== Action 回调 =====
    def on_save():
        _log("[Ctrl+S] 保存文件", ComponentType.PRIMARY)

    def on_undo():
        _log("[Ctrl+Z] 撤销操作", ComponentType.WARNING)

    def on_redo():
        _log("[Ctrl+Y] 重做操作", ComponentType.WARNING)

    def on_escape():
        _log("[Escape] 取消/关闭", ComponentType.DANGER)

    def on_delete():
        _log("[Delete] 删除选中", ComponentType.DANGER)

    def on_copy():
        _log("[Ctrl+C] 复制", ComponentType.SUCCESS)

    def on_paste():
        _log("[Ctrl+V] 粘贴", ComponentType.SUCCESS)

    content = Column(
        children=[
            Text(text="Shortcut / Shortcuts / Actions 快捷键系统演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="Flutter 风格的快捷键系统：Shortcuts 定义映射，Actions 定义回调", type="info", font_size=14),
            SizedBox(height=30),

            # ===== 1. 基本快捷键绑定 =====
            Text(text="1  基本快捷键绑定", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Shortcut 定义快捷键，Shortcuts 绑定映射，Actions 执行回调", type="info", font_size=12),
            SizedBox(height=5),
            Text(text="组件树层级：Actions(外层) → Shortcuts(内层) → Content", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=15, color="#F5F7FA", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=Column(
                    children=[
                        Text(text="可用快捷键：", font_size=14, bold=True),
                        SizedBox(height=10),
                        Row(children=[
                            Container(padding=6, color="#409EFF", border_radius=4,
                                     child=Text(text="Ctrl+S", font_size=12, type="primary")),
                            SizedBox(width=8),
                            Text(text="保存", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(padding=6, color="#67C23A", border_radius=4,
                                     child=Text(text="Ctrl+Z", font_size=12, type="primary")),
                            SizedBox(width=8),
                            Text(text="撤销", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(padding=6, color="#E6A23C", border_radius=4,
                                     child=Text(text="Ctrl+Y", font_size=12, type="primary")),
                            SizedBox(width=8),
                            Text(text="重做", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(padding=6, color="#F56C6C", border_radius=4,
                                     child=Text(text="Escape", font_size=12, type="primary")),
                            SizedBox(width=8),
                            Text(text="取消", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(padding=6, color="#909399", border_radius=4,
                                     child=Text(text="Delete", font_size=12, type="primary")),
                            SizedBox(width=8),
                            Text(text="删除", font_size=13),
                        ]),
                    ],
                    spacing=0,
                ),
            ),
            SizedBox(height=30),

            # ===== 2. Shortcut 构造方式 =====
            Text(text="2  Shortcut 构造方式", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="两种等价写法：结构化 vs 字符串", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=15, color="#FAFAFA", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=Column(
                    children=[
                        Text(text="结构化写法：", font_size=13, bold=True),
                        SizedBox(height=5),
                        Text(text='Shortcut(ctrl=True, shift=False, key="S")', font_size=12, type="info"),
                        SizedBox(height=10),
                        Text(text="字符串写法：", font_size=13, bold=True),
                        SizedBox(height=5),
                        Text(text='Shortcut(key="ctrl+s")', font_size=12, type="info"),
                        SizedBox(height=10),
                        Divider(),
                        SizedBox(height=10),
                        Text(text="支持的修饰键：ctrl, shift, alt", font_size=13),
                        SizedBox(height=5),
                        Text(text="支持的按键：A-Z, 0-9, F1-F12, Enter, Escape, Tab, Space 等", font_size=12, type="info"),
                    ],
                    spacing=0,
                ),
            ),
            SizedBox(height=30),

            # ===== 3. 实际应用 =====
            Text(text="3  实际应用 - 文本编辑器快捷键", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击窗口获取焦点，然后按下快捷键", type="info", font_size=12),
            SizedBox(height=15),
            Container(
                padding=15, color="#FAFAFA", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=Column(
                    children=[
                        Text(text="操作日志：", font_size=14, bold=True),
                        SizedBox(height=10),
                        Container(
                            width=500, height=180,
                            child=_console,
                        ),
                        SizedBox(height=10),
                        Row(
                            children=[
                                Container(padding=6, color="#409EFF", border_radius=4,
                                         child=Text(text="Ctrl+C", font_size=11, type="primary")),
                                SizedBox(width=5),
                                Text(text="复制", font_size=12),
                                SizedBox(width=15),
                                Container(padding=6, color="#67C23A", border_radius=4,
                                         child=Text(text="Ctrl+V", font_size=11, type="primary")),
                                SizedBox(width=5),
                                Text(text="粘贴", font_size=12),
                                SizedBox(width=15),
                                Container(padding=6, color="#E6A23C", border_radius=4,
                                         child=Text(text="Ctrl+S", font_size=11, type="primary")),
                                SizedBox(width=5),
                                Text(text="保存", font_size=12),
                            ],
                        ),
                    ],
                    spacing=0,
                ),
            ),
            SizedBox(height=30),

            # ===== 参数总结 =====
            Text(text="参数总结", font_size=18, bold=True),
            SizedBox(height=10),
            Container(
                padding=15, color="#FAFAFA", border_radius=8,
                border_color="#DCDFE6", border_width=1,
                child=Column(
                    children=[
                        Row(children=[
                            Container(width=12, height=12, color="#409EFF", border_radius=2),
                            SizedBox(width=8),
                            Text(text="Shortcut(ctrl, shift, alt, key)  → 快捷键定义", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(width=12, height=12, color="#67C23A", border_radius=2),
                            SizedBox(width=8),
                            Text(text="Shortcuts(shortcuts, child)         → 快捷键绑定", font_size=13),
                        ]),
                        SizedBox(height=6),
                        Row(children=[
                            Container(width=12, height=12, color="#E6A23C", border_radius=2),
                            SizedBox(width=8),
                            Text(text="Actions(actions, child)              → Action 回调映射", font_size=13),
                        ]),
                    ],
                    spacing=0,
                ),
            ),
        ],
        spacing=0,
    )

    # 正确的组件树层级：Actions(外层) → Shortcuts(内层) → Content
    # Shortcuts 拦截按键后沿 parent 向上查找 Actions 执行回调
    shortcuts = Shortcuts(
        shortcuts={
            Shortcut(key="ctrl+s"): 'save',
            Shortcut(key="ctrl+z"): 'undo',
            Shortcut(key="ctrl+y"): 'redo',
            Shortcut(key="escape"): 'cancel',
            Shortcut(key="delete"): 'delete',
            Shortcut(key="ctrl+c"): 'copy',
            Shortcut(key="ctrl+v"): 'paste',
        },
        child=ListView(padding=20, child=content),
    )

    actions = Actions(
        actions={
            'save': on_save,
            'undo': on_undo,
            'redo': on_redo,
            'cancel': on_escape,
            'delete': on_delete,
            'copy': on_copy,
            'paste': on_paste,
        },
        child=shortcuts,
    )

    window = Window(
        title="Shortcut / Shortcuts / Actions 快捷键系统演示",
        width=700,
        height=900,
        children=[actions],
    )

    return window


if __name__ == "__main__":
    print("=" * 60)
    print("Shortcut / Shortcuts / Actions 快捷键系统演示")
    print("=" * 60)
    print()
    print("  1. 基本快捷键绑定")
    print("  2. Shortcut 构造方式")
    print("  3. 实际应用 - 文本编辑器快捷键")
    print()
    print("  提示：点击窗口获取焦点后按快捷键")
    print("=" * 60)

    window = create_demo_window()
    window.run()
