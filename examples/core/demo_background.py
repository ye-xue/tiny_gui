"""
后台任务示例

展示如何使用 run_in_background 在后台线程执行耗时操作，
完成后将结果安全地投递回主线程更新 UI。

核心原则：
- 后台线程只做数据计算，不操作 UI 组件
- UI 更新通过 on_complete 回调在主线程执行
- 支持取消、错误处理、优先级
"""

import time
import random
from tiny_gui import (
    create_signal, run_in_background, BackgroundTask, TaskPriority
)
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider
from tiny_gui.ui.enums import ComponentType


def demo_basic():
    """示例 1: 基本用法 - 后台执行，结果回主线程"""

    status, set_status = create_signal("就绪")
    result, set_result = create_signal("")

    def on_fetch():
        set_status("加载中...")
        set_result("")

        def fetch_data():
            time.sleep(2)
            return f"数据加载完成！随机数: {random.randint(1, 100)}"

        run_in_background(
            fn=fetch_data,
            on_complete=lambda data: (set_status("完成"), set_result(data)),
            on_error=lambda e: (set_status("失败"), set_result(str(e))),
            event_loop=window.event_loop,
        )

    window = Window(
        title="run_in_background - 基本用法",
        width=500,
        height=300,
        children=[
            Column(
                padding=30,
                spacing=16,
                children=[
                    Text(text="后台任务 - 基本用法", font_size=20, bold=True),
                    Divider(),
                    Text(text=status, font_size=16),
                    Text(text=result, font_size=14),
                    SizedBox(height=10),
                    Button(
                        text="获取数据（模拟 2 秒）",
                        type=ComponentType.PRIMARY,
                        on_click=on_fetch,
                    ),
                ]
            )
        ]
    )
    window.run()


def demo_cancel():
    """示例 2: 取消任务 - 协作式取消"""

    status, set_status = create_signal("就绪")
    progress, set_progress = create_signal(0)
    _task_holder = [None]

    def on_start():
        set_status("处理中...")
        set_progress(0)

        def long_task(task):
            for i in range(1, 101):
                if task.is_cancelled():
                    return None
                time.sleep(0.05)
            return "全部处理完成！"

        def on_complete(data):
            if data is not None:
                set_status("完成")
                set_progress(100)
            else:
                set_status("已取消")

        task = run_in_background(
            fn=lambda t: long_task(t),
            on_complete=on_complete,
            event_loop=window.event_loop,
            pass_task=True,
        )
        _task_holder[0] = task

        def update_progress():
            if _task_holder[0] and not _task_holder[0].is_done:
                current = progress()
                if current < 95:
                    set_progress(current + 1)
                from tiny_gui.core import timer_manager
                timer_manager.set_timer(update_progress, 100)

        update_progress()

    def on_cancel():
        if _task_holder[0]:
            _task_holder[0].cancel()
            set_status("正在取消...")

    window = Window(
        title="run_in_background - 取消任务",
        width=500,
        height=300,
        children=[
            Column(
                padding=30,
                spacing=16,
                children=[
                    Text(text="后台任务 - 取消任务", font_size=20, bold=True),
                    Divider(),
                    Text(text=status, font_size=16),
                    Text(text=lambda: f"进度: {progress()}%", font_size=14),
                    SizedBox(height=10),
                    Row(
                        spacing=12,
                        children=[
                            Button(
                                text="开始任务（5 秒）",
                                type=ComponentType.PRIMARY,
                                on_click=on_start,
                            ),
                            Button(
                                text="取消",
                                type=ComponentType.DANGER,
                                on_click=on_cancel,
                            ),
                        ]
                    ),
                ]
            )
        ]
    )
    window.run()


