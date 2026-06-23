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

    dialog_custom = Dialog(
        title="自定义对话框",
        content="这是自定义按钮文字的对话框",
        confirm_text="确定",
        cancel_text="我再想想",
        on_confirm=lambda: print("确定"),
        on_cancel=lambda: print("取消"),
    )

    dialog_click_mask = Dialog(
        title="点击遮罩关闭",
        content="点击对话框外部的半透明遮罩区域即可关闭此对话框，\n适用于不需要明确确认的轻量级提示场景。",
        close_on_click_mask=True,
        on_close=lambda: print("点击遮罩关闭对话框"),
    )

    dialog_click_mask_disabled = Dialog(
        title="遮罩不可关闭",
        content="此对话框的遮罩不可点击关闭（默认行为），必须通过按钮关闭。",
        close_on_click_mask=False,
    )

    dialog_long_content = Dialog(
        title="长文本自动换行",
        content=(
            "这是一段很长的内容文本，用于演示 Dialog 对话框的自动换行功能。"
            "当内容文本超过对话框的可用宽度时，Text 组件会自动将文本折行显示，"
            "确保所有内容都能完整展示而不会被截断或溢出。"
            "这个特性对于显示详细说明、错误信息、操作提示等场景非常实用。"
        ),
        type=DialogType.INFO,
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
                type="primary",
                plain=True,
                on_click=lambda: dialog_custom.show(),
            ),
            SizedBox(height=30),
            Text(text="4  点击遮罩关闭", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="将 close_on_click_mask 设为 True，点击遮罩即可关闭对话框", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="点击遮罩可关闭", type="success", on_click=lambda: dialog_click_mask.show()),
                    SizedBox(width=10),
                    Button(text="遮罩不可关闭（默认）", on_click=lambda: dialog_click_mask_disabled.show()),
                ]
            ),
            SizedBox(height=30),
            Text(text="5  长文本自动换行", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="内容超长时自动换行，确保完整显示", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="显示长文本对话框",
                type="info",
                on_click=lambda: dialog_long_content.show(),
            ),
            SizedBox(height=30),
            Text(text="💡 提示：点击按钮体验对话框效果", type="info", font_size=12),
            SizedBox(height=10),
        ],
        spacing=10,
    )

    window = Window(
        title="Dialog 对话框组件完整演示",
        width=800,
        height=520,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    window.add_child(dialog_info)
    window.add_child(dialog_success)
    window.add_child(dialog_warning)
    window.add_child(dialog_error)
    window.add_child(dialog_confirm)
    window.add_child(dialog_custom)
    window.add_child(dialog_click_mask)
    window.add_child(dialog_click_mask_disabled)
    window.add_child(dialog_long_content)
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
    print("  4. 点击遮罩关闭 - close_on_click_mask")
    print("  5. 长文本自动换行")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
