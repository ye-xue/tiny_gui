"""
控制流组件响应式数据测试
演示 ForEach、Conditional �?SwitchCase �?ReactiveValue 的结合使�?
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Tag, Badge, Divider, 
    Container, SizedBox, ForEach, Conditional, SwitchCase
)
from tiny_gui.core.reactive import ReactiveValue


def test_reactive_for_each():
    """测试 ForEach + 响应式数�?""
    
    title = Text(text="1. ForEach + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式数�?
    fruits = ReactiveValue(["苹果", "香蕉", "橙子"])
    
    # 使用响应式数据的 ForEach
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
    
    # 添加水果按钮
    def add_fruit():
        new_fruits = fruits.value + [f"水果{len(fruits.value) + 1}"]
        fruits.value = new_fruits
        print(f"[TEST] 添加水果，当前列�? {new_fruits}")
    
    # 清空水果按钮
    def clear_fruits():
        fruits.value = []
        print("[TEST] 清空水果列表")
    
    # 重置水果按钮
    def reset_fruits():
        fruits.value = ["苹果", "香蕉", "橙子"]
        print("[TEST] 重置水果列表")
    
    buttons = Row(
        children=[
            Button(text="添加水果", type="success", height=32, on_click=add_fruit),
            Button(text="清空列表", type="danger", height=32, on_click=clear_fruits),
            Button(text="重置", height=32, on_click=reset_fruits)
        ],
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=15),
            fruit_list
        ]
    )


def test_reactive_conditional():
    """测试 Conditional + 响应式条�?""
    
    title = Text(text="2. Conditional + 响应式条�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式条�?
    is_logged_in = ReactiveValue(False)
    show_details = ReactiveValue(False)
    
    # 登录状态切�?
    def toggle_login():
        is_logged_in.value = not is_logged_in.value
        print(f"[TEST] 登录状�? {'已登�? if is_logged_in.value else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        show_details.value = not show_details.value
        print(f"[TEST] 详情显示: {'显示' if show_details.value else '隐藏'}")
    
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
    
    # 使用响应式条件的 Conditional
    login_view = Conditional(
        condition=is_logged_in,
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
    
    details_view = Conditional(
        condition=show_details,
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
            login_view,
            SizedBox(height=15),
            details_view
        ]
    )


def test_reactive_switch_case():
    """测试 SwitchCase + 响应式�?""
    
    title = Text(text="3. SwitchCase + 响应式�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式�?
    user_status = ReactiveValue("active")
    
    def set_status(status):
        user_status.value = status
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
    
    # 使用响应式值的 SwitchCase
    status_view = SwitchCase(
        value=user_status,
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
            status_view
        ]
    )


def test_combined_reactive():
    """测试组合使用 + 响应式数�?""
    
    title = Text(text="4. 组合使用 + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 响应式任务列�?
    tasks = ReactiveValue([
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"}
    ])
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 添加任务
    def add_task():
        new_id = len(tasks.value) + 1
        new_task = {
            "id": new_id,
            "title": f"新任�?{new_id}",
            "status": "pending"
        }
        tasks.value = tasks.value + [new_task]
        print(f"[TEST] 添加任务: {new_task['title']}")
    
    # 完成任务
    def complete_first():
        if tasks.value:
            updated_tasks = list(tasks.value)
            updated_tasks[0]["status"] = "completed"
            tasks.value = updated_tasks
            print("[TEST] 完成第一个任�?)
    
    # 清空任务
    def clear_tasks():
        tasks.value = []
        print("[TEST] 清空任务列表")
    
    action_buttons = Row(
        children=[
            Button(text="添加任务", type="success", height=32, on_click=add_task),
            Button(text="完成首个", type="primary", height=32, on_click=complete_first),
            Button(text="清空", type="danger", height=32, on_click=clear_tasks)
        ],
        spacing=8
    )
    
    # 使用 ForEach + SwitchCase + 响应式数�?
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
            action_buttons,
            SizedBox(height=15),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组�?- 响应式数据测�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach + ReactiveValue - 动态列�?)
    print("  2. Conditional + ReactiveValue - 动态条�?)
    print("  3. SwitchCase + ReactiveValue - 动态分�?)
    print("  4. 组合使用 + 响应式数�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_reactive_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined_reactive(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组�?- 响应式数据测�?,
        width=800,
        height=1000,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮修改响应式数�?)
    print("  - 观察UI自动更新（无需手动调用update方法�?)
    print("  - 这就是响应式编程的魅力！")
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
from tiny_gui.core.reactive import ReactiveValue


def test_reactive_for_each():
    """测试 ForEach + 响应式数�?""
    
    title = Text(text="1. ForEach + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式数�?
    fruits = ReactiveValue(["苹果", "香蕉", "橙子"])
    
    # 使用响应式数据的 ForEach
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
    
    # 添加水果按钮
    def add_fruit():
        new_fruits = fruits.value + [f"水果{len(fruits.value) + 1}"]
        fruits.value = new_fruits
        print(f"[TEST] 添加水果，当前列�? {new_fruits}")
    
    # 清空水果按钮
    def clear_fruits():
        fruits.value = []
        print("[TEST] 清空水果列表")
    
    # 重置水果按钮
    def reset_fruits():
        fruits.value = ["苹果", "香蕉", "橙子"]
        print("[TEST] 重置水果列表")
    
    buttons = Row(
        children=[
            Button(text="添加水果", type="success", height=32, on_click=add_fruit),
            Button(text="清空列表", type="danger", height=32, on_click=clear_fruits),
            Button(text="重置", height=32, on_click=reset_fruits)
        ],
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=15),
            fruit_list
        ]
    )


