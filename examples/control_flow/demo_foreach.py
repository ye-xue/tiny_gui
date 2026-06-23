"""
ForEach 列表渲染组件完整功能演示

ForEach 组件类似 Vue 的 v-for，根据响应式列表动态渲染子组件。
支持 key 函数用于优化，列表变化时自动更新 UI。

演示内容：
  1. 基础列表渲染 - 静态列表
  2. 响应式列表 - 动态增删
  3. Todo 列表 - 完整交互
  4. 配合 create_computed 过滤
"""

from tiny_gui.ui.control_flow import ForEach
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider, ListView
from tiny_gui.core import create_signal, create_computed


def create_demo_window():
    fruits, set_fruits = create_signal(["Apple", "Banana", "Cherry"])

    todos, set_todos = create_signal(
        [
            {"id": 1, "text": "学习 Tiny GUI", "done": False},
            {"id": 2, "text": "写文档", "done": True},
            {"id": 3, "text": "发布 v1.0", "done": False},
        ]
    )

    items, set_items = create_signal(
        [
            {"id": 1, "name": "Item 1", "done": False},
            {"id": 2, "name": "Item 2", "done": True},
            {"id": 3, "name": "Item 3", "done": False},
            {"id": 4, "name": "Item 4", "done": True},
        ]
    )
    filter_type, set_filter_type = create_signal("all")

    filtered_items = create_computed(
        lambda: [
            item
            for item in items()
            if filter_type() == "all"
            or (filter_type() == "active" and not item["done"])
            or (filter_type() == "completed" and item["done"])
        ]
    )

    fruits_count = create_computed(lambda: f"共 {len(fruits())} 个水果")
    todos_count = create_computed(lambda: f"共 {len(todos())} 个任务，已完成 {sum(1 for t in todos() if t['done'])} 个")
    filtered_count = create_computed(
        lambda: f"显示 {len(filtered_items())} / {len(items())} 项 (过滤: {filter_type()})"
    )

    def add_fruit():
        fruit_list = ["Durian", "Elderberry", "Fig", "Grape", "Honeydew"]
        current = fruits()
        for f in fruit_list:
            if f not in current:
                set_fruits(current + [f])
                return
        set_fruits(current + ["Fruit " + str(len(current) + 1)])

    def remove_last_fruit():
        current = fruits()
        if current:
            set_fruits(current[:-1])

    def add_todo():
        new_id = max([t["id"] for t in todos()], default=0) + 1
        set_todos(todos() + [{"id": new_id, "text": f"新任务 {new_id}", "done": False}])

    def toggle_todo(todo_id):
        set_todos([{**t, "done": not t["done"]} if t["id"] == todo_id else t for t in todos()])

    def remove_todo(todo_id):
        set_todos([t for t in todos() if t["id"] != todo_id])

    def remove_completed():
        set_todos([t for t in todos() if not t["done"]])

    def add_item():
        new_id = max([i["id"] for i in items()], default=0) + 1
        set_items(items() + [{"id": new_id, "name": f"Item {new_id}", "done": False}])

    def toggle_item(item_id):
        set_items([{**i, "done": not i["done"]} if i["id"] == item_id else i for i in items()])

    def todo_item_text(item_id):
        return create_computed(
            lambda iid=item_id: (
                f"{'✓' if next((t['done'] for t in todos() if t['id'] == iid), False) else '○'} "
                f"{next((t['text'] for t in todos() if t['id'] == iid), '')}"
            )
        )

    def filtered_item_text(item_id):
        return create_computed(
            lambda iid=item_id: (
                f"{'✓' if next((i['done'] for i in items() if i['id'] == iid), False) else '○'} "
                f"{next((i['name'] for i in items() if i['id'] == iid), '')}"
            )
        )

    content = Column(
        children=[
            Text(text="ForEach 列表渲染组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="类似 Vue 的 v-for，根据列表动态渲染子组件", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础列表渲染", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 ForEach 渲染静态字符串列表", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="添加水果", on_click=add_fruit),
                    SizedBox(width=10),
                    Button(text="移除最后一个", on_click=remove_last_fruit),
                ]
            ),
            SizedBox(height=10),
            ForEach(
                each=fruits,
                key=lambda item: item,
                render=lambda item: Text(text=f"- {item}", font_size=16),
            ),
            SizedBox(height=10),
            Text(text=fruits_count, font_size=14, type="info"),
            SizedBox(height=30),
            Text(text="2  Todo 列表", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="完整的增删改交互，key 函数确保列表更新正确", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="添加任务", on_click=add_todo),
                    SizedBox(width=10),
                    Button(text="删除已完成", on_click=remove_completed),
                ]
            ),
            SizedBox(height=10),
            ForEach(
                each=todos,
                key=lambda item: item["id"],
                render=lambda item: Row(
                    children=[
                        Text(
                            text=todo_item_text(item["id"]),
                            font_size=16,
                        ),
                        SizedBox(width=10),
                        Button(
                            text="切换",
                            on_click=lambda: toggle_todo(item["id"]),
                        ),
                        SizedBox(width=5),
                        Button(
                            text="删除",
                            type="danger",
                            on_click=lambda: remove_todo(item["id"]),
                        ),
                    ]
                ),
            ),
            SizedBox(height=10),
            Text(text=todos_count, font_size=14, type="info"),
            SizedBox(height=30),
            Text(text="3  配合 create_computed 过滤", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 Computed 派生过滤列表，ForEach 自动响应变化", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="全部", on_click=lambda: set_filter_type("all")),
                    SizedBox(width=5),
                    Button(text="未完成", on_click=lambda: set_filter_type("active")),
                    SizedBox(width=5),
                    Button(text="已完成", on_click=lambda: set_filter_type("completed")),
                    SizedBox(width=15),
                    Button(text="添加", on_click=add_item),
                ]
            ),
            SizedBox(height=10),
            ForEach(
                each=filtered_items,
                key=lambda item: item["id"],
                render=lambda item: Text(
                    text=filtered_item_text(item["id"]),
                    font_size=16,
                ),
            ),
            SizedBox(height=10),
            Text(text=filtered_count, font_size=14, type="info"),
        ],
        spacing=10,
    )

    window = Window(
        title="ForEach 列表渲染组件演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("ForEach 列表渲染组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础列表渲染 - 静态列表")
    print("  2. Todo 列表 - 完整增删改交互")
    print("  3. 配合 create_computed 过滤")
    print()
    print("提示：ForEach (v-for) 列表变化时自动更新 UI")
    print("      key 函数帮助 ForEach 识别列表项，优化更新")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
