"""
图表组件模块
包含用于数据可视化的图表组件

参考 Chart.js 接口设计，支持 8 种图表类型：
    Chart(type="line", data=[10, 20, 30], labels=["A", "B", "C"])
    Chart(type="bar", data=[10, 20, 30], labels=["A", "B", "C"])
    Chart(type="pie", data=[30, 20, 50], labels=["A", "B", "C"])
    Chart(type="doughnut", data=[30, 20, 50], labels=["A", "B", "C"])
    Chart(type="radar", data=[30, 20, 50], labels=["A", "B", "C"])
    Chart(type="polarArea", data=[30, 20, 50], labels=["A", "B", "C"])
    Chart(type="scatter", datasets=[{"data": [{"x": 1, "y": 2}]}])
    Chart(type="bubble", datasets=[{"data": [{"x": 1, "y": 2, "r": 5}]}])
"""

from .chart import (
    Chart,
    CHART_LINE, CHART_BAR, CHART_PIE, CHART_DOUGHNUT,
    CHART_RADAR, CHART_POLAR_AREA, CHART_SCATTER, CHART_BUBBLE,
)

__all__ = [
    'Chart',
    'CHART_LINE', 'CHART_BAR', 'CHART_PIE', 'CHART_DOUGHNUT',
    'CHART_RADAR', 'CHART_POLAR_AREA', 'CHART_SCATTER', 'CHART_BUBBLE',
]
