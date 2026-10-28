"""
Solid 风格 Todo 应用（createStore 全特性 showcase）

用法：
    python examples/core/demo_todo_app.py

演示：store 就地增删改 / 路径 setter / produce / reconcile / unwrap /
For 集成 store（行内 memo 细粒度更新）
"""

from tiny_gui import (
    Button,
    Column,
    For,
    Row,
    Show,
    SizedBox,
    Text,
    Window,
    create_memo,
    create_signal,
    create_store,
    produce,
    reconcile,
    unwrap,
)

_SEED = [
    {"id": 1, "text": "学习 Solid 风格 API", "done": True},
    {"id": 2, "text": "用 store 重写不可变更新", "done": False},
    {"id": 3, "text": "接入 resource + Suspense", "done": False},
]


class TodoRow(Row):
    """行组件：item 捕获到 self._item，字段级更新用 D5 memo 模式（不重建行）"""

    def __init__(self, item, on_remove, **kwargs):
        super().__init__(**kwargs)
        self._item = item
        self._on_remove = on_remove

        def toggle():
            self._item["done"] = not self._item["done"]

        def remove():
            self._on_remove(self._item)

        # 行内 memo：字段突变只更新文本，不重建行
        self.add_child(
            Text(
                text=create_memo(
                    lambda: f"{'✓' if self._item['done'] else '○'} {self._item['text']}"
                ),
                font_size=16,
            )
        )
        self.add_child(SizedBox(width=10))
        self.add_child(Button(text="切换", on_click=toggle))
        self.add_child(SizedBox(width=5))
        self.add_child(Button(text="删除", type="error", on_click=remove))


def app():
    todos, set_todos = create_store(list(_SEED))
    filter_type, set_filter_type = create_signal("all")

    def filtered():
        current = filter_type()
        if current == "active":
            return [t for t in todos if not t["done"]]
        if current == "completed":
            return [t for t in todos if t["done"]]
        return list(todos)

    visible_items = create_memo(filtered)
    is_empty = create_memo(lambda: len(visible_items()) == 0)
    summary = create_memo(
        lambda: f"共 {len(todos)} 项，已完成 {sum(1 for t in todos if t['done'])} 项"
    )
    def _raw_debug() -> str:
        # unwrap 不产生订阅（§21）：先遍历代理读全字段建立订阅，
        # 保证任意变更后调试快照同步刷新
        for _item in todos:
            _ = (_item["text"], _item["done"])
        return f"unwrap(todos): {[t['text'] for t in unwrap(todos)]}"

    raw_debug = create_memo(_raw_debug)

    def add_todo():
        new_id = max((t["id"] for t in todos), default=0) + 1
        todos.append({"id": new_id, "text": f"新任务 {new_id}", "done": False})

    def remove_todo(item):
        todos.remove(item)

    def mark_all_done():
        # produce：draft 批量突变，结束后统一 diff 落盘
        set_todos(produce(lambda draft: [t.update({"done": True}) for t in draft]))

    def clear_completed():
        for item in [t for t in todos if t["done"]]:
            todos.remove(item)

    def reset():
        # reconcile：按 id 对齐，引用保留式整体替换
        set_todos(reconcile([dict(t) for t in _SEED]))

    def toggle_second():
        # 路径 setter：set_todos(index, key, value)
        if len(todos) > 1:
            set_todos(1, "done", not todos[1]["done"])

    return Column(
        children=[
            Text(text="Solid 风格 Todo（createStore）", font_size=24, bold=True),
            SizedBox(height=5),
            Text(
                text="就地更新：todos.append / todos.remove / item['done'] = ...（无不可变样板）",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="添加", on_click=add_todo),
                    SizedBox(width=8),
                    Button(text="全部完成 (produce)", on_click=mark_all_done),
                    SizedBox(width=8),
                    Button(text="清除已完成", on_click=clear_completed),
                    SizedBox(width=8),
                    Button(text="重置 (reconcile)", on_click=reset),
                    SizedBox(width=8),
                    Button(text="路径 set 第二项", on_click=toggle_second),
                ]
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="全部", on_click=lambda: set_filter_type("all")),
                    SizedBox(width=5),
                    Button(text="未完成", on_click=lambda: set_filter_type("active")),
                    SizedBox(width=5),
                    Button(text="已完成", on_click=lambda: set_filter_type("completed")),
                ]
            ),
            SizedBox(height=12),
            For(
                each=visible_items,
                key=lambda item: item["id"],
                builder=lambda item: TodoRow(item=item, on_remove=remove_todo),
            ),
            Show(when=is_empty, builder=lambda: Text(text="（没有匹配的任务）", type="info", font_size=14)),
            SizedBox(height=10),
            Text(text=summary, font_size=12, type="info"),
            SizedBox(height=6),
            Text(text=raw_debug, font_size=12, type="info"),
        ],
        spacing=8,
    )


def create_demo_window():
    window = Window(title="Solid 风格 Todo（createStore）", width=880, height=720)
    window.add_child(app())
    return window


if __name__ == "__main__":
    create_demo_window().run()
