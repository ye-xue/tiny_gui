#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dialog 对话框组件完整功能演示
展示多种类型、自定义内容、确认/取消等效果
"""
from tiny_gui.ui import Window, Column, Row, Text, Dialog, Button, SizedBox, Divider, ListView
from tiny_gui.ui.enums import DialogType


def create_demo_window():
    dialog_info = Dialog(title="提示", content="这是一条信息提示")
    dialog_success = Dialog(title="成功", content="操作已成功完成！", type=DialogType.SUCCESS)
    dialog_warning = Dialog(title="警告", content="请注意此项操作的风险！", type=DialogType.WARNING)
    dialog_error = Dialog(title="错误", content="操作执行失败，请重试！", type=DialogType.ERROR)
    dialog_confirm = Dialog(
        title="确认删除",
        content="确定要删除这条记录吗？此操作不可恢复！",
        type=DialogType.CONFIRM,
        on_confirm=lambda: print("确认删除"),
        on_cancel=lambda: print("取消删除"),
    )

    content = Column(
        children=[
            Text(text="Dialog 对话框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示多种类型、自定义内容、确认/取消等效果", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础对话框类型", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="点击按钮显示不同种类的对话框", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="信息", type="info", on_click=lambda: dialog_info.show()),
                    SizedBox(width=10),
                    Button(text="成功", type="success", on_click=lambda: dialog_success.show()),
                    SizedBox(width=10),
                    Button(text="警告", type="warning", on_click=lambda: dialog_warning.show()),
                    SizedBox(width=10),
                    Button(text="错误", type="danger", on_click=lambda: dialog_error.show()),
                ]
            ),
            SizedBox(height=30),

            Text(text="2  确认对话框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="带确认/取消按钮的对话框", type="info", font_size=12),
            SizedBox(height=15),
            Button(text="显示确认对话框", type="primary", on_click=lambda: dialog_confirm.show()),
            SizedBox(height=30),

            Text(text="3  自定义按钮文字", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过 confirm_text/cancel_text 自定义按钮", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="自定义按钮文字",
                type="primary", plain=True,
                on_click=lambda: Dialog(
                    title="自定义对话框",
                    content="这是自定义按钮文字的对话框",
                    confirm_text="确定",
                    cancel_text="我再想想",
                    on_confirm=lambda: print("确定"),
                    on_cancel=lambda: print("取消"),
                ).show(),
            ),
            SizedBox(height=30),

            Text(text="💡 提示：点击按钮体验对话框效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10
    )

    window = Window(
        title="Dialog 对话框组件完整演示",
        width=800,
        height=450,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    window.add_child(dialog_info)
    window.add_child(dialog_success)
    window.add_child(dialog_warning)
    window.add_child(dialog_error)
    window.add_child(dialog_confirm)
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Dialog 对话框组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础对话框类型 - info/success/warning/error")
    print("  2. 确认对话框")
    print("  3. 自定义按钮文字")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