def test_reactive_conditional():
    """测试 Conditional + 响应式条�?""
    
    title = Text(text="2. Conditional + 响应式条�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式条�?
    is_logged_in = ReactiveValue(False)
    show_details = ReactiveValue(False)
    
    # 登录状态切�?
    def toggle_login():
        is_logged_in.value = not is_logged_in.value
        print(f"[TEST] 登录状�? {'已登�? if is_logged_in.value else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        show_details.value = not show_details.value
        print(f"[TEST] 详情显示: {'显示' if show_details.value else '隐藏'}")
    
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
    
    # 使用响应式条件的 Conditional
    login_view = Conditional(
        condition=is_logged_in,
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
    
    details_view = Conditional(
        condition=show_details,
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
            login_view,
            SizedBox(height=15),
            details_view
        ]
    )


def test_reactive_switch_case():
    """测试 SwitchCase + 响应式�?""
    
    title = Text(text="3. SwitchCase + 响应式�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式�?
    user_status = ReactiveValue("active")
    
    def set_status(status):
        user_status.value = status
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
    
    # 使用响应式值的 SwitchCase
    status_view = SwitchCase(
        value=user_status,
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
            status_view
        ]
    )


def test_combined_reactive():
    """测试组合使用 + 响应式数�?""
    
    title = Text(text="4. 组合使用 + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 响应式任务列�?
    tasks = ReactiveValue([
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"}
    ])
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 添加任务
    def add_task():
        new_id = len(tasks.value) + 1
        new_task = {
            "id": new_id,
            "title": f"新任�?{new_id}",
            "status": "pending"
        }
        tasks.value = tasks.value + [new_task]
        print(f"[TEST] 添加任务: {new_task['title']}")
    
    # 完成任务
    def complete_first():
        if tasks.value:
            updated_tasks = list(tasks.value)
            updated_tasks[0]["status"] = "completed"
            tasks.value = updated_tasks
            print("[TEST] 完成第一个任�?)
    
    # 清空任务
    def clear_tasks():
        tasks.value = []
        print("[TEST] 清空任务列表")
    
    action_buttons = Row(
        children=[
            Button(text="添加任务", type="success", height=32, on_click=add_task),
            Button(text="完成首个", type="primary", height=32, on_click=complete_first),
            Button(text="清空", type="danger", height=32, on_click=clear_tasks)
        ],
        spacing=8
    )
    
    # 使用 ForEach + SwitchCase + 响应式数�?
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
            action_buttons,
            SizedBox(height=15),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组�?- 响应式数据测�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach + ReactiveValue - 动态列�?)
    print("  2. Conditional + ReactiveValue - 动态条�?)
    print("  3. SwitchCase + ReactiveValue - 动态分�?)
    print("  4. 组合使用 + 响应式数�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_reactive_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined_reactive(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组�?- 响应式数据测�?,
        width=800,
        height=1000,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮修改响应式数�?)
    print("  - 观察UI自动更新（无需手动调用update方法�?)
    print("  - 这就是响应式编程的魅力！")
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
from tiny_gui.core.reactive import ReactiveValue


def test_reactive_for_each():
    """测试 ForEach + 响应式数�?""
    
    title = Text(text="1. ForEach + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式数�?
    fruits = ReactiveValue(["苹果", "香蕉", "橙子"])
    
    # 使用响应式数据的 ForEach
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
    
    # 添加水果按钮
    def add_fruit():
        new_fruits = fruits.value + [f"水果{len(fruits.value) + 1}"]
        fruits.value = new_fruits
        print(f"[TEST] 添加水果，当前列�? {new_fruits}")
    
    # 清空水果按钮
    def clear_fruits():
        fruits.value = []
        print("[TEST] 清空水果列表")
    
    # 重置水果按钮
    def reset_fruits():
        fruits.value = ["苹果", "香蕉", "橙子"]
        print("[TEST] 重置水果列表")
    
    buttons = Row(
        children=[
            Button(text="添加水果", type="success", height=32, on_click=add_fruit),
            Button(text="清空列表", type="danger", height=32, on_click=clear_fruits),
            Button(text="重置", height=32, on_click=reset_fruits)
        ],
        spacing=8
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=15),
            fruit_list
        ]
    )


