#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
后台任务完整功能演示

展示 run_in_background 的完整用法：
- 基本用法：后台执行，结果回主线程更新 UI
- 取消任务：协作式取消，实时进度更新
- 错误处理：捕获异常并显示
- 任务状态：查询任务生命周期状态
- CPU 密集型任务与 UI 响应性：后台计算时 UI 保持流畅

核心原则：
- 后台线程只做数据计算，不操作 UI 组件
- UI 更新通过 on_complete 回调在主线程执行
"""

import time
import random
import math
from tiny_gui import (
    create_signal, create_computed, run_in_background, BackgroundTask, TaskPriority
)
from tiny_gui.ui import (
    Window, Column, Row, Text, Button, SizedBox, Divider,
    ListView, Container, Spinner, Progress, SimpleLoading, DotLoading
)
from tiny_gui.ui.enums import ComponentType


def create_demo_window():
    # ==================== 示例 1：基本用法 ====================
    status1, set_status1 = create_signal("就绪")
    result1, set_result1 = create_signal("")

    def on_fetch():
        set_status1("加载中...")
        set_result1("")

        def fetch_data():
            time.sleep(2)
            return f"数据加载完成！随机数: {random.randint(1, 100)}"

        run_in_background(
            fn=fetch_data,
            on_complete=lambda data: (set_status1("完成"), set_result1(data)),
            on_error=lambda e: (set_status1("失败"), set_result1(str(e))),
        )

    loading1 = create_computed(lambda: status1() == "加载中...")

    # ==================== 示例 2：取消任务 ====================
    status2, set_status2 = create_signal("就绪")
    progress2, set_progress2 = create_signal(0)
    _task_holder = [None]

    def on_start():
        set_status2("处理中...")
        set_progress2(0)

        def long_task(task):
            for i in range(1, 101):
                if task.is_cancelled():
                    return None
                time.sleep(0.05)
            return "全部处理完成！"

        def on_complete(data):
            if data is not None:
                set_status2("完成")
                set_progress2(100)
            else:
                set_status2("已取消")

        task = run_in_background(
            fn=lambda t: long_task(t),
            on_complete=on_complete,
            pass_task=True,
        )
        _task_holder[0] = task

        def update_progress():
            if _task_holder[0] and not _task_holder[0].is_done:
                current = progress2()
                if current < 95:
                    set_progress2(current + 1)
                from tiny_gui.core import timer_manager
                timer_manager.set_timer(update_progress, 100)

        update_progress()

    def on_cancel():
        if _task_holder[0]:
            _task_holder[0].cancel()
            set_status2("正在取消...")

    loading2 = create_computed(lambda: status2() == "处理中...")

    # ==================== 示例 3：错误处理 ====================
    status3, set_status3 = create_signal("就绪")
    error3, set_error3 = create_signal("")

    def on_success():
        set_status3("执行中...")
        set_error3("")
        run_in_background(
            fn=lambda: (time.sleep(1), "操作成功！")[1],
            on_complete=lambda r: (set_status3("成功"), set_error3(r)),
            on_error=lambda e: (set_status3("失败"), set_error3(str(e))),
        )

    def on_fail():
        set_status3("执行中...")
        set_error3("")
        run_in_background(
            fn=lambda: (_ for _ in ()).throw(ValueError("模拟的后台任务错误")),
            on_complete=lambda r: (set_status3("成功"), set_error3(r)),
            on_error=lambda e: (set_status3("失败"), set_error3(f"错误: {e}")),
        )

    def on_random():
        set_status3("执行中...")
        set_error3("")

        def risky_task():
            time.sleep(1.5)
            if random.random() > 0.5:
                return "随机成功！"
            raise RuntimeError("随机失败！")

        run_in_background(
            fn=risky_task,
            on_complete=lambda r: (set_status3("成功"), set_error3(r)),
            on_error=lambda e: (set_status3("失败"), set_error3(f"错误: {e}")),
        )

    loading3 = create_computed(lambda: status3() == "执行中...")

    # ==================== 示例 4：任务状态查询 ====================
    status4, set_status4 = create_signal("等待操作...")
    is_running4, set_running4 = create_signal(False)
    _task_holder2 = [None]

    def on_start_state():
        set_status4("任务运行中...")
        set_running4(True)
        _task_holder2[0] = run_in_background(
            fn=lambda: (time.sleep(3), "任务结果数据")[1],
            on_complete=lambda r: (set_status4(f"完成: {r}"), set_running4(False)),
            on_error=lambda e: (set_status4(f"失败: {e}"), set_running4(False)),
        )

    def on_check_state():
        task = _task_holder2[0]
        if task is None:
            set_status4("还没有创建任务")
            return
        state_map = {
            BackgroundTask.PENDING: "等待中",
            BackgroundTask.RUNNING: "运行中",
            BackgroundTask.COMPLETED: "已完成",
            BackgroundTask.CANCELLED: "已取消",
            BackgroundTask.FAILED: "已失败",
        }
        cn_state = state_map.get(task.state, task.state)
        if task.state == BackgroundTask.COMPLETED:
            set_status4(f"状态: {cn_state} | 结果: {task.result}")
        elif task.state == BackgroundTask.FAILED:
            set_status4(f"状态: {cn_state} | 错误: {task.error}")
        else:
            set_status4(f"状态: {cn_state} | 是否完成: {task.is_done}")

    loading4 = create_computed(lambda: is_running4())

    # ==================== 示例 5：CPU 密集型任务与 UI 响应性 ====================
    status5, set_status5 = create_signal("就绪")
    cpu_progress, set_cpu_progress = create_signal(0)
    cpu_result, set_cpu_result = create_signal("")
    _task_holder5 = [None]

    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(math.sqrt(n)) + 1):
            if n % i == 0:
                return False
        return True

    def on_start_cpu():
        set_status5("计算中...")
        set_cpu_progress(0)
        set_cpu_result("")

        max_n = 500000

        def cpu_task(task=None):
            primes = []
            for i in range(2, max_n):
                if task and task.is_cancelled():
                    return None
                if is_prime(i):
                    primes.append(i)
                if i % 1000 == 0:
                    time.sleep(0.001)
            return primes

        task = run_in_background(
            fn=lambda t: cpu_task(t),
            on_complete=lambda primes: (
                set_status5("完成"),
                set_cpu_progress(100),
                set_cpu_result(f"找到 {len(primes)} 个质数（2~{max_n - 1}）"),
            ),
            on_error=lambda e: (set_status5("失败"), set_cpu_result(str(e))),
            pass_task=True,
        )
        _task_holder5[0] = task

        def update_cpu_progress():
            nonlocal task
            if task and not task.is_done:
                cur = cpu_progress()
                if cur < 95:
                    set_cpu_progress(cur + 0.7)
                from tiny_gui.core import timer_manager
                timer_manager.set_timer(update_cpu_progress, 100)

        update_cpu_progress()

    loading5 = create_computed(lambda: status5() == "计算中...")

    # ==================== 构建 UI ====================
    content = Column(
        children=[
            Text(text="run_in_background 后台任务完整演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="展示基本用法、取消任务、错误处理、状态查询、CPU 密集计算",
                 type="info", font_size=14),
            SizedBox(height=30),

            # ========== 示例 1：基本用法 ==========
            Text(text="1  基本用法 — 后台执行，结果回主线程", font_size=18, bold=True),
            SizedBox(height=8),
            Text(text="点击按钮模拟 2 秒的异步数据获取，完成后结果自动回主线程更新 UI",
                 type="info", font_size=12),
            SizedBox(height=12),
            Row(
                children=[
                    Spinner(
                        child=Button(
                            text="获取数据（模拟 2 秒）",
                            type=ComponentType.PRIMARY,
                            on_click=on_fetch,
                        ),
                        loading=loading1,
                        size=20,
                    ),
                    SizedBox(width=20),
                    Column(
                        children=[
                            Text(text=status1, font_size=14, bold=True),
                            SizedBox(height=4),
                            Text(text=result1, font_size=13),
                        ],
                        spacing=0,
                    ),
                ],
                cross_axis_align='center',
            ),
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),

            # ========== 示例 2：取消任务 ==========
            Text(text="2  取消任务 — 协作式取消 + 实时进度", font_size=18, bold=True),
            SizedBox(height=8),
            Text(text="后台任务通过 task.is_cancelled() 检查取消标志，主动退出",
                 type="info", font_size=12),
            SizedBox(height=12),
            Column(
                children=[
                    Row(
                        children=[
                            Text(text="任务状态：", font_size=13),
                            Text(text=status2, font_size=13, bold=True),
                        ],
                        spacing=4,
                        cross_axis_align='center',
                    ),
                    SizedBox(height=8),
                    Row(
                        children=[
                            Text(text="进度：", font_size=13),
                            Text(text=create_computed(lambda: f"{progress2():.0f}%"),
                                 font_size=13, bold=True),
                        ],
                        spacing=4,
                        cross_axis_align='center',
                    ),
                    SizedBox(height=4),
                    Progress(value=progress2, color="#409EFF"),
                    SizedBox(height=12),
                    Row(
                        spacing=12,
                        children=[
                            Spinner(
                                child=Button(
                                    text="开始任务（5 秒）",
                                    type=ComponentType.PRIMARY,
                                    on_click=on_start,
                                ),
                                loading=loading2,
                                size=18,
                            ),
                            Button(
                                text="取消",
                                type=ComponentType.DANGER,
                                on_click=on_cancel,
                            ),
                        ],
                    ),
                ],
                spacing=0,
            ),
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),

            # ========== 示例 3：错误处理 ==========
            Text(text="3  错误处理 — on_complete / on_error 分支", font_size=18, bold=True),
            SizedBox(height=8),
            Text(text="后台任务抛出的异常通过 on_error 回调安全地回到主线程",
                 type="info", font_size=12),
            SizedBox(height=12),
            Row(
                spacing=12,
                children=[
                    Column(
                        children=[
                            Text(text="当前状态：", font_size=13),
                            SizedBox(height=4),
                            Text(text=status3, font_size=14, bold=True),
                            SizedBox(height=4),
                            Text(text=error3, font_size=12),
                        ],
                        spacing=0,
                    ),
                ],
            ),
            SizedBox(height=10),
            Row(
                spacing=12,
                children=[
                    Spinner(
                        child=Button(
                            text="成功任务",
                            type=ComponentType.SUCCESS,
                            on_click=on_success,
                        ),
                        loading=loading3,
                        size=16,
                    ),
                    Spinner(
                        child=Button(
                            text="失败任务",
                            type=ComponentType.DANGER,
                            on_click=on_fail,
                        ),
                        loading=loading3,
                        size=16,
                    ),
                    Spinner(
                        child=Button(
                            text="随机结果",
                            type=ComponentType.WARNING,
                            on_click=on_random,
                        ),
                        loading=loading3,
                        size=16,
                    ),
                ],
            ),
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),

            # ========== 示例 4：任务状态查询 ==========
            Text(text="4  任务状态查询 — BackgroundTask 生命周期", font_size=18, bold=True),
            SizedBox(height=8),
            Text(text="PENDING → RUNNING → COMPLETED / CANCELLED / FAILED",
                 type="info", font_size=12),
            SizedBox(height=12),
            Row(
                spacing=12,
                children=[
                    Spinner(
                        child=Button(
                            text="启动任务（3 秒）",
                            type=ComponentType.PRIMARY,
                            on_click=on_start_state,
                        ),
                        loading=loading4,
                        size=18,
                    ),
                    Button(
                        text="查询状态",
                        type=ComponentType.INFO,
                        on_click=on_check_state,
                    ),
                ],
            ),
            SizedBox(height=8),
            Text(text=status4, font_size=13),
            SizedBox(height=30),
            Divider(),
            SizedBox(height=30),

            # ========== 示例 5：CPU 密集型任务与 UI 响应性 ==========
            Text(text="5  CPU 密集型任务与 UI 响应性", font_size=18, bold=True),
            SizedBox(height=8),
            Text(text="后台计算 500000 以内的所有质数。右侧 Spinner 持续旋转，",
                 type="info", font_size=12),
            Text(text="证明后台 CPU 密集计算不会阻塞 UI 渲染。",
                 type="info", font_size=12),
            SizedBox(height=12),
            Row(
                children=[
                    Column(
                        children=[
                            Row(
                                children=[
                                    Text(text="状态：", font_size=13),
                                    Text(text=status5, font_size=13, bold=True),
                                ],
                                spacing=4,
                                cross_axis_align='center',
                            ),
                            SizedBox(height=6),
                            Row(
                                children=[
                                    Text(text="进度：", font_size=13),
                                    Text(text=create_computed(
                                        lambda: f"{cpu_progress():.0f}%"),
                                        font_size=13, bold=True),
                                ],
                                spacing=4,
                                cross_axis_align='center',
                            ),
                            SizedBox(height=4),
                            Progress(value=cpu_progress, color="#E6A23C"),
                            SizedBox(height=8),
                            Text(text=cpu_result, font_size=12),
                            SizedBox(height=10),
                            Row(
                                spacing=12,
                                children=[
                                    Spinner(
                                        child=Button(
                                            text="开始质数计算",
                                            type=ComponentType.PRIMARY,
                                            on_click=on_start_cpu,
                                        ),
                                        loading=loading5,
                                        size=18,
                                    ),
                                ],
                            ),
                        ],
                        spacing=0,
                    ),
                    SizedBox(width=20),
                    Column(
                        children=[
                            Text(text="UI 响应性", font_size=12, bold=True),
                            SizedBox(height=4),
                            Text(text="这些加载指示器用于", font_size=11, type="info"),
                            Text(text="验证 UI 不卡顿：", font_size=11, type="info"),
                            SizedBox(height=6),
                            Row(
                                spacing=12,
                                cross_axis_align='center',
                                children=[
                                    Column(
                                        children=[
                                            Text(text="Spinner", font_size=10),
                                            SizedBox(height=4),
                                            SizedBox(width=24, height=24, child=Spinner(color="#409EFF")),
                                        ],
                                        spacing=0,
                                        cross_axis_align='center',
                                    ),
                                    Column(
                                        children=[
                                            Text(text="Simple", font_size=10),
                                            SizedBox(height=4),
                                            SizedBox(width=24, height=24, child=SimpleLoading(color="#67C23A")),
                                        ],
                                        spacing=0,
                                        cross_axis_align='center',
                                    ),
                                    Column(
                                        children=[
                                            Text(text="Dot", font_size=10),
                                            SizedBox(height=4),
                                            SizedBox(width=48, height=16, child=DotLoading(color="#E6A23C")),
                                        ],
                                        spacing=0,
                                        cross_axis_align='center',
                                    ),
                                ],
                            ),
                            SizedBox(height=8),
                            Text(text="点击上方按钮后",
                                 font_size=11, type="info"),
                            Text(text="观察加载动画是否",
                                 font_size=11, type="info"),
                            Text(text="仍在流畅运行",
                                 font_size=11, type="info"),
                        ],
                        spacing=1,
                        cross_axis_align='center',
                    ),
                ],
                cross_axis_align='start',
            ),
            SizedBox(height=30),
        ],
        spacing=0,
    )

    window = Window(
        title="run_in_background 后台任务完整演示",
        width=780,
        height=900,
        children=[
            ListView(padding=20, child=content),
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("run_in_background 后台任务完整演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 基本用法 — 后台执行，结果回主线程")
    print("  2. 取消任务 — 协作式取消 + 实时进度")
    print("  3. 错误处理 — on_complete / on_error 分支")
    print("  4. 任务状态查询 — BackgroundTask 生命周期")
    print("  5. CPU 密集型任务与 UI 响应性")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