def demo_error_handling():
    """示例 3: 错误处理"""

    status, set_status = create_signal("就绪")
    error_msg, set_error_msg = create_signal("")

    def on_success_task():
        set_status("执行中...")
        set_error_msg("")
        run_in_background(
            fn=lambda: (time.sleep(1), "成功！")[1],
            on_complete=lambda r: (set_status("成功"), set_error_msg(r)),
            event_loop=window.event_loop,
        )

    def on_fail_task():
        set_status("执行中...")
        set_error_msg("")
        run_in_background(
            fn=lambda: (_ for _ in ()).throw(ValueError("模拟的错误")),
            on_complete=lambda r: (set_status("成功"), set_error_msg(r)),
            on_error=lambda e: (set_status("失败"), set_error_msg(f"错误: {e}")),
            event_loop=window.event_loop,
        )

    def on_random_task():
        set_status("执行中...")
        set_error_msg("")

        def risky_task():
            time.sleep(1.5)
            if random.random() > 0.5:
                return "随机成功！"
            raise RuntimeError("随机失败！")

        run_in_background(
            fn=risky_task,
            on_complete=lambda r: (set_status("成功"), set_error_msg(r)),
            on_error=lambda e: (set_status("失败"), set_error_msg(f"错误: {e}")),
            event_loop=window.event_loop,
        )

    window = Window(
        title="run_in_background - 错误处理",
        width=500,
        height=350,
        children=[
            Column(
                padding=30,
                spacing=16,
                children=[
                    Text(text="后台任务 - 错误处理", font_size=20, bold=True),
                    Divider(),
                    Text(text=status, font_size=16),
                    Text(text=error_msg, font_size=14),
                    SizedBox(height=10),
                    Text(text="点击按钮测试不同场景：", font_size=13),
                    Row(
                        spacing=12,
                        children=[
                            Button(
                                text="成功任务",
                                type=ComponentType.SUCCESS,
                                on_click=on_success_task,
                            ),
                            Button(
                                text="失败任务",
                                type=ComponentType.DANGER,
                                on_click=on_fail_task,
                            ),
                            Button(
                                text="随机结果",
                                type=ComponentType.WARNING,
                                on_click=on_random_task,
                            ),
                        ]
                    ),
                ]
            )
        ]
    )
    window.run()


def demo_task_state():
    """示例 4: 任务状态查询"""

    log, set_log = create_signal("等待操作...")
    _task_holder = [None]

    def on_start():
        set_log("任务运行中...")

        def slow_task():
            time.sleep(3)
            return "任务结果"

        task = run_in_background(
            fn=slow_task,
            on_complete=lambda r: set_log(f"完成: {r}"),
            on_error=lambda e: set_log(f"失败: {e}"),
            event_loop=window.event_loop,
        )
        _task_holder[0] = task

    def on_check_state():
        task = _task_holder[0]
        if task is None:
            set_log("还没有创建任务")
            return
        state = task.state
        is_done = task.is_done
        if task.state == BackgroundTask.COMPLETED:
            set_log(f"状态: {state} | 结果: {task.result}")
        elif task.state == BackgroundTask.FAILED:
            set_log(f"状态: {state} | 错误: {task.error}")
        else:
            set_log(f"状态: {state} | 是否完成: {is_done}")

    window = Window(
        title="run_in_background - 任务状态",
        width=500,
        height=300,
        children=[
            Column(
                padding=30,
                spacing=16,
                children=[
                    Text(text="后台任务 - 状态查询", font_size=20, bold=True),
                    Divider(),
                    Text(text=log, font_size=14),
                    SizedBox(height=10),
                    Row(
                        spacing=12,
                        children=[
                            Button(
                                text="启动任务（3 秒）",
                                type=ComponentType.PRIMARY,
                                on_click=on_start,
                            ),
                            Button(
                                text="查询状态",
                                type=ComponentType.INFO,
                                on_click=on_check_state,
                            ),
                        ]
                    ),
                ]
            )
        ]
    )
    window.run()


if __name__ == "__main__":
    import sys

    demos = {
        "1": ("基本用法", demo_basic),
        "2": ("取消任务", demo_cancel),
        "3": ("错误处理", demo_error_handling),
        "4": ("任务状态", demo_task_state),
    }

    print("=" * 60)
    print("run_in_background 后台任务示例")
    print("=" * 60)
    for key, (name, _) in demos.items():
        print(f"  {key}. {name}")
    print()

    choice = input("选择示例编号 (1-4): ").strip()
    if choice in demos:
        demos[choice][1]()
    else:
        print("运行默认示例: 基本用法")
        demo_basic()
