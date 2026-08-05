"""
Match 多分支条件渲染组件完整功能演示

Match 组件类似 Vue 的 v-if/v-elif/v-else，根据多个条件选择一个分支显示。
支持响应式 Signal/Computed getter 作为条件，也支持普通布尔值。

演示内容：
  1. 模拟加载状态 - loading/success/error
  2. 主题切换 - 多分支选择
  3. 成绩等级 - 四个分支 + else 默认分支
  4. else 默认分支
"""

import random
import time

from tiny_gui.core import create_computed, create_signal, run_in_background
from tiny_gui.ui import Button, Column, ListView, Row, SizedBox, Text, Window
from tiny_gui.ui.control_flow import Match


def create_demo_window():
    status, set_status = create_signal("loading")
    theme, set_theme = create_signal("light")
    score, set_score = create_signal(0)

    is_loading = create_computed(lambda: status() == "loading")
    is_success = create_computed(lambda: status() == "success")
    is_error = create_computed(lambda: status() == "error")

    is_light = create_computed(lambda: theme() == "light")
    is_dark = create_computed(lambda: theme() == "dark")
    is_auto = create_computed(lambda: theme() == "auto")

    is_low = create_computed(lambda: score() < 60)
    is_pass = create_computed(lambda: 60 <= score() < 80)
    is_good = create_computed(lambda: 80 <= score() < 90)
    is_excellent = create_computed(lambda: score() >= 90)

    status_text = create_computed(lambda: f"当前状态: {status()}")
    theme_text = create_computed(lambda: f"当前主题: {theme()}")
    score_text = create_computed(lambda: f"分数: {score()}")
    is_perfect = create_computed(lambda: score() == 100)
    is_zero = create_computed(lambda: score() == 0)

    def simulate_loading():
        set_status("loading")

        def load():
            time.sleep(2)
            return "success" if random.random() > 0.3 else "error"

        run_in_background(
            fn=load,
            on_complete=set_status,
        )

    content = Column(
        children=[
            Text(text="Match 多分支条件渲染组件完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="类似 Vue 的 v-if/v-elif/v-else，多条件分支选择", type="info", font_size=14),
            SizedBox(height=30),
            Text(text="1  模拟加载状态", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="根据 loading/success/error 状态显示不同内容", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="模拟加载", on_click=simulate_loading),
                    SizedBox(width=10),
                    Button(text="设为成功", on_click=lambda: set_status("success")),
                    SizedBox(width=10),
                    Button(text="设为失败", on_click=lambda: set_status("error")),
                ]
            ),
            SizedBox(height=10),
            Match(
                cases=[
                    (is_loading, lambda: Text(text="加载中，请稍候...", type="info", font_size=18)),
                    (is_success, lambda: Text(text="加载成功！", type="success", font_size=18)),
                    (is_error, lambda: Text(text="加载失败，请重试", type="danger", font_size=18)),
                ]
            ),
            SizedBox(height=10),
            Text(text=status_text, font_size=14, type="info"),
            SizedBox(height=30),
            Text(text="2  主题切换", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="根据选择的主题显示不同提示", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="浅色", on_click=lambda: set_theme("light")),
                    SizedBox(width=10),
                    Button(text="深色", on_click=lambda: set_theme("dark")),
                    SizedBox(width=10),
                    Button(text="自动", on_click=lambda: set_theme("auto")),
                ]
            ),
            SizedBox(height=10),
            Match(
                cases=[
                    (is_light, lambda: Text(text="浅色模式 - 适合明亮环境", type="info", font_size=16)),
                    (is_dark, lambda: Text(text="深色模式 - 适合暗光环境", type="success", font_size=16)),
                    (is_auto, lambda: Text(text="自动模式 - 跟随系统设置", type="warning", font_size=16)),
                ]
            ),
            SizedBox(height=10),
            Text(text=theme_text, font_size=14, type="info"),
            SizedBox(height=30),
            Text(text="3  成绩等级", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="四个分支 + else 默认分支", type="info", font_size=12),
            SizedBox(height=15),
            Row(
                children=[
                    Button(text="-10", on_click=lambda: set_score(max(0, score() - 10))),
                    SizedBox(width=10),
                    Text(text=score_text, font_size=18, bold=True),
                    SizedBox(width=10),
                    Button(text="+10", on_click=lambda: set_score(min(100, score() + 10))),
                    SizedBox(width=10),
                    Button(text="随机", on_click=lambda: set_score(__import__("random").randint(0, 100))),
                ]
            ),
            SizedBox(height=10),
            Match(
                cases=[
                    (is_excellent, lambda: Text(text="优秀 (>=90)", type="success", font_size=18, bold=True)),
                    (is_good, lambda: Text(text="良好 (80-89)", type="primary", font_size=18, bold=True)),
                    (is_pass, lambda: Text(text="及格 (60-79)", type="warning", font_size=18, bold=True)),
                    (is_low, lambda: Text(text="不及格 (<60)", type="danger", font_size=18, bold=True)),
                    (None, lambda: Text(text="未知等级", type="info", font_size=18)),
                ]
            ),
            SizedBox(height=30),
            Text(text="4  else 默认分支", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="使用 None 作为条件表示 else 分支，当其他条件都不满足时显示", type="info", font_size=12),
            SizedBox(height=15),
            Match(
                cases=[
                    (is_perfect, lambda: Text(text="满分！太厉害了！", type="success", font_size=18, bold=True)),
                    (is_zero, lambda: Text(text="零分...需要努力！", type="danger", font_size=18, bold=True)),
                    (None, lambda: Text(text="既不是满分也不是零分", type="info", font_size=16)),
                ]
            ),
        ],
        spacing=10,
    )

    window = Window(
        title="Match 多分支条件渲染组件演示",
        width=800,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )

    simulate_loading()
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Match 多分支条件渲染组件完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 模拟加载状态 - loading/success/error")
    print("  2. 主题切换 - 多分支选择")
    print("  3. 成绩等级 - 四个分支 + else")
    print("  4. else 默认分支 - None 条件")
    print()
    print("提示：Match (v-if/v-elif/v-else) 只显示匹配的第一个分支")
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
