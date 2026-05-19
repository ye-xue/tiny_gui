#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Console 控制台组件完整功能演示
展示不同格式文字写入、选择复制、滚动条、自动滚动等效果
"""

from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider, Container, Console
from tiny_gui.ui.enums import ComponentType, ScrollbarMode
from tiny_gui.core.timer_manager import timer_manager


def create_demo_window():
    console = Console(
        max_lines=500,
        selectable=True,
        scrollbar_mode=ScrollbarMode.THUMB_ONLY,
    )

    auto_writing_state = {"running": False, "timer_id": None, "count": 0}

    def do_auto_write():
        auto_writing_state["count"] += 1
        idx = auto_writing_state["count"]
        colors = ["#409EFF", "#67C23A", "#E6A23C", "#F56C6C", "#909399", "#FF6B9D", "#00D4AA"]
        color = colors[idx % len(colors)]
        console.write(
            text=f"[{idx}] 这是第 {idx} 条自动写入的日志消息，颜色随机变化，支持选择复制和滚动查看",
            color=color,
            bold=(idx % 3 == 0),
        )

    def start_auto_write():
        if auto_writing_state["running"]:
            return
        auto_writing_state["running"] = True
        auto_writing_state["count"] = 0

        def schedule_next():
            if not auto_writing_state["running"]:
                return
            do_auto_write()
            auto_writing_state["timer_id"] = timer_manager.set_timer(
                callback=schedule_next,
                interval_ms=200,
            )

        auto_writing_state["timer_id"] = timer_manager.set_timer(
            callback=schedule_next,
            interval_ms=500,
        )

    def stop_auto_write():
        auto_writing_state["running"] = False
        if auto_writing_state["timer_id"]:
            timer_manager.kill_timer(auto_writing_state["timer_id"])
            auto_writing_state["timer_id"] = None

    def write_success_log():
        console.write(text="[SUCCESS] 操作执行成功！", type=ComponentType.SUCCESS, bold=True)

    def write_warning_log():
        console.write(text="[WARNING] 磁盘空间不足，请及时清理", type=ComponentType.WARNING)

    def write_error_log():
        console.write(text="[ERROR] 连接失败：ConnectionRefusedError: [Errno 61]", type=ComponentType.DANGER, bold=True)

    def write_info_log():
        console.write(text="[INFO] 服务已启动，监听端口 8080", type=ComponentType.INFO)

    def write_primary_log():
        console.write(text="[PRIMARY] 正在加载配置...", type=ComponentType.PRIMARY, bold=True)

    def write_custom_color_log():
        console.write(text="[CUSTOM] 自定义紫色文字", color="#9B59B6", bold=True, font_size=15)

    def write_mixed_batch():
        console.write(text="─── 批量写入开始 ───", type=ComponentType.INFO, bold=True)
        console.write(text="  > 正在初始化环境...", type=ComponentType.DEFAULT)
        console.write(text="  > 检查依赖项...", type=ComponentType.DEFAULT)
        console.write(text="  > 依赖项检查通过", type=ComponentType.SUCCESS)
        console.write(text="  > 下载资源包 (1/3)...", type=ComponentType.PRIMARY)
        console.write(text="  > 下载资源包 (2/3)...", type=ComponentType.PRIMARY)
        console.write(text="  > 下载资源包 (3/3)...", type=ComponentType.PRIMARY)
        console.write(text="  > 所有资源包下载完成", type=ComponentType.SUCCESS, bold=True)
        console.write(text="─── 批量写入完成 ───", type=ComponentType.INFO, bold=True)

    def clear_console():
        console.clear()

    def scroll_to_end():
        console.scroll_to_bottom()

    controls = Column(
        children=[
            Text(text="Console 控制台组件演示", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="模拟控制台风格的文字输出 | 支持不同格式混排 | 选择复制 | 自动滚动", type="info", font_size=13),
            SizedBox(height=15),

            Row(
                children=[
                    Button(text="启动自动写入", type="primary", size="small",
                           on_click=lambda: start_auto_write()),
                    SizedBox(width=8),
                    Button(text="停止自动写入", type="warning", size="small",
                           on_click=lambda: stop_auto_write()),
                    SizedBox(width=20),
                    Button(text="清空", type="danger", size="small",
                           on_click=lambda: clear_console()),
                    SizedBox(width=8),
                    Button(text="滚到底部", type="info", size="small",
                           on_click=lambda: scroll_to_end()),
                ]
            ),
            SizedBox(height=15),

            Divider(),
            SizedBox(height=12),

            Text(text="手动写入日志（不同格式）", font_size=14, bold=True),
            SizedBox(height=8),

            Row(
                children=[
                    Button(text="SUCCESS", type="success", size="small",
                           on_click=lambda: write_success_log()),
                    SizedBox(width=6),
                    Button(text="WARNING", type="warning", size="small",
                           on_click=lambda: write_warning_log()),
                    SizedBox(width=6),
                    Button(text="ERROR", type="danger", size="small",
                           on_click=lambda: write_error_log()),
                    SizedBox(width=6),
                    Button(text="INFO", type="info", size="small",
                           on_click=lambda: write_info_log()),
                    SizedBox(width=6),
                    Button(text="PRIMARY", type="primary", size="small",
                           on_click=lambda: write_primary_log()),
                    SizedBox(width=6),
                    Button(text="自定义颜色", type="default", size="small",
                           on_click=lambda: write_custom_color_log()),
                ]
            ),
            SizedBox(height=10),

            Row(
                children=[
                    Button(text="批量写入多条日志", type="primary", size="small",
                           on_click=lambda: write_mixed_batch()),
                ]
            ),
        ],
        spacing=0,
    )

    content = Column(
        children=[
            controls,
            SizedBox(height=15),
            Container(
                child=console,
                width=750,
                height=400,
                color="#1E1E1E",
                border_radius=4,
            ),
            SizedBox(height=10),
            Text(text="提示：鼠标选择文字后 Ctrl+C 可复制 | 点击/选择/滚动可暂停自动滚动 | 滚到底部恢复自动跟踪",
                 type="info", font_size=12),
        ],
        spacing=0,
        padding=20,
    )

    window = Window(
        title="Console 控制台组件演示",
        width=820,
        height=680,
        children=[
            content,
        ],
    )
    return window


if __name__ == "__main__":
    print("=" * 70)
    print("Console 控制台组件演示")
    print("=" * 70)
    print()
    print("演示内容：")
    print("  1. 自动滚动 - 新内容自动滚到底部")
    print("  2. 手动滚动 - 点击/选择/滚轮暂停自动跟踪")
    print("  3. 不同格式写入 - 颜色/粗体/字体大小混排")
    print("  4. 文本选择 - 鼠标拖选 + Ctrl+C 复制")
    print("  5. 批量写入 - 一次性写入多条日志")
    print()
    print("=" * 70)
    print()

    window = create_demo_window()
    window.run()
