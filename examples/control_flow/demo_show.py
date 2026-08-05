"""
Show 条件渲染组件完整功能演示

Show 组件类似 Vue 的 v-if，根据条件动态显示/隐藏子组件。
当条件为 false 时，子组件会被销毁；条件为 true 时，子组件会被重新创建。

演示内容：
  1. 基础条件渲染 - 布尔值控制
  2. 响应式条件渲染 - Signal getter 控制
  3. 多个子组件的条件渲染
  4. 嵌套 Show 组件
  5. 动态内容切换
"""

from tiny_gui.ui.control_flow import Show
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider, ListView
from tiny_gui.core import create_signal, create_computed


def create_demo_window():
    show_flag, set_show_flag = create_signal(False)
    count, set_count = create_signal(0)
    show_details, set_show_details = create_signal(False)
    show_nested, set_show_nested = create_signal(False)
    inner_flag, set_inner_flag = create_signal(True)
    toggle_text, set_toggle_text = create_signal(True)

    status_text = create_computed(lambda: f"状态: {'显示' if show_flag() else '隐藏'}")
    status_type = create_computed(lambda: "success" if show_flag() else "info")
    count_text = create_computed(lambda: f"计数: {count()}")
    count_gt0_text = create_computed(lambda: f"计数大于 0，当前值: {count()}")
    count_gte5 = create_computed(lambda: count() >= 5)
    count_gt0 = create_computed(lambda: count() > 0)
    count_eq0 = create_computed(lambda: count() == 0)
    not_toggle = create_computed(lambda: not toggle_text())

    btn_show_flag = create_computed(lambda: "隐藏详情" if show_flag() else "显示详情")
    btn_show_details = create_computed(lambda: "隐藏" if show_details() else "显示详细信息")
    btn_show_nested = create_computed(lambda: "隐藏外层" if show_nested() else "显示外层")
    btn_inner_flag = create_computed(lambda: "隐藏内层" if inner_flag() else "显示内层")

    content = Column(
        children=[
            Text(text="Show 条件渲染组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="类似 Vue 的 v-if，条件为 false 时销毁子组件", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  基础条件渲染", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过按钮切换 Show 的 when 条件，观察内容出现/消失", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text=btn_show_flag,
                        on_click=lambda: set_show_flag(not show_flag()),
                    ),
                    SizedBox(width=10),
                    Text(
                        text=status_text,
                        type=status_type,
                        font_size=14,
                    ),
                ]
            ),
            SizedBox(height=10),
            Show(
                when=show_flag,
                builder=lambda: Text(text="这是被 Show 控制的内容，条件为 true 时显示", type="success", font_size=16),
            ),
            SizedBox(height=30),
            Text(text="2  响应式条件渲染", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Show 绑定 Signal getter，数据变化时自动更新 UI", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="+1", on_click=lambda: set_count(count() + 1)),
                    SizedBox(width=10),
                    Button(text="重置", on_click=lambda: set_count(0)),
                    SizedBox(width=10),
                    Text(text=count_text, font_size=16),
                ]
            ),
            SizedBox(height=10),
            Show(
                when=count_gt0,
                builder=lambda: Text(
                    text=count_gt0_text,
                    type="warning",
                    font_size=16,
                ),
            ),
            Show(
                when=count_gte5,
                builder=lambda: Text(text="计数已达到 5 以上！", type="danger", font_size=16),
            ),
            Show(
                when=count_eq0,
                builder=lambda: Text(text="计数为 0，请点击 +1 增加", type="info", font_size=16),
            ),
            SizedBox(height=30),
            Text(text="3  多个子组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Show 可以同时控制多个子组件的显示/隐藏", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text=btn_show_details,
                on_click=lambda: set_show_details(not show_details()),
            ),
            SizedBox(height=10),
            Show(
                when=show_details,
                builder=lambda: Column(
                    children=[
                        Text(text="第一条详细信息", type="success", font_size=16),
                        SizedBox(height=5),
                        Text(text="第二条详细信息", type="info", font_size=16),
                        SizedBox(height=5),
                        Text(text="第三条详细信息", type="warning", font_size=16),
                    ],
                ),
            ),
            SizedBox(height=30),
            Text(text="4  嵌套 Show", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Show 可以嵌套使用，实现多层条件渲染", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text=btn_show_nested,
                        on_click=lambda: set_show_nested(not show_nested()),
                    ),
                    SizedBox(width=10),
                    Button(
                        text=btn_inner_flag,
                        on_click=lambda: set_inner_flag(not inner_flag()),
                    ),
                ]
            ),
            SizedBox(height=10),
            Show(
                when=show_nested,
                builder=lambda: Column(
                    children=[
                        Text(text="外层 Show 内容", type="info", font_size=16),
                        SizedBox(height=5),
                        Show(
                            when=inner_flag,
                            builder=lambda: Text(text="内层 Show 内容（需要外层和内层都为 true）", type="success", font_size=14),
                        ),
                    ],
                ),
            ),
            SizedBox(height=30),
            Text(text="5  动态内容切换", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="配合多个 Show 实现内容切换效果", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="显示 A", on_click=lambda: set_toggle_text(True)),
                    SizedBox(width=10),
                    Button(text="显示 B", on_click=lambda: set_toggle_text(False)),
                ]
            ),
            SizedBox(height=10),
            Show(
                when=toggle_text,
                builder=lambda: Text(text="内容 A - 这是第一段内容", type="primary", font_size=18, bold=True),
            ),
            Show(
                when=not_toggle,
                builder=lambda: Text(text="内容 B - 这是第二段内容", type="danger", font_size=18, bold=True),
            ),
        ],
        spacing=10,
    )

    window = Window(
        title="Show 条件渲染组件演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Show 条件渲染组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础条件渲染 - 布尔值控制")
    print("  2. 响应式条件渲染 - Signal getter 控制")
    print("  3. 多个子组件的条件渲染")
    print("  4. 嵌套 Show 组件")
    print("  5. 动态内容切换")
    print()
    print("提示：Show (v-if) 条件为 false 时销毁子组件")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
