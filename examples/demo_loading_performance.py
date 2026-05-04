#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
性能测试 - 20个带Loading状态的Button
测试大量loading按钮的性能表现
"""

import sys
import os
import time

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox, Divider, ListView


def create_performance_test_window():
    """创建性能测试窗口 - 20个带loading状态的按钮"""
    
    performance_data = {}
    
    # 记录开始时间
    overall_start = time.time()
    performance_data['overall_start'] = overall_start
    
    # ========== 阶段1: 创建Loading按钮 ==========
    t1 = time.time()
    loading_buttons = []
    for i in range(20):
        btn = Button(
            text=f"Loading {i+1}", 
            type="primary", 
            loading=True,
            size="small" if i % 3 == 0 else "default" if i % 3 == 1 else "large"
        )
        loading_buttons.append(btn)
    t2 = time.time()
    performance_data['create_loading_buttons'] = t2 - t1
    print(f"[性能] 创建20个Loading按钮: {(t2-t1)*1000:.2f}ms")
    
    # ========== 阶段2: 创建普通按钮 ==========
    t3 = time.time()
    normal_buttons = []
    for i in range(5):
        btn = Button(
            text=f"Normal {i+1}", 
            type="default"
        )
        normal_buttons.append(btn)
    t4 = time.time()
    performance_data['create_normal_buttons'] = t4 - t3
    print(f"[性能] 创建5个普通按钮: {(t4-t3)*1000:.2f}ms")
    
    # ========== 阶段3: 构建UI组件树 ==========
    t5 = time.time()
    
    # 构建UI
    content = Column(
        children=[
            # 标题
            Text(text="⚡ 性能测试 - 20个Loading按钮", font_size=24, bold=True),
            SizedBox(height=5),
            Text(text="测试大量loading状态按钮的性能表现", type="info", font_size=14),
            SizedBox(height=10),
            Text(text=f"组件创建耗时: {performance_data['create_loading_buttons']*1000:.2f}ms", type="success", font_size=12),
            SizedBox(height=20),
            
            # 分隔线
            Divider(),
            SizedBox(height=15),
            
            # Loading按钮区域
            Text(text="🔄 20个Loading按钮（不同尺寸）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="所有按钮都处于loading状态，显示旋转动画", type="info", font_size=12),
            SizedBox(height=15),
            
            # 将20个loading按钮分组显示，每行5个
            Row(
                children=[
                    loading_buttons[0], loading_buttons[1], loading_buttons[2], loading_buttons[3], loading_buttons[4]
                ],
                spacing=10
            ),
            SizedBox(height=10),
            Row(
                children=[
                    loading_buttons[5], loading_buttons[6], loading_buttons[7], loading_buttons[8], loading_buttons[9]
                ],
                spacing=10
            ),
            SizedBox(height=10),
            Row(
                children=[
                    loading_buttons[10], loading_buttons[11], loading_buttons[12], loading_buttons[13], loading_buttons[14]
                ],
                spacing=10
            ),
            SizedBox(height=10),
            Row(
                children=[
                    loading_buttons[15], loading_buttons[16], loading_buttons[17], loading_buttons[18], loading_buttons[19]
                ],
                spacing=10
            ),
            
            SizedBox(height=25),
            Divider(),
            SizedBox(height=15),
            
            # 普通按钮对比区域
            Text(text="✅ 5个普通按钮（对比组）", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="这些按钮处于正常状态，用于性能对比", type="info", font_size=12),
            SizedBox(height=15),
            
            Row(
                children=normal_buttons,
                spacing=10
            ),
            
            SizedBox(height=25),
            Divider(),
            SizedBox(height=15),
            
            # 控制区域
            Text(text="🎮 控制面板", font_size=18, bold=True),
            SizedBox(height=10),
            Text(text="可以动态切换按钮状态来观察性能变化", type="info", font_size=12),
            SizedBox(height=15),
            
            Row(
                children=[
                    Button(text="全部停止Loading", type="danger", on_click=lambda: stop_all_loading(loading_buttons)),
                    SizedBox(width=10),
                    Button(text="全部开始Loading", type="primary", on_click=lambda: start_all_loading(loading_buttons)),
                    SizedBox(width=10),
                    Button(text="切换一半状态", type="warning", on_click=lambda: toggle_half_loading(loading_buttons)),
                ]
            ),
            
            SizedBox(height=20),
            Text(text="💡 提示：观察滚动流畅度和动画帧率来评估性能", type="info", font_size=12),
        ],
        spacing=10
    )
    t6 = time.time()
    performance_data['build_ui_tree'] = t6 - t5
    print(f"[性能] 构建UI组件树: {(t6-t5)*1000:.2f}ms")
    
    # ========== 阶段4: 创建窗口 ==========
    t7 = time.time()
    window = Window(
        title="性能测试 - 20个Loading按钮",
        width=1000,
        height=800,
        children=[
            ListView(padding=20, child=content),
        ]
    )
    t8 = time.time()
    performance_data['create_window'] = t8 - t7
    print(f"[性能] 创建Window对象: {(t8-t7)*1000:.2f}ms")
    
    # 计算总耗时
    total_time = t8 - overall_start
    performance_data['total_creation_time'] = total_time
    print(f"[性能] 总创建耗时: {total_time*1000:.2f}ms")
    print(f"[性能] 平均每个Loading按钮: {total_time/20*1000:.2f}ms")
    print()
    
    # 存储性能数据到window对象，供后续使用
    window._perf_data = performance_data
    
    return window


def stop_all_loading(buttons):
    """停止所有按钮的loading状态"""
    t_start = time.time()
    for btn in buttons:
        btn.loading = False
        btn.text = btn.text.replace("Loading", "Stopped")
    t_end = time.time()
    elapsed = (t_end - t_start) * 1000
    print(f"[性能] 停止20个Loading动画: {elapsed:.2f}ms")
    print("所有按钮已停止loading")


def start_all_loading(buttons):
    """启动所有按钮的loading状态"""
    t_start = time.time()
    for btn in buttons:
        btn.loading = True
        btn.text = btn.text.replace("Stopped", "Loading")
    t_end = time.time()
    elapsed = (t_end - t_start) * 1000
    print(f"[性能] 启动20个Loading动画: {elapsed:.2f}ms")
    print("所有按钮已开始loading")


def toggle_half_loading(buttons):
    """切换一半按钮的loading状态"""
    t_start = time.time()
    half = len(buttons) // 2
    for i, btn in enumerate(buttons):
        if i < half:
            btn.loading = not btn.loading
            status = "Loading" if btn.loading else "Stopped"
            btn.text = f"Btn {i+1} {status}"
    t_end = time.time()
    elapsed = (t_end - t_start) * 1000
    print(f"[性能] 切换10个按钮Loading状态: {elapsed:.2f}ms")
    print(f"前{half}个按钮状态已切换")


if __name__ == "__main__":
    print("=" * 70)
    print("⚡ 性能测试 - 20个Loading按钮")
    print("=" * 70)
    print()
    print("📋 测试内容：")
    print("  • 20个同时处于loading状态的按钮")
    print("  • 不同尺寸的按钮混合使用")
    print("  • 实时旋转动画性能")
    print("  • 滚动流畅度测试")
    print()
    print("🎯 观察要点：")
    print("  • 动画是否流畅（有无卡顿）")
    print("  • CPU占用情况")
    print("  • 滚动时的帧率表现")
    print("  • 内存使用情况")
    print()
    print("=" * 70)
    print()
    
    # 记录整体运行时间
    run_start = time.time()
    
    window = create_performance_test_window()
    
    print("\n" + "=" * 70)
    print("📊 性能分析报告")
    print("=" * 70)
    perf = window._perf_data
    print(f"  创建20个Loading按钮:   {perf['create_loading_buttons']*1000:8.2f}ms  ({perf['create_loading_buttons']/perf['total_creation_time']*100:.1f}%)")
    print(f"  创建5个普通按钮:       {perf['create_normal_buttons']*1000:8.2f}ms  ({perf['create_normal_buttons']/perf['total_creation_time']*100:.1f}%)")
    print(f"  构建UI组件树:          {perf['build_ui_tree']*1000:8.2f}ms  ({perf['build_ui_tree']/perf['total_creation_time']*100:.1f}%)")
    print(f"  创建Window对象:        {perf['create_window']*1000:8.2f}ms  ({perf['create_window']/perf['total_creation_time']*100:.1f}%)")
    print(f"  {'─' * 50}")
    print(f"  总创建耗时:            {perf['total_creation_time']*1000:8.2f}ms")
    print(f"  平均每个Loading按钮:   {perf['total_creation_time']/20*1000:8.2f}ms")
    print("=" * 70)
    print()
    print("💡 提示：")
    print("  • 观察控制台输出的性能数据")
    print("  • 点击控制按钮查看动态切换的性能")
    print("  • 滚动窗口测试渲染性能")
    print()
    
    # ✅ 启用性能统计输出
    window.run(enable_perf_stats=True)
    
    run_end = time.time()
    print(f"\n[性能] 程序总运行时间: {(run_end - run_start)*1000:.2f}ms")
