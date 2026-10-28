"""
Solid 风格异步应用（createResource + Suspense + ErrorBoundary showcase）

用法：
    python examples/core/demo_fetch_app.py

演示：后台 fetcher + 主线程回填 / Suspense pending 切换 / 乐观 mutate
（切换 / 全部完成 / 添加任务）/ source 驱动重拉 / ErrorBoundary 注入故障与恢复
"""

import time

from tiny_gui import (
    Button,
    Column,
    ErrorBoundary,
    For,
    Row,
    Show,
    SizedBox,
    Suspense,
    Text,
    Window,
    create_memo,
    create_resource,
    create_signal,
)


def fetch_todos(_source):
    """模拟慢速后端：1.2 秒后返回列表"""
    time.sleep(1.2)
    return [
        {"id": 1, "text": "后台线程执行 fetcher", "done": True},
        {"id": 2, "text": "主线程回填数据", "done": False},
        {"id": 3, "text": "Suspense 切换 pending", "done": False},
    ]


def fetch_detail(todo_id):
    """模拟按 id 拉取详情"""
    time.sleep(0.8)
    return f"任务 #{todo_id} 详情：来自后端的详细内容"


def fetch_flaky(fail_mode: bool) -> str:
    """可注入失败的 fetcher：只依赖入参，后台线程内不读取任何响应式状态"""
    time.sleep(0.7)
    if fail_mode:
        raise RuntimeError("后端连接失败（注入故障）")
    return "数据获取成功"


class TodoListView(Column):
    """任务列表：data 为 resource 句柄（可调用），memo 派生渲染数据"""

    def __init__(self, data, on_toggle, **kwargs):
        items = create_memo(lambda: list(data() or []))
        count = create_memo(lambda: f"共 {len(items())} 项")
        super().__init__(
            children=[
                For(
                    each=items,
                    key=lambda item: item["id"],
                    builder=lambda item: Row(
                        children=[
                            Text(
                                text=create_memo(lambda: f"• {'✓' if item['done'] else '○'} {item['text']}"),
                                font_size=16,
                            ),
                            SizedBox(width=8),
                            Button(text="切换", on_click=lambda: on_toggle(item)),
                        ]
                    ),
                ),
                SizedBox(height=6),
                Text(text=count, font_size=12, type="info"),
            ],
            spacing=4,
            **kwargs,
        )


class ResourceHost(Column):
    """资源宿主：在 on_mount 中创建 resource（owner 随组件生命周期，卸载自动 dispose）。

    resource 的默认后台调度需要事件循环，因此必须挂载到 Window 后再创建；
    构造器里创建会因无 owner 报警告并需要手动 dispose。
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._built = False

    def on_mount(self):
        super().on_mount()
        if self._built:
            return
        self._built = True
        self._build()

    def _build(self):
        todos, todos_controls = create_resource(fetch_todos, initial=[])
        self.todos = todos
        selected, set_selected = create_signal(1)
        detail, detail_controls = create_resource(fetch_detail, source=selected, initial=None)
        self.detail = detail
        fail_mode, set_fail_mode = create_signal(False)

        state_text = create_memo(
            lambda: f"loading={todos.loading()}  error={todos.error()}  state={todos.state}"
        )

        def toggle_todo(item):
            # 乐观更新：本地立即生效，不触发请求
            todos_controls.mutate(
                [{**t, "done": not t["done"]} if t["id"] == item["id"] else t for t in todos()]
            )

        def optimistic_mark_all():
            todos_controls.mutate([{**t, "done": True} for t in todos()])

        def add_todo():
            todos_controls.mutate(
                todos() + [{"id": len(todos()) + 1, "text": f"新任务 {len(todos()) + 1}", "done": False}]
            )

        holder = {}

        def flaky_child():
            # 故障标志作为 source：切换即自动重拉；fetcher 只接收值，不在后台线程读 Signal
            value, controls = create_resource(fetch_flaky, source=fail_mode, initial="")
            holder["controls"] = controls
            return Text(text=create_memo(lambda: value() or "加载中..."), font_size=16)

        boundary = ErrorBoundary(
            fallback=lambda exc: Column(
                children=[
                    Text(text=f"⚠ {exc}", type="error", font_size=16),
                    SizedBox(height=6),
                    Button(text="重试", on_click=lambda: (set_fail_mode(False), boundary.reset())),
                ],
                spacing=4,
            ),
            child=flaky_child,
        )

        children = [
            Text(text="Solid 风格异步应用", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="createResource 后台抓取 → Suspense pending → 主线程回填", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="重新拉取", on_click=todos_controls.refetch),
                    SizedBox(width=8),
                    Button(text="全部完成（乐观 mutate）", on_click=optimistic_mark_all),
                    SizedBox(width=8),
                    Button(text="添加任务（乐观 mutate）", on_click=add_todo),
                ]
            ),
            SizedBox(height=10),
            Suspense(
                fallback=lambda: Text(text="⏳ 列表加载中（Suspense fallback）...", type="info", font_size=16),
                child=lambda: TodoListView(data=todos, on_toggle=toggle_todo),
            ),
            SizedBox(height=8),
            Text(text=state_text, font_size=12, type="info"),
            SizedBox(height=20),
            Text(text="source 驱动重拉（详情）", font_size=18, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="任务 1", on_click=lambda: set_selected(1)),
                    SizedBox(width=5),
                    Button(text="任务 2", on_click=lambda: set_selected(2)),
                    SizedBox(width=5),
                    Button(text="任务 3", on_click=lambda: set_selected(3)),
                    SizedBox(width=8),
                    Button(text="刷新", on_click=detail_controls.refetch),
                ]
            ),
            SizedBox(height=8),
            Suspense(
                fallback=lambda: Text(text="⏳ 详情加载中...", type="info", font_size=16),
                child=lambda: Text(text=create_memo(lambda: str(detail())), font_size=16),
            ),
            SizedBox(height=20),
            Text(text="ErrorBoundary（注入故障 → fallback → 重试）", font_size=18, bold=True),
            SizedBox(height=8),
            boundary,
            SizedBox(height=8),
            Row(
                children=[
                    Button(
                        text="注入故障并重拉",
                        type="error",
                        on_click=lambda: (set_fail_mode(True), holder["controls"].refetch()),
                    ),
                    SizedBox(width=8),
                    Button(text="正常重拉", on_click=lambda: holder["controls"].refetch()),
                ]
            ),
            SizedBox(height=8),
            Show(
                when=create_memo(lambda: fail_mode()),
                builder=lambda: Text(text="故障注入已开启（下一次 refetch 将失败）", type="warning", font_size=12),
            ),
        ]
        for child in children:
            self.add_child(child)


def app():
    return ResourceHost(spacing=8)


def create_demo_window():
    # 先建 Window 再调用 app()：ResourceHost.on_mount 内创建的 resource
    # 需要事件循环可用，且随宿主卸载自动 dispose
    window = Window(
        title="Solid 风格异步应用（resource + Suspense + ErrorBoundary）",
        width=880,
        height=820,
    )
    window.add_child(app())
    return window


if __name__ == "__main__":
    create_demo_window().run()
