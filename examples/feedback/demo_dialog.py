#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dialog 对话框组件完整功能演示
一、声明式用法：预先创建 + show()
二、命令式 API：window.dialog.* 一行命令弹出，关闭后自动销毁
三、Modal：组件直用与 window.modal.show 裸模态遮罩（含 mask_opacity）
"""

from typing import Optional

from tiny_gui.theme import theme_manager
from tiny_gui.ui import Button, Column, Container, Dialog, ListView, Modal, Row, SizedBox, Text, Window
from tiny_gui.ui.enums import ComponentType


def open_custom_modal(win: Window):
    """命令式裸 Modal 演示：打开无外壳的模态遮罩，内容完全自定义"""
    holder = {}

    def close_modal():
        handle = holder.get("modal")
        if handle is not None:
            handle.close()

    panel = Container(
        child=Column(
            children=[
                Text(text="window.modal.show 打开的裸模态", font_size=16, bold=True),
                SizedBox(height=8),
                Text(text="无对话框外壳，内容完全由 child 决定。", font_size=14),
                Text(text="点击遮罩或下方按钮关闭。", font_size=14),
                SizedBox(height=16),
                Button(text="关闭", on_click=close_modal),
            ],
            spacing=6,
            padding=24,
        ),
        width=380,
        color=theme_manager.current_theme.bg_elevated,
        border_radius=theme_manager.current_theme.border_radius,
    )
    holder["modal"] = win.modal.show(child=panel, close_on_click=True)


def create_demo_window():
    # ==================== 声明式对话框：预先创建，点击按钮时 show() ====================
    dialog_info = Dialog(title="提示", content="这是一条信息提示")
    dialog_success = Dialog(title="成功", content="操作已成功完成！", type=ComponentType.SUCCESS)
    dialog_warning = Dialog(title="警告", content="请注意此项操作的风险！", type=ComponentType.WARNING)
    dialog_error = Dialog(title="错误", content="操作执行失败，请重试！", type=ComponentType.ERROR)
    dialog_confirm = Dialog(
        title="确认删除",
        content="确定要删除这条记录吗？此操作不可恢复！",
        type=ComponentType.CONFIRM,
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
        type=ComponentType.INFO,
    )

    # ==================== Modal 直用：mask_opacity 控制遮罩透明度 ====================
    theme = theme_manager.current_theme

    def make_modal(title: str, description: str, opacity: Optional[float]) -> Modal:
        modal = Modal(
            child=Container(
                width=300,
                height=170,
                color=theme.bg_elevated,
                border_radius=theme.border_radius,
                child=Column(
                    children=[
                        Text(text=title, font_size=16, bold=True),
                        SizedBox(height=10),
                        Text(text=description),
                        SizedBox(height=15),
                        Button(text="关闭", type="primary", on_click=lambda: modal.hide()),
                    ],
                    spacing=0,
                    cross_axis_align="center",
                ),
            ),
            close_on_click=True,
            mask_opacity=opacity,
        )
        return modal

    modal_default = make_modal("Modal 直用", "默认遮罩透明度（主题默认 0.5）", None)
    modal_light = make_modal("浅色遮罩", "遮罩透明度 0.2", 0.2)
    modal_dark = make_modal("深色遮罩", "遮罩透明度 0.8", 0.8)

    # ==================== 命令式对话框：无需预先创建，调用即弹出 ====================

    content = Column(
        children=[
            Text(text="Dialog 对话框组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="声明式用法与命令式 API 对照演示", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="一、声明式用法（预先创建 + show()）", font_size=20, bold=True),
            SizedBox(height=10),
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
                    Button(text="错误", type="error", on_click=lambda: dialog_error.show()),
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
            Text(text="二、命令式 API（window.dialog.*，关闭后自动销毁）", font_size=20, bold=True),
            SizedBox(height=10),
            Text(text="6  类型命令", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="window.dialog.info / success / warning / error 一行命令直接弹出", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text="info",
                        type="info",
                        on_click=lambda: window.dialog.info("这是一条命令式弹出的信息", title="提示"),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="success",
                        type="success",
                        on_click=lambda: window.dialog.success("操作已成功完成！", title="成功"),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="warning",
                        type="warning",
                        on_click=lambda: window.dialog.warning("请注意此项操作的风险！", title="警告"),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="error",
                        type="error",
                        on_click=lambda: window.dialog.error("操作执行失败，请重试！", title="错误"),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(text="7  确认框", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="window.dialog.confirm 带确认/取消双按钮与回调", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="confirm 确认框",
                type="primary",
                on_click=lambda: window.dialog.confirm(
                    "确定要删除这条记录吗？此操作不可恢复！",
                    title="确认删除",
                    on_confirm=lambda: print("已确认删除"),
                    on_cancel=lambda: print("已取消"),
                ),
            ),
            SizedBox(height=30),
            Text(text="8  自定义内容 create", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="window.dialog.create(child=...) 放入任意组件组合", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text="window.dialog.create 自定义内容",
                type="primary",
                plain=True,
                on_click=lambda: window.dialog.create(
                    child=Column(
                        children=[
                            Text(text="这是 window.dialog.create 的自定义内容区域", font_size=14),
                            SizedBox(height=8),
                            Text(text="可以放任意组件组合", type="info", font_size=12),
                        ],
                        spacing=6,
                    ),
                    title="自定义对话框",
                    on_close=lambda: print("自定义对话框已关闭"),
                ),
            ),
            SizedBox(height=30),
            Text(text="9  裸 Modal（window.modal.show）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="无对话框外壳的模态遮罩，内容完全自定义", type="info", font_size=12),
            SizedBox(height=15),
            Button(text="window.modal.show 打开裸模态", on_click=lambda: open_custom_modal(window)),
            SizedBox(height=30),
            Text(text="10  Modal 组件直用 + mask_opacity", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Modal 是遮罩组件本身；mask_opacity 控制遮罩透明度，close_on_click 控制点遮罩关闭", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="默认遮罩", type="primary", on_click=lambda: modal_default.show()),
                    SizedBox(width=10),
                    Button(
                        text="浅色遮罩 (0.2)",
                        type="primary",
                        plain=True,
                        on_click=lambda: modal_light.show(),
                    ),
                    SizedBox(width=10),
                    Button(
                        text="深色遮罩 (0.8)",
                        type="primary",
                        plain=True,
                        on_click=lambda: modal_dark.show(),
                    ),
                ]
            ),
            SizedBox(height=30),
            Text(
                text="💡 声明式对话框需预先创建；命令式对话框关闭后延迟自动销毁，无需手动管理生命周期",
                type="info",
                font_size=12,
            ),
            SizedBox(height=10),
        ],
        spacing=10,
    )

    window = Window(
        title="Dialog 对话框组件完整演示",
        width=800,
        height=640,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    # 0.8：Dialog 是单组件，show() 时惰性 adopt 到 modal 层，无需预先 add_child
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Dialog 对话框组件完整演示")
    print("=" * 70)
    print()
    print("一、声明式用法（预先创建 + show()）：")
    print("  1. 基础对话框类型 - info/success/warning/error")
    print("  2. 确认对话框")
    print("  3. 自定义按钮文字")
    print("  4. 点击遮罩关闭 - close_on_click_mask")
    print("  5. 长文本自动换行")
    print()
    print("二、命令式 API（window.dialog.*，一行命令弹出）：")
    print("  6. 类型命令 - window.dialog.info/success/warning/error")
    print("  7. 确认框 - window.dialog.confirm（on_confirm/on_cancel 回调）")
    print("  8. 自定义内容 - window.dialog.create(child=...)")
    print()
    print("三、Modal（遮罩组件）：")
    print("  9. 裸模态 - window.modal.show(child=...)")
    print("  10. Modal 组件直用 + mask_opacity（0.2 / 0.8）")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
