"""
控制流组件测试程�?
演示 ForEach、Conditional �?SwitchCase 的使�?
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Tag, Badge, Divider, 
    Container, SizedBox, ForEach, Conditional, SwitchCase
)


def test_for_each():
    """测试 ForEach 循环渲染"""
    
    title = Text(text="1. ForEach - 循环渲染", type="primary", bold=True, font_size=18)
    
    # 简单列�?
    fruits = ["苹果", "香蕉", "橙子", "葡萄", "西瓜"]
    
    fruit_list = ForEach(
        data=fruits,
        builder=lambda fruit, index: Row(
            children=[
                Badge(value=index + 1, size=20),
                SizedBox(width=10),
                Text(text=fruit, font_size=14)
            ]
        ),
        spacing=8
    )
    
    # 带key的用法（模拟用户列表�?
    users = [
        {"name": "张三", "role": "管理�?},
        {"name": "李四", "role": "用户"},
        {"name": "王五", "role": "访客"}
    ]
    
    user_list = ForEach(
        data=users,
        key_builder=lambda user: user["name"],
        builder=lambda user, index: Container(
            child=Row(
                children=[
                    Text(text=f"{user['name']}", font_size=14),
                    SizedBox(width=10),
                    Tag(text=user["role"], type="primary" if user["role"] == "管理�? else "default")
                ]
            ),
            padding=10,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=5
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="水果列表:", font_size=14, bold=True),
            SizedBox(height=8),
            fruit_list,
            SizedBox(height=20),
            Text(text="用户列表:", font_size=14, bold=True),
            SizedBox(height=8),
            user_list
        ]
    )


def test_conditional():
    """测试 Conditional 条件渲染"""
    
    title = Text(text="2. Conditional - 条件渲染", type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"is_logged_in": False, "show_details": False}
    
    # 登录状态切�?
    def toggle_login():
        state["is_logged_in"] = not state["is_logged_in"]
        login_conditional.update_condition(state["is_logged_in"])
        print(f"[TEST] 登录状�? {'已登�? if state['is_logged_in'] else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        state["show_details"] = not state["show_details"]
        details_conditional.update_condition(state["show_details"])
        print(f"[TEST] 详情显示: {'显示' if state['show_details'] else '隐藏'}")
    
    login_btn = Button(
        text="切换登录状�?,
        type="primary",
        on_click=toggle_login
    )
    
    details_btn = Button(
        text="切换详情显示",
        type="success",
        on_click=toggle_details
    )
    
    # 条件渲染：登录状�?
    login_conditional = Conditional(
        condition=state["is_logged_in"],
        child=Container(
            child=Column(
                children=[
                    Text(text="欢迎回来，用户！", type="success", font_size=16),
                    SizedBox(height=5),
                    Text(text="您已成功登录系统", font_size=12)
                ]
            ),
            padding=15,
            color="#F0F9FF",
            border_radius=8
        ),
        else_child=Container(
            child=Column(
                children=[
                    Text(text="您尚未登�?, type="danger", font_size=16),
                    SizedBox(height=5),
                    Text(text="请点击按钮登�?, font_size=12)
                ]
            ),
            padding=15,
            color="#FEF0F0",
            border_radius=8
        )
    )
    
    # 条件渲染：详情显�?
    details_conditional = Conditional(
        condition=state["show_details"],
        child=Container(
            child=Column(
                children=[
                    Text(text="详细信息", bold=True, font_size=14),
                    SizedBox(height=8),
                    Text(text="- 用户�? test_user"),
                    Text(text="- 邮箱: test@example.com"),
                    Text(text="- 注册时间: 2024-01-01")
                ],
                spacing=5
            ),
            padding=15,
            color="#F4F4F5",
            border_radius=8
        ),
        else_child=Text(text="(点击按钮显示详细信息)", font_size=12)
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Row(
                children=[login_btn, SizedBox(width=10), details_btn]
            ),
            SizedBox(height=15),
            login_conditional,
            SizedBox(height=15),
            details_conditional
        ]
    )


def test_switch_case():
    """测试 SwitchCase 多分支条�?""
    
    title = Text(text="3. SwitchCase - 多分支条�?, type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"status": "active"}
    
    def set_status(status):
        state["status"] = status
        status_switch.update_value(status)
        print(f"[TEST] 状态切换为: {status}")
    
    # 状态按�?
    status_buttons = Row(
        children=[
            Button(text="正常", type="success", height=32, on_click=lambda: set_status("active")),
            Button(text="未激�?, type="warning", height=32, on_click=lambda: set_status("inactive")),
            Button(text="已禁�?, type="danger", height=32, on_click=lambda: set_status("banned")),
            Button(text="未知", height=32, on_click=lambda: set_status("unknown"))
        ],
        spacing=8
    )
    
    # SwitchCase 组件
    status_switch = SwitchCase(
        value=state["status"],
        cases={
            "active": Container(
                child=Column(
                    children=[
                        Text(text="账户状态正�?, type="success", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="您的账户可以正常使用所有功�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#F0F9FF",
                border_width=2,
                border_color="#67C23A",
                border_radius=8
            ),
            "inactive": Container(
                child=Column(
                    children=[
                        Text(text="账户未激�?, type="warning", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="请前往邮箱完成激活验�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FDF6EC",
                border_width=2,
                border_color="#E6A23C",
                border_radius=8
            ),
            "banned": Container(
                child=Column(
                    children=[
                        Text(text="账户已被禁用", type="danger", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="如有疑问请联系客�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FEF0F0",
                border_width=2,
                border_color="#F56C6C",
                border_radius=8
            )
        },
        default=Container(
            child=Column(
                children=[
                    Text(text="未知状�?, font_size=16, bold=True),
                    SizedBox(height=8),
                    Text(text="系统无法识别当前账户状�?, font_size=13)
                ]
            ),
            padding=20,
            color="#F4F4F5",
            border_width=2,
            border_color="#909399",
            border_radius=8
        )
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            status_buttons,
            SizedBox(height=15),
            status_switch
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 任务列表数据
    tasks = [
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"},
        {"id": 4, "title": "部署到生产环�?, "status": "pending"}
    ]
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 使用 ForEach + SwitchCase 组合
    task_list = ForEach(
        data=tasks,
        key_builder=lambda task: task["id"],
        builder=lambda task, index: Container(
            child=Row(
                children=[
                    Text(text=f"{index + 1}. ", font_size=14),
                    Text(text=task["title"], font_size=14),
                    SizedBox(width=10),
                    SwitchCase(
                        value=task["status"],
                        cases={
                            status: Tag(
                                text=config["text"],
                                type=config["type"]
                            )
                            for status, config in status_config.items()
                        }
                    )
                ]
            ),
            padding=12,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=6
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="任务列表:", font_size=14, bold=True),
            SizedBox(height=10),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组件测试程�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach - 循环渲染组件列表")
    print("  2. Conditional - 条件渲染（if-else�?)
    print("  3. SwitchCase - 多分支条件（switch-case�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组件测�?,
        width=800,
        height=900,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击'切换登录状�?按钮测试 Conditional")
    print("  - 点击'切换详情显示'按钮测试 Conditional")
    print("  - 点击不同状态按钮测�?SwitchCase")
    print("  - 观察 ForEach 动态生成的列表")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Tag, Badge, Divider, 
    Container, SizedBox, ForEach, Conditional, SwitchCase
)


def test_for_each():
    """测试 ForEach 循环渲染"""
    
    title = Text(text="1. ForEach - 循环渲染", type="primary", bold=True, font_size=18)
    
    # 简单列�?
    fruits = ["苹果", "香蕉", "橙子", "葡萄", "西瓜"]
    
    fruit_list = ForEach(
        data=fruits,
        builder=lambda fruit, index: Row(
            children=[
                Badge(value=index + 1, size=20),
                SizedBox(width=10),
                Text(text=fruit, font_size=14)
            ]
        ),
        spacing=8
    )
    
    # 带key的用法（模拟用户列表�?
    users = [
        {"name": "张三", "role": "管理�?},
        {"name": "李四", "role": "用户"},
        {"name": "王五", "role": "访客"}
    ]
    
    user_list = ForEach(
        data=users,
        key_builder=lambda user: user["name"],
        builder=lambda user, index: Container(
            child=Row(
                children=[
                    Text(text=f"{user['name']}", font_size=14),
                    SizedBox(width=10),
                    Tag(text=user["role"], type="primary" if user["role"] == "管理�? else "default")
                ]
            ),
            padding=10,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=5
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="水果列表:", font_size=14, bold=True),
            SizedBox(height=8),
            fruit_list,
            SizedBox(height=20),
            Text(text="用户列表:", font_size=14, bold=True),
            SizedBox(height=8),
            user_list
        ]
    )


def test_conditional():
    """测试 Conditional 条件渲染"""
    
    title = Text(text="2. Conditional - 条件渲染", type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"is_logged_in": False, "show_details": False}
    
    # 登录状态切�?
    def toggle_login():
        state["is_logged_in"] = not state["is_logged_in"]
        login_conditional.update_condition(state["is_logged_in"])
        print(f"[TEST] 登录状�? {'已登�? if state['is_logged_in'] else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        state["show_details"] = not state["show_details"]
        details_conditional.update_condition(state["show_details"])
        print(f"[TEST] 详情显示: {'显示' if state['show_details'] else '隐藏'}")
    
    login_btn = Button(
        text="切换登录状�?,
        type="primary",
        on_click=toggle_login
    )
    
    details_btn = Button(
        text="切换详情显示",
        type="success",
        on_click=toggle_details
    )
    
    # 条件渲染：登录状�?
    login_conditional = Conditional(
        condition=state["is_logged_in"],
        child=Container(
            child=Column(
                children=[
                    Text(text="欢迎回来，用户！", type="success", font_size=16),
                    SizedBox(height=5),
                    Text(text="您已成功登录系统", font_size=12)
                ]
            ),
            padding=15,
            color="#F0F9FF",
            border_radius=8
        ),
        else_child=Container(
            child=Column(
                children=[
                    Text(text="您尚未登�?, type="danger", font_size=16),
                    SizedBox(height=5),
                    Text(text="请点击按钮登�?, font_size=12)
                ]
            ),
            padding=15,
            color="#FEF0F0",
            border_radius=8
        )
    )
    
    # 条件渲染：详情显�?
    details_conditional = Conditional(
        condition=state["show_details"],
        child=Container(
            child=Column(
                children=[
                    Text(text="详细信息", bold=True, font_size=14),
                    SizedBox(height=8),
                    Text(text="- 用户�? test_user"),
                    Text(text="- 邮箱: test@example.com"),
                    Text(text="- 注册时间: 2024-01-01")
                ],
                spacing=5
            ),
            padding=15,
            color="#F4F4F5",
            border_radius=8
        ),
        else_child=Text(text="(点击按钮显示详细信息)", font_size=12)
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Row(
                children=[login_btn, SizedBox(width=10), details_btn]
            ),
            SizedBox(height=15),
            login_conditional,
            SizedBox(height=15),
            details_conditional
        ]
    )


def test_switch_case():
    """测试 SwitchCase 多分支条�?""
    
    title = Text(text="3. SwitchCase - 多分支条�?, type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"status": "active"}
    
    def set_status(status):
        state["status"] = status
        status_switch.update_value(status)
        print(f"[TEST] 状态切换为: {status}")
    
    # 状态按�?
    status_buttons = Row(
        children=[
            Button(text="正常", type="success", height=32, on_click=lambda: set_status("active")),
            Button(text="未激�?, type="warning", height=32, on_click=lambda: set_status("inactive")),
            Button(text="已禁�?, type="danger", height=32, on_click=lambda: set_status("banned")),
            Button(text="未知", height=32, on_click=lambda: set_status("unknown"))
        ],
        spacing=8
    )
    
    # SwitchCase 组件
    status_switch = SwitchCase(
        value=state["status"],
        cases={
            "active": Container(
                child=Column(
                    children=[
                        Text(text="账户状态正�?, type="success", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="您的账户可以正常使用所有功�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#F0F9FF",
                border_width=2,
                border_color="#67C23A",
                border_radius=8
            ),
            "inactive": Container(
                child=Column(
                    children=[
                        Text(text="账户未激�?, type="warning", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="请前往邮箱完成激活验�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FDF6EC",
                border_width=2,
                border_color="#E6A23C",
                border_radius=8
            ),
            "banned": Container(
                child=Column(
                    children=[
                        Text(text="账户已被禁用", type="danger", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="如有疑问请联系客�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FEF0F0",
                border_width=2,
                border_color="#F56C6C",
                border_radius=8
            )
        },
        default=Container(
            child=Column(
                children=[
                    Text(text="未知状�?, font_size=16, bold=True),
                    SizedBox(height=8),
                    Text(text="系统无法识别当前账户状�?, font_size=13)
                ]
            ),
            padding=20,
            color="#F4F4F5",
            border_width=2,
            border_color="#909399",
            border_radius=8
        )
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            status_buttons,
            SizedBox(height=15),
            status_switch
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 任务列表数据
    tasks = [
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"},
        {"id": 4, "title": "部署到生产环�?, "status": "pending"}
    ]
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 使用 ForEach + SwitchCase 组合
    task_list = ForEach(
        data=tasks,
        key_builder=lambda task: task["id"],
        builder=lambda task, index: Container(
            child=Row(
                children=[
                    Text(text=f"{index + 1}. ", font_size=14),
                    Text(text=task["title"], font_size=14),
                    SizedBox(width=10),
                    SwitchCase(
                        value=task["status"],
                        cases={
                            status: Tag(
                                text=config["text"],
                                type=config["type"]
                            )
                            for status, config in status_config.items()
                        }
                    )
                ]
            ),
            padding=12,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=6
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="任务列表:", font_size=14, bold=True),
            SizedBox(height=10),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组件测试程�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach - 循环渲染组件列表")
    print("  2. Conditional - 条件渲染（if-else�?)
    print("  3. SwitchCase - 多分支条件（switch-case�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组件测�?,
        width=800,
        height=900,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击'切换登录状�?按钮测试 Conditional")
    print("  - 点击'切换详情显示'按钮测试 Conditional")
    print("  - 点击不同状态按钮测�?SwitchCase")
    print("  - 观察 ForEach 动态生成的列表")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Tag, Badge, Divider, 
    Container, SizedBox, ForEach, Conditional, SwitchCase
)


def test_for_each():
    """测试 ForEach 循环渲染"""
    
    title = Text(text="1. ForEach - 循环渲染", type="primary", bold=True, font_size=18)
    
    # 简单列�?
    fruits = ["苹果", "香蕉", "橙子", "葡萄", "西瓜"]
    
    fruit_list = ForEach(
        data=fruits,
        builder=lambda fruit, index: Row(
            children=[
                Badge(value=index + 1, size=20),
                SizedBox(width=10),
                Text(text=fruit, font_size=14)
            ]
        ),
        spacing=8
    )
    
    # 带key的用法（模拟用户列表�?
    users = [
        {"name": "张三", "role": "管理�?},
        {"name": "李四", "role": "用户"},
        {"name": "王五", "role": "访客"}
    ]
    
    user_list = ForEach(
        data=users,
        key_builder=lambda user: user["name"],
        builder=lambda user, index: Container(
            child=Row(
                children=[
                    Text(text=f"{user['name']}", font_size=14),
                    SizedBox(width=10),
                    Tag(text=user["role"], type="primary" if user["role"] == "管理�? else "default")
                ]
            ),
            padding=10,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=5
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="水果列表:", font_size=14, bold=True),
            SizedBox(height=8),
            fruit_list,
            SizedBox(height=20),
            Text(text="用户列表:", font_size=14, bold=True),
            SizedBox(height=8),
            user_list
        ]
    )


def test_conditional():
    """测试 Conditional 条件渲染"""
    
    title = Text(text="2. Conditional - 条件渲染", type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"is_logged_in": False, "show_details": False}
    
    # 登录状态切�?
    def toggle_login():
        state["is_logged_in"] = not state["is_logged_in"]
        login_conditional.update_condition(state["is_logged_in"])
        print(f"[TEST] 登录状�? {'已登�? if state['is_logged_in'] else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        state["show_details"] = not state["show_details"]
        details_conditional.update_condition(state["show_details"])
        print(f"[TEST] 详情显示: {'显示' if state['show_details'] else '隐藏'}")
    
    login_btn = Button(
        text="切换登录状�?,
        type="primary",
        on_click=toggle_login
    )
    
    details_btn = Button(
        text="切换详情显示",
        type="success",
        on_click=toggle_details
    )
    
    # 条件渲染：登录状�?
    login_conditional = Conditional(
        condition=state["is_logged_in"],
        child=Container(
            child=Column(
                children=[
                    Text(text="欢迎回来，用户！", type="success", font_size=16),
                    SizedBox(height=5),
                    Text(text="您已成功登录系统", font_size=12)
                ]
            ),
            padding=15,
            color="#F0F9FF",
            border_radius=8
        ),
        else_child=Container(
            child=Column(
                children=[
                    Text(text="您尚未登�?, type="danger", font_size=16),
                    SizedBox(height=5),
                    Text(text="请点击按钮登�?, font_size=12)
                ]
            ),
            padding=15,
            color="#FEF0F0",
            border_radius=8
        )
    )
    
    # 条件渲染：详情显�?
    details_conditional = Conditional(
        condition=state["show_details"],
        child=Container(
            child=Column(
                children=[
                    Text(text="详细信息", bold=True, font_size=14),
                    SizedBox(height=8),
                    Text(text="- 用户�? test_user"),
                    Text(text="- 邮箱: test@example.com"),
                    Text(text="- 注册时间: 2024-01-01")
                ],
                spacing=5
            ),
            padding=15,
            color="#F4F4F5",
            border_radius=8
        ),
        else_child=Text(text="(点击按钮显示详细信息)", font_size=12)
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Row(
                children=[login_btn, SizedBox(width=10), details_btn]
            ),
            SizedBox(height=15),
            login_conditional,
            SizedBox(height=15),
            details_conditional
        ]
    )


def test_switch_case():
    """测试 SwitchCase 多分支条�?""
    
    title = Text(text="3. SwitchCase - 多分支条�?, type="primary", bold=True, font_size=18)
    
    # 状态变�?
    state = {"status": "active"}
    
    def set_status(status):
        state["status"] = status
        status_switch.update_value(status)
        print(f"[TEST] 状态切换为: {status}")
    
    # 状态按�?
    status_buttons = Row(
        children=[
            Button(text="正常", type="success", height=32, on_click=lambda: set_status("active")),
            Button(text="未激�?, type="warning", height=32, on_click=lambda: set_status("inactive")),
            Button(text="已禁�?, type="danger", height=32, on_click=lambda: set_status("banned")),
            Button(text="未知", height=32, on_click=lambda: set_status("unknown"))
        ],
        spacing=8
    )
    
    # SwitchCase 组件
    status_switch = SwitchCase(
        value=state["status"],
        cases={
            "active": Container(
                child=Column(
                    children=[
                        Text(text="账户状态正�?, type="success", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="您的账户可以正常使用所有功�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#F0F9FF",
                border_width=2,
                border_color="#67C23A",
                border_radius=8
            ),
            "inactive": Container(
                child=Column(
                    children=[
                        Text(text="账户未激�?, type="warning", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="请前往邮箱完成激活验�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FDF6EC",
                border_width=2,
                border_color="#E6A23C",
                border_radius=8
            ),
            "banned": Container(
                child=Column(
                    children=[
                        Text(text="账户已被禁用", type="danger", font_size=16, bold=True),
                        SizedBox(height=8),
                        Text(text="如有疑问请联系客�?, font_size=13)
                    ]
                ),
                padding=20,
                color="#FEF0F0",
                border_width=2,
                border_color="#F56C6C",
                border_radius=8
            )
        },
        default=Container(
            child=Column(
                children=[
                    Text(text="未知状�?, font_size=16, bold=True),
                    SizedBox(height=8),
                    Text(text="系统无法识别当前账户状�?, font_size=13)
                ]
            ),
            padding=20,
            color="#F4F4F5",
            border_width=2,
            border_color="#909399",
            border_radius=8
        )
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            status_buttons,
            SizedBox(height=15),
            status_switch
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 任务列表数据
    tasks = [
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"},
        {"id": 4, "title": "部署到生产环�?, "status": "pending"}
    ]
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 使用 ForEach + SwitchCase 组合
    task_list = ForEach(
        data=tasks,
        key_builder=lambda task: task["id"],
        builder=lambda task, index: Container(
            child=Row(
                children=[
                    Text(text=f"{index + 1}. ", font_size=14),
                    Text(text=task["title"], font_size=14),
                    SizedBox(width=10),
                    SwitchCase(
                        value=task["status"],
                        cases={
                            status: Tag(
                                text=config["text"],
                                type=config["type"]
                            )
                            for status, config in status_config.items()
                        }
                    )
                ]
            ),
            padding=12,
            border_width=1,
            border_color="#E4E7ED",
            border_radius=6
        ),
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            Text(text="任务列表:", font_size=14, bold=True),
            SizedBox(height=10),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组件测试程�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach - 循环渲染组件列表")
    print("  2. Conditional - 条件渲染（if-else�?)
    print("  3. SwitchCase - 多分支条件（switch-case�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组件测�?,
        width=800,
        height=900,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击'切换登录状�?按钮测试 Conditional")
    print("  - 点击'切换详情显示'按钮测试 Conditional")
    print("  - 点击不同状态按钮测�?SwitchCase")
    print("  - 观察 ForEach 动态生成的列表")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
