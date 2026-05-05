#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Loading组件完整测试 - 验证自动动画启动
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from tiny_gui.ui import Window, Column, Row, Text, SizedBox, Button
from tiny_gui.ui.feedback import Spinner, SimpleLoading, DotLoading

# 创建测试内容
content = Column(children=[
    Text(text="Loading组件测试", font_size=20, bold=True),
    SizedBox(height=20),
    
    Text(text="Spinner (旋转加载)", font_size=14, bold=True),
    Row(children=[
        Spinner(size=20, color="#1890ff"),
        SizedBox(width=10),
        Spinner(size=30, color="#52c41a"),
        SizedBox(width=10),
        Spinner(size=40, color="#faad14"),
    ]),
    SizedBox(height=20),
    
    Text(text="SimpleLoading (闪烁加载)", font_size=14, bold=True),
    Row(children=[
        SimpleLoading(size=20, color="#1890ff"),
        SizedBox(width=10),
        SimpleLoading(size=30, color="#52c41a"),
        SizedBox(width=10),
        SimpleLoading(size=40, color="#faad14"),
    ]),
    SizedBox(height=20),
    
    Text(text="DotLoading (点阵加载)", font_size=14, bold=True),
    Row(children=[
        DotLoading(size=60, color="#1890ff"),
        SizedBox(width=10),
        DotLoading(size=80, color="#52c41a"),
    ]),
    SizedBox(height=20),
    
    Text(text="Button with Loading", font_size=14, bold=True),
    Row(children=[
        Button(text="加载中...", loading=True, size="small"),
        SizedBox(width=10),
        Button(text="加载中...", loading=True, size="default"),
        SizedBox(width=10),
        Button(text="加载中...", loading=True, size="large"),
    ]),
])

window = Window(
    title="Loading Components Test",
    width=600,
    height=500,
    children=[content]
)

print("✅ 所有Loading组件将在mount时自动启动动画")
print("✅ 无需手动调用 start_animation()")
window.run(enable_perf_stats=False)
