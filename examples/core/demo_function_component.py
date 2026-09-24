"""
函数组件 + Props 惰性透传 + Dynamic + Switch/Match 演示

核心范式（SolidJS 风格）：
- 组件函数 = setup，只执行一次；返回值作为子树（fn 不重跑）
- Props 惰性求值：响应式 getter 每次读取重新求值（父→子透传）
- 子插槽：props.children 为 builder thunk，fn 内调用构建
- Dynamic：类型响应式切换（component 变化重建子树）
"""

from tiny_gui.core import create_memo, create_signal
from tiny_gui.ui import Button, Column, Row, SizedBox, Text, Window, component
from tiny_gui.ui.control_flow import Dynamic, Match, Switch


def create_demo_window():
    window = Window(title="函数组件范式演示", width=860, height=820)

    @component
    def LabeledCounter(props):
        # 只执行一次（setup）；props.initial 只读一次，props.label 每次读取重新求值
        count, set_count = create_signal(props.initial or 0)
        return Row(
            children=[
                Text(text=create_memo(lambda: f"{props.label}: {count()}"), font_size=16),
                SizedBox(width=10),
                Button(text="+1", on_click=lambda: set_count.update(lambda c: c + 1)),
                SizedBox(width=5),
                Button(text="-1", on_click=lambda: set_count.update(lambda c: c - 1)),
            ]
        )

    @component
    def Card(props):
        # 子插槽：props.children 是 builder thunk，fn 内调用构建
        return Column(
            children=[
                Text(text=props.title, font_size=18, bold=True),
                SizedBox(height=6),
                props.children(),
            ],
            spacing=6,
        )

    # Props 惰性透传：父信号变化 → 子 memo 更新，父 setup 不重跑
    theme, set_theme = create_signal("浅色")
    counter = LabeledCounter(label=create_memo(lambda: f"{theme()}计数"), initial=5)

    # Dynamic：类型响应式切换
    page, set_page = create_signal("counter")

    @component
    def CounterPage(props):
        return LabeledCounter(label="动态页面 · 计数", initial=100)

    @component
    def TextPage(props):
        return Text(text="动态页面 · 文本内容", font_size=16)

    dynamic = Dynamic(component=create_memo(lambda: CounterPage if page() == "counter" else TextPage))
    page_builds = create_memo(lambda: f"当前页面: {page()}")

    # Switch + Match（配合函数组件）
    status, set_status = create_signal("idle")
    status_text = create_memo(lambda: f"当前状态: {status()}")

    content = Column(
        children=[
            Text(text="函数组件 + Props 惰性透传 + Dynamic + Switch", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="组件函数只执行一次（setup）；Props 读取响应式 getter 自动订阅", type="info", font_size=14),
            SizedBox(height=25),
            Text(text="1  函数组件 + 子插槽", font_size=18, bold=True),
            SizedBox(height=10),
            Card(
                title=create_memo(lambda: f"计数器卡片（{theme()}主题）"),
                children=lambda: Column(
                    children=[
                        counter,
                        SizedBox(height=8),
                        Row(
                            children=[
                                Button(text="切换主题标签", on_click=lambda: set_theme("深色" if theme() == "浅色" else "浅色")),
                            ]
                        ),
                    ]
                ),
            ),
            SizedBox(height=10),
            Text(
                text="点击「切换主题标签」：子 memo 更新标签，父 setup 不重跑（上面的计数器状态保留）",
                type="info",
                font_size=12,
            ),
            SizedBox(height=25),
            Text(text="2  Dynamic 类型响应式切换", font_size=18, bold=True),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="切换到计数页", on_click=lambda: set_page("counter")),
                    SizedBox(width=10),
                    Button(text="切换到文本页", on_click=lambda: set_page("text")),
                ]
            ),
            SizedBox(height=8),
            Text(text=page_builds, type="info", font_size=12),
            SizedBox(height=8),
            dynamic,
            SizedBox(height=25),
            Text(text="3  Switch + Match", font_size=18, bold=True),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="idle", on_click=lambda: set_status("idle")),
                    SizedBox(width=5),
                    Button(text="loading", on_click=lambda: set_status("loading")),
                    SizedBox(width=5),
                    Button(text="error", on_click=lambda: set_status("error")),
                ]
            ),
            SizedBox(height=8),
            Text(text=status_text, type="info", font_size=12),
            SizedBox(height=8),
            Switch(
                cases=[
                    Match(
                        when=create_memo(lambda: status() == "loading"),
                        builder=lambda: Text(text="加载中...", type="info", font_size=16),
                    ),
                    Match(
                        when=create_memo(lambda: status() == "error"),
                        builder=lambda: Text(text="出错了", type="error", font_size=16),
                    ),
                    Match(
                        when=None,
                        builder=lambda: Text(text="空闲（else 分支）", type="success", font_size=16),
                    ),
                ]
            ),
        ],
        spacing=10,
    )

    window.add_child(content)
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("函数组件 + Props 惰性透传 + Dynamic + Switch/Match 演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 函数组件只执行一次（setup）+ 子插槽 props.children")
    print("  2. Props 惰性透传：父信号变 → 子 memo 更新，父 setup 不重跑")
    print("  3. Dynamic 类型响应式切换 + Switch/Match 多分支")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
