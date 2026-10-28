"""
createResource + Suspense + ErrorBoundary 完整演示

展示"对接数据后端"的框架支持：fetcher 由应用编写（网络/数据库/文件均可），
框架负责后台执行、主线程回填、加载/错误状态、Suspense 切换。

演示内容：
  1. Suspense + 慢速 fetcher - pending 显示 fallback，完成后重建列表
  2. 乐观更新 - mutate 本地写值（不发请求），refetch 重新拉取
  3. source 驱动 - 选择项变化自动重拉详情
  4. ErrorBoundary - 注入失败 fetcher，错误切换 fallback，可重试恢复
"""

import time

from tiny_gui.core import create_memo, create_resource, create_signal
from tiny_gui.ui import Button, Column, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.control_flow import ErrorBoundary, For, Suspense


def fetch_todos(_source):
    """模拟慢速后端：1.2 秒后返回列表"""
    time.sleep(1.2)
    return [
        {"id": 1, "text": "学习 createResource", "done": True},
        {"id": 2, "text": "接入 Suspense 边界", "done": False},
        {"id": 3, "text": "处理错误边界", "done": False},
    ]


def fetch_detail(todo_id):
    """模拟按 id 拉取详情"""
    time.sleep(0.8)
    if todo_id is None:
        return "（请选择任务）"
    return f"任务 #{todo_id} 详情：这里是从后端加载的详细内容"


def fetch_flaky(fail_mode: bool) -> str:
    """可注入失败的 fetcher：只依赖入参，后台线程内不读取任何响应式状态"""
    time.sleep(0.7)
    if fail_mode:
        raise RuntimeError("后端连接失败（注入故障）")
    return "数据获取成功（可点击「注入故障」测试错误边界）"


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
        todo_items = create_memo(lambda: todos())
        selected, set_selected = create_signal(1)
        detail, detail_controls = create_resource(fetch_detail, source=selected, initial=None)
        self.detail = detail
        flaky_mode, set_flaky_mode = create_signal(False)

        def toggle_todo(item):
            # 乐观更新：本地立即生效，不触发请求
            todos_controls.mutate(
                [{**t, "done": not t["done"]} if t["id"] == item["id"] else t for t in todos()]
            )

        def mark_all_done():
            todos_controls.mutate([{**t, "done": True} for t in todos()])

        def add_todo():
            todos_controls.mutate(
                todos() + [{"id": len(todos()) + 1, "text": f"新任务 {len(todos()) + 1}", "done": False}]
            )

        boundary_holder = {}

        def flaky_child():
            # 在 ErrorBoundary 子树内创建 resource：抓取失败沿 owner 链路由到边界。
            # 故障标志作为 source：切换即自动重拉；fetcher 只接收值，不在后台线程读 Signal
            flaky, controls = create_resource(fetch_flaky, source=flaky_mode, initial="")
            boundary_holder["controls"] = controls
            return Text(text=create_memo(lambda: flaky() or "加载中..."), font_size=16)

        flaky_boundary = ErrorBoundary(
            fallback=lambda exc: Column(
                children=[
                    Text(text=f"⚠ 出错了：{exc}", type="error", font_size=16),
                    SizedBox(height=8),
                    Button(
                        text="重试（修复并重置边界）",
                        on_click=lambda: (set_flaky_mode(False), flaky_boundary.reset()),
                    ),
                ],
                spacing=6,
            ),
            child=flaky_child,
        )

        content = Column(
        children=[
            Text(text="createResource + Suspense + ErrorBoundary", font_size=24, bold=True),
            SizedBox(height=5),
            Text(
                text="fetcher 后台执行 → 主线程回填；Suspense 处理 pending，ErrorBoundary 处理异常",
                type="info",
                font_size=14,
            ),
            SizedBox(height=30),
            Text(text="1  Suspense + 慢速 fetcher", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="fetch_todos 后台 sleep 1.2s；pending 期间显示 fallback，完成后重建",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="重新拉取 (refetch)", on_click=todos_controls.refetch),
                    SizedBox(width=10),
                    Button(text="全部完成 (mutate)", on_click=mark_all_done),
                    SizedBox(width=10),
                    Button(text="添加任务 (mutate)", on_click=add_todo),
                ]
            ),
            SizedBox(height=10),
            Suspense(
                fallback=lambda: Text(text="⏳ 列表加载中（Suspense fallback）...", type="info", font_size=16),
                child=lambda: Column(
                    children=[
                        For(
                            each=todo_items,
                            key=lambda item: item["id"],
                            builder=lambda item: Row(
                                children=[
                                    Text(
                                        text=create_memo(
                                            lambda: f"{'✓' if item['done'] else '○'} {item['text']}"
                                        ),
                                        font_size=16,
                                    ),
                                    SizedBox(width=10),
                                    Button(text="切换", on_click=lambda: toggle_todo(item)),
                                ]
                            ),
                        ),
                        Text(text=create_memo(lambda: f"共 {len(todos())} 项"), font_size=12, type="info"),
                    ]
                ),
            ),
            SizedBox(height=30),
            Text(text="2  source 驱动重拉（详情）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="source=selected：选择变化自动重拉，Suspense 再次进入 fallback",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="任务 1", on_click=lambda: set_selected(1)),
                    SizedBox(width=5),
                    Button(text="任务 2", on_click=lambda: set_selected(2)),
                    SizedBox(width=5),
                    Button(text="任务 3", on_click=lambda: set_selected(3)),
                    SizedBox(width=10),
                    Button(text="刷新详情 (refetch)", on_click=detail_controls.refetch),
                ]
            ),
            SizedBox(height=10),
            Suspense(
                fallback=lambda: Text(text="⏳ 详情加载中（Suspense fallback）...", type="info", font_size=16),
                child=lambda: Text(text=create_memo(lambda: str(detail())), font_size=16),
            ),
            SizedBox(height=30),
            Text(text="3  ErrorBoundary 错误边界", font_size=18, bold=True),
            SizedBox(height=10),
            Text(
                text="注入故障后 refetch：异常路由到边界，显示错误并支持重试恢复",
                type="info",
                font_size=12,
            ),
            SizedBox(height=15),
            flaky_boundary,
            SizedBox(height=10),
            Row(
                children=[
                    Button(
                        text="注入故障并重拉",
                        type="error",
                        on_click=lambda: (set_flaky_mode(True), boundary_holder["controls"].refetch()),
                    ),
                    SizedBox(width=10),
                    Button(text="正常重拉", on_click=lambda: boundary_holder["controls"].refetch()),
                ]
            ),
        ],
        spacing=10,
    )
        self.add_child(content)


def create_demo_window():
    window = Window(
        title="createResource + Suspense + ErrorBoundary 演示",
        width=860,
        height=900,
    )
    # 资源在 ResourceHost.on_mount 中创建：拿得到 owner，卸载时自动 dispose
    window.add_child(ListView(padding=20, child=ResourceHost()))
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("createResource + Suspense + ErrorBoundary 完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. Suspense + 慢速 fetcher - pending 显示 fallback，完成后重建")
    print("  2. mutate 乐观更新 / refetch 重新拉取")
    print("  3. source 驱动 - 选择变化自动重拉详情")
    print("  4. ErrorBoundary - 注入失败 fetcher，错误切换 fallback，可重试")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