def test_reactive_conditional():
    """测试 Conditional + 响应式条�?""
    
    title = Text(text="2. Conditional + 响应式条�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式条�?
    is_logged_in = ReactiveValue(False)
    show_details = ReactiveValue(False)
    
    # 登录状态切�?
    def toggle_login():
        is_logged_in.value = not is_logged_in.value
        print(f"[TEST] 登录状�? {'已登�? if is_logged_in.value else '未登�?}")
    
    # 详情显示切换
    def toggle_details():
        show_details.value = not show_details.value
        print(f"[TEST] 详情显示: {'显示' if show_details.value else '隐藏'}")
    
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
    
    # 使用响应式条件的 Conditional
    login_view = Conditional(
        condition=is_logged_in,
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
    
    details_view = Conditional(
        condition=show_details,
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
            login_view,
            SizedBox(height=15),
            details_view
        ]
    )


def test_reactive_switch_case():
    """测试 SwitchCase + 响应式�?""
    
    title = Text(text="3. SwitchCase + 响应式�?, type="primary", bold=True, font_size=18)
    
    # 创建响应式�?
    user_status = ReactiveValue("active")
    
    def set_status(status):
        user_status.value = status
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
    
    # 使用响应式值的 SwitchCase
    status_view = SwitchCase(
        value=user_status,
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
            status_view
        ]
    )


def test_combined_reactive():
    """测试组合使用 + 响应式数�?""
    
    title = Text(text="4. 组合使用 + 响应式数�?, type="primary", bold=True, font_size=18)
    
    # 响应式任务列�?
    tasks = ReactiveValue([
        {"id": 1, "title": "完成项目文档", "status": "completed"},
        {"id": 2, "title": "修复Bug #123", "status": "in_progress"},
        {"id": 3, "title": "代码审查", "status": "pending"}
    ])
    
    # 状态映�?
    status_config = {
        "completed": {"text": "已完�?, "type": "success"},
        "in_progress": {"text": "进行�?, "type": "warning"},
        "pending": {"text": "待处�?, "type": "info"}
    }
    
    # 添加任务
    def add_task():
        new_id = len(tasks.value) + 1
        new_task = {
            "id": new_id,
            "title": f"新任�?{new_id}",
            "status": "pending"
        }
        tasks.value = tasks.value + [new_task]
        print(f"[TEST] 添加任务: {new_task['title']}")
    
    # 完成任务
    def complete_first():
        if tasks.value:
            updated_tasks = list(tasks.value)
            updated_tasks[0]["status"] = "completed"
            tasks.value = updated_tasks
            print("[TEST] 完成第一个任�?)
    
    # 清空任务
    def clear_tasks():
        tasks.value = []
        print("[TEST] 清空任务列表")
    
    action_buttons = Row(
        children=[
            Button(text="添加任务", type="success", height=32, on_click=add_task),
            Button(text="完成首个", type="primary", height=32, on_click=complete_first),
            Button(text="清空", type="danger", height=32, on_click=clear_tasks)
        ],
        spacing=8
    )
    
    # 使用 ForEach + SwitchCase + 响应式数�?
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
            action_buttons,
            SizedBox(height=15),
            task_list
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("控制流组�?- 响应式数据测�?)
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. ForEach + ReactiveValue - 动态列�?)
    print("  2. Conditional + ReactiveValue - 动态条�?)
    print("  3. SwitchCase + ReactiveValue - 动态分�?)
    print("  4. 组合使用 + 响应式数�?)
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_reactive_for_each(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_conditional(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_reactive_switch_case(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined_reactive(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="控制流组�?- 响应式数据测�?,
        width=800,
        height=1000,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮修改响应式数�?)
    print("  - 观察UI自动更新（无需手动调用update方法�?)
    print("  - 这就是响应式编程的魅力！")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
