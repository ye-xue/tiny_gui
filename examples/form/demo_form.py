#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Form 表单体系演示
展示值收集、校验规则、错误/校验状态、字段联动与表单实例用法
"""

from tiny_gui import create_signal
from tiny_gui.ui import (
    Button,
    DatePicker,
    Form,
    FormItem,
    HBox,
    Input,
    ListView,
    Select,
    SizedBox,
    Text,
    VBox,
    Window,
    use_form,
)


def create_demo_window():
    form = use_form()
    result, set_result = create_signal("尚未提交")

    login_form = Form(
        form=form,
        initial_values={"username": "admin", "role": "admin"},
        on_finish=lambda values: set_result(f"提交成功：{values['username']} / {values['role']}"),
        on_finish_failed=lambda errors: set_result(f"校验失败：{errors}"),
        children=[
            FormItem(
                name="username",
                label="用户名",
                rules=[
                    {"required": True, "message": "请输入用户名"},
                    {"pattern": r"^[a-zA-Z0-9_]{3,}$", "message": "至少 3 位字母、数字或下划线"},
                ],
                child=Input(placeholder="请输入用户名"),
            ),
            FormItem(
                name="password",
                label="密码",
                rules=[
                    {"required": True, "message": "请输入密码"},
                    {"min": 6, "message": "密码至少 6 位"},
                ],
                child=Input(placeholder="请输入密码", type="password"),
            ),
            FormItem(
                name="confirm",
                label="确认密码",
                dependencies=["password"],
                rules=[
                    {"required": True, "message": "请再次输入密码"},
                    {
                        "validator": lambda value: (
                            None
                            if value == form.get_field_value("password")
                            else "两次输入的密码不一致"
                        )
                    },
                ],
                child=Input(placeholder="请再次输入密码", type="password"),
            ),
            FormItem(
                name="email",
                label="邮箱",
                rules=[{"type": "email", "message": "邮箱格式不正确"}],
                extra="选填，用于接收通知",
                child=Input(placeholder="name@example.com"),
            ),
            FormItem(
                name="role",
                label="角色",
                rules=[{"required": True, "message": "请选择角色"}],
                child=Select(
                    options=[
                        {"label": "管理员", "value": "admin"},
                        {"label": "普通用户", "value": "user"},
                        {"label": "访客", "value": "guest"},
                    ],
                    placeholder="请选择角色",
                ),
            ),
            FormItem(
                name="birthday",
                label="生日",
                child=DatePicker(placeholder="选择日期"),
            ),
            HBox(
                children=[
                    Button(text="提交", type="primary", on_click=lambda e: login_form.submit()),
                    SizedBox(width=8),
                    Button(text="重置", on_click=lambda e: (form.reset_fields(), set_result("已重置"))),
                    SizedBox(width=12),
                    Text(text=result),
                ],
                spacing=0,
            ),
        ],
    )

    horizontal_form = Form(
        layout="horizontal",
        label_col=4,
        wrapper_col=20,
        initial_values={"name": "张三"},
        children=[
            FormItem(
                name="name",
                label="姓名",
                required=True,
                child=Input(placeholder="请输入姓名"),
            ),
            FormItem(
                name="department",
                label="部门",
                child=Input(placeholder="请输入部门"),
            ),
            FormItem(
                name="note",
                label="备注（警告态）",
                validate_status="warning",
                help="该字段仅提示，不阻断提交",
                child=Input(placeholder="警告状态边框"),
            ),
        ],
    )

    content = VBox(
        children=[
            Text(text="Form 表单体系演示", font_size=24, strong=True),
            SizedBox(height=5),
            Text(text="值收集 / 校验规则 / 校验状态 / 字段联动 / 表单实例", color="info", font_size=14),
            SizedBox(height=24),
            Text(text="1  垂直表单（校验 + 提交）", font_size=18, strong=True),
            SizedBox(height=12),
            login_form,
            SizedBox(height=36),
            Text(text="2  水平布局（label_col / wrapper_col 栅格 + validate_status）", font_size=18, strong=True),
            SizedBox(height=12),
            horizontal_form,
            SizedBox(height=36),
        ],
        spacing=8,
        cross_axis_align="stretch",
    )

    window = Window(
        title="Form 表单体系演示",
        width=760,
        height=900,
        children=[ListView(padding=20, child=content)],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Form 表单体系演示")
    print("=" * 70)
    print("演示内容：")
    print("  1. 垂直表单：必填 / 正则 / 长度 / 跨字段校验")
    print("  2. 水平布局：label_col / wrapper_col 栅格与 validate_status")
    print("  3. 表单实例 API：值收集、reset_fields、submit 回调（在上方表单内演示）")
    print("=" * 70)
    create_demo_window().run()
