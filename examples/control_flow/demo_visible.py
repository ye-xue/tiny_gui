"""
Visible 可见性控制组件完整功能演示

Visible 组件类似 Vue 的 v-show，通过 visible 属性控制子组件的显示/隐藏。
与 Show (v-if) 不同，Visible 不会销毁子组件，只是隐藏它们，保留组件状态。

演示内容：
  1. 基础可见性控制 - 布尔值切换
  2. 保留组件状态 - 与 Show 的关键区别
  3. 多个子组件的可见性控制
  4. 频繁切换场景 - Visible 的优势
  5. 运行时切换静态/响应式值 - when 属性支持动态切换
  6. Show vs Visible 选择指南
"""
from tiny_gui.ui.control_flow import Visible, Show
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider, ListView
from tiny_gui.core import create_signal, create_computed


def create_demo_window():
    show_flag, set_show_flag = create_signal(True)
    visible_flag, set_visible_flag = create_signal(True)
    counter, set_counter = create_signal(0)
    show_counter, set_show_counter = create_signal(0)
    visible_counter, set_visible_counter = create_signal(0)
    panel_visible, set_panel_visible = create_signal(True)
    tooltip_visible, set_tooltip_visible = create_signal(False)

    # 运行时切换演示：静态值与响应式值之间切换
    runtime_flag, set_runtime_flag = create_signal(True)
    runtime_text = create_computed(lambda: "运行时响应式内容" if runtime_flag() else "已隐藏")
    use_reactive, set_use_reactive = create_signal(False)
    runtime_when_display = create_computed(
        lambda: "when = runtime_flag (响应式)" if use_reactive() else "when = True (静态)"
    )

    btn_visible_flag = create_computed(lambda: "隐藏内容" if visible_flag() else "显示内容")
    status_text = create_computed(lambda: f"状态: {'可见' if visible_flag() else '隐藏'}")
    status_type = create_computed(lambda: "success" if visible_flag() else "info")

    btn_show_flag = create_computed(lambda: "隐藏 Visible" if show_flag() else "显示 Visible")
    btn_counter = create_computed(lambda: "隐藏 Show" if counter() > 0 else "显示 Show")
    counter_gt0 = create_computed(lambda: counter() > 0)

    visible_counter_text = create_computed(
        lambda: f"Visible 计数器: {visible_counter()} (隐藏后恢复仍保留)"
    )
    show_counter_text = create_computed(
        lambda: f"Show 计数器: {show_counter()} (隐藏后重建会重置)"
    )

    btn_panel = create_computed(lambda: "隐藏面板" if panel_visible() else "显示面板")
    btn_toggle_reactive = create_computed(
        lambda: "切换为静态值" if use_reactive() else "切换为响应式值"
    )

    # 运行时切换演示用的 Visible 组件，需在按钮回调中引用
    runtime_visible = Visible(
        when=True,
        child=Text(text=runtime_text, type="primary", font_size=16),
    )

    def toggle_reactive():
        if not use_reactive():
            runtime_visible.when = runtime_flag
            set_use_reactive(True)
        else:
            runtime_visible.when = True
            set_use_reactive(False)

    content = Column(
        children=[
            Text(text="Visible 可见性控制组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="类似 Vue 的 v-show，隐藏而非销毁，保留组件状态", type="info", font_size=14),
            SizedBox(height=30),

            Text(text="1  基础可见性控制", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="通过按钮切换 Visible 的 when 条件", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text=btn_visible_flag,
                        on_click=lambda: set_visible_flag(not visible_flag()),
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
            Visible(
                when=visible_flag,
                child=Text(text="这段文字由 Visible 控制，隐藏时仍然存在", type="success", font_size=16),
            ),
            SizedBox(height=30),

            Text(text="2  保留组件状态 (与 Show 对比)", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Visible 隐藏时保留状态，Show 隐藏时销毁状态", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="Visible +1", on_click=lambda: set_visible_counter(visible_counter() + 1)),
                    SizedBox(width=10),
                    Button(text="Show +1", on_click=lambda: set_show_counter(show_counter() + 1)),
                ]
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Button(
                        text=btn_show_flag,
                        on_click=lambda: set_show_flag(not show_flag()),
                    ),
                    SizedBox(width=10),
                    Button(
                        text=btn_counter,
                        on_click=lambda: set_counter(0 if counter() > 0 else 1),
                    ),
                ]
            ),
            SizedBox(height=10),
            Visible(
                when=show_flag,
                child=Text(
                    text=visible_counter_text,
                    type="success",
                    font_size=16,
                ),
            ),
            Show(
                when=counter_gt0,
                child=Text(
                    text=show_counter_text,
                    type="warning",
                    font_size=16,
                ),
            ),
            SizedBox(height=10),
            Text(text="提示：先增加计数，再隐藏，再显示，观察计数是否保留", type="info", font_size=12),
            SizedBox(height=30),

            Text(text="3  多个子组件", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Visible 可以同时控制多个子组件的可见性", type="info", font_size=12),
            SizedBox(height=15),
            Button(
                text=btn_panel,
                on_click=lambda: set_panel_visible(not panel_visible()),
            ),
            SizedBox(height=10),
            Visible(
                when=panel_visible,
                children=[
                    Text(text="面板内容 - 第一行", type="info", font_size=16),
                    SizedBox(height=5),
                    Text(text="面板内容 - 第二行", type="success", font_size=16),
                    SizedBox(height=5),
                    Text(text="面板内容 - 第三行", type="warning", font_size=16),
                ]
            ),
            SizedBox(height=30),

            Text(text="4  频繁切换场景", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Visible 适合频繁切换的场景，因为不需要重建组件", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="显示提示", on_click=lambda: set_tooltip_visible(True)),
                    SizedBox(width=10),
                    Button(text="隐藏提示", on_click=lambda: set_tooltip_visible(False)),
                ]
            ),
            SizedBox(height=10),
            Visible(
                when=tooltip_visible,
                child=Text(text="这是一个提示信息，频繁显示/隐藏建议使用 Visible", type="warning", font_size=16),
            ),
            SizedBox(height=30),

            Text(text="5  运行时切换静态/响应式值", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="when 属性支持运行时在静态值与响应式值之间切换", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(
                        text=btn_toggle_reactive,
                        on_click=toggle_reactive,
                    ),
                    SizedBox(width=10),
                    Text(text=runtime_when_display, type="info", font_size=14),
                ]
            ),
            SizedBox(height=10),
            Row(
                children=[
                    Button(text="切换响应式值", on_click=lambda: set_runtime_flag(not runtime_flag())),
                ]
            ),
            SizedBox(height=10),
            runtime_visible,
            SizedBox(height=30),

            Text(text="6  Show vs Visible 选择指南", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="Show (v-if): 条件为 false 时销毁组件，适合条件很少变化的场景", type="info", font_size=14),
            SizedBox(height=5),
            Text(text="Visible (v-show): 条件为 false 时仅隐藏，适合频繁切换的场景", type="success", font_size=14),
            SizedBox(height=5),
            Text(text="需要保留组件状态 → Visible", type="warning", font_size=14),
            SizedBox(height=5),
            Text(text="需要完全销毁资源 → Show", type="danger", font_size=14),
        ],
        spacing=10,
    )

    window = Window(
        title="Visible 可见性控制组件演示",
        width=800,
        height=1000,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Visible 可见性控制组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基础可见性控制 - 布尔值切换")
    print("  2. 保留组件状态 - 与 Show 的关键区别")
    print("  3. 多个子组件的可见性控制")
    print("  4. 频繁切换场景 - Visible 的优势")
    print("  5. 运行时切换静态/响应式值")
    print("  6. Show vs Visible 选择指南")
    print()
    print("提示：Visible (v-show) 隐藏时不销毁组件，保留状态")
    print("      Show (v-if) 隐藏时销毁组件，重新创建时状态重置")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
