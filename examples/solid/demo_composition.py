"""
Solid 风格组件组合 showcase（函数组件 + Props 惰性透传 + Dynamic + Switch/Match）

用法：
    python examples/solid/demo_composition.py

演示：@component 只执行一次（setup）/ Props 惰性透传（父 setup 不重跑）/
children 插槽 / Dynamic 页面切换 / Switch + Match 多分支
"""

from tiny_gui.solid import (
    Button,
    Column,
    Dynamic,
    Match,
    Row,
    SizedBox,
    Switch,
    Text,
    component,
    create_memo,
    create_signal,
    render,
)


@component
def Counter(props):
    """计数器组件：setup 只执行一次；props.label 每次读取重新求值"""
    count, set_count = create_signal(props.initial or 0)
    return Row(
        children=[
            Text(text=create_memo(lambda: f"{props.label}: {count()}"), font_size=16),
            SizedBox(width=8),
            Button(text="+1", on_click=lambda: set_count.update(lambda c: c + 1)),
            SizedBox(width=4),
            Button(text="-1", on_click=lambda: set_count.update(lambda c: c - 1)),
        ]
    )


@component
def Card(props):
    """卡片容器：children 子插槽（builder thunk）"""
    return Column(
        children=[
            Text(text=props.title, font_size=17, bold=True),
            SizedBox(height=6),
            props.children(),
        ],
        spacing=4,
    )


@component
def CounterPage(props):
    return Card(
        title="计数页面",
        children=lambda: Column(
            children=[
                Counter(label="页面计数器 A", initial=10),
                Counter(label="页面计数器 B", initial=100),
            ],
            spacing=6,
        ),
    )


@component
def TextPage(props):
    return Card(title="文本页面", children=lambda: Text(text="这是另一个页面（Dynamic 切换）", font_size=16))


def app():
    page, set_page = create_signal("counter")
    theme, set_theme = create_signal("浅色")
    status, set_status = create_signal("idle")

    pages = {"counter": CounterPage, "text": TextPage}
    current_page = create_memo(lambda: pages[page()])

    # Props 惰性透传：theme 信号变化 → 子 memo 更新，Counter 的 setup 不重跑
    live_label = create_memo(lambda: f"{theme()}主题计数器")

    status_switch = Switch(
        cases=[
            Match(
                when=create_memo(lambda: status() == "loading"),
                builder=lambda: Text(text="加载中...", type="info", font_size=16),
            ),
            Match(
                when=create_memo(lambda: status() == "error"),
                builder=lambda: Text(text="出错了", type="error", font_size=16),
            ),
            Match(when=None, builder=lambda: Text(text="空闲（else 分支）", type="success", font_size=16)),
        ]
    )

    return Column(
        children=[
            Text(text="Solid 风格组件组合", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="函数组件只执行一次；Props 惰性透传；Dynamic 切换页面；Switch/Match 分支", type="info", font_size=13),
            SizedBox(height=16),
            Text(text="1  Props 惰性透传（父 setup 不重跑）", font_size=18, bold=True),
            SizedBox(height=8),
            Counter(label=live_label, initial=0),
            SizedBox(height=6),
            Row(
                children=[
                    Button(text="切换主题", on_click=lambda: set_theme("深色" if theme() == "浅色" else "浅色")),
                ]
            ),
            SizedBox(height=16),
            Text(text="2  Dynamic 页面切换", font_size=18, bold=True),
            SizedBox(height=8),
            Row(
                children=[
                    Button(text="计数页", on_click=lambda: set_page("counter")),
                    SizedBox(width=8),
                    Button(text="文本页", on_click=lambda: set_page("text")),
                ]
            ),
            SizedBox(height=8),
            Dynamic(component=current_page),
            SizedBox(height=16),
            Text(text="3  Switch + Match", font_size=18, bold=True),
            SizedBox(height=8),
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
            status_switch,
        ],
        spacing=6,
    )


if __name__ == "__main__":
    render(app, title="Solid 风格组件组合（函数组件 + Dynamic + Switch）", width=880, height=900)
