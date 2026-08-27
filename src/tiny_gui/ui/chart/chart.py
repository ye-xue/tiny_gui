"""
Chart 图表组件
参考 Chart.js 的接口设计，提供统一的图表入口
"""

import math
from typing import Any, Dict, List, Optional, Tuple, Union, cast

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ChartType
from ..feedback.tooltip import Tooltip

CHART_LINE = ChartType.LINE
CHART_BAR = ChartType.BAR
CHART_PIE = ChartType.PIE
CHART_DOUGHNUT = ChartType.DOUGHNUT
CHART_RADAR = ChartType.RADAR
CHART_POLAR_AREA = ChartType.POLAR_AREA
CHART_SCATTER = ChartType.SCATTER
CHART_BUBBLE = ChartType.BUBBLE


class Chart(Component):
    """
    统一图表组件（参考 Chart.js 接口设计）

    """

    DEFAULT_WIDTH = 400
    DEFAULT_HEIGHT = 250

    # ==================== 属性 ====================

    @property
    def type(self) -> ChartType:
        return self._type

    @type.setter
    def type(self, val: Union[ChartType, str]):
        self._type = self.convert_enum(val, ChartType)
        self.request_layout()

    @property
    def data(self) -> Optional[List]:
        return self._data

    @data.setter
    def data(self, val: Optional[List]):
        self._data = val
        self._rebuild_datasets()
        self.request_repaint()

    @property
    def datasets(self) -> List[Dict[str, Any]]:
        return self._datasets

    @datasets.setter
    def datasets(self, val: List[Dict[str, Any]]):
        self._datasets = val or []
        self.request_repaint()

    @property
    def labels(self) -> List[str]:
        return self._labels

    @labels.setter
    def labels(self, val: List[str]):
        self._labels = val or []
        self.request_repaint()

    @property
    def colors(self) -> List[Color]:
        return self._colors

    @colors.setter
    def colors(self, val: Optional[List[Color]]):
        # 仅接受 Color 实例列表；None 使用默认配色
        self._colors = self._default_colors() if val is None else list(val)
        self.request_repaint()

    @property
    def fill(self) -> bool:
        return self._fill

    @fill.setter
    def fill(self, val: bool):
        self._fill = val
        self.request_repaint()

    @property
    def smooth(self) -> bool:
        return self._smooth

    @smooth.setter
    def smooth(self, val: bool):
        self._smooth = val
        self.request_repaint()

    @property
    def show_dots(self) -> bool:
        return self._show_dots

    @show_dots.setter
    def show_dots(self, val: bool):
        self._show_dots = val
        self.request_repaint()

    @property
    def show_values(self) -> bool:
        return self._show_values

    @show_values.setter
    def show_values(self, val: bool):
        self._show_values = val
        self.request_repaint()

    @property
    def show_grid(self) -> bool:
        return self._show_grid

    @show_grid.setter
    def show_grid(self, val: bool):
        self._show_grid = val
        self.request_repaint()

    @property
    def show_labels(self) -> bool:
        return self._show_labels

    @show_labels.setter
    def show_labels(self, val: bool):
        self._show_labels = val
        self.request_repaint()

    @property
    def show_percent(self) -> bool:
        return self._show_percent

    @show_percent.setter
    def show_percent(self, val: bool):
        self._show_percent = val
        self.request_repaint()

    @property
    def line_width(self) -> float:
        return self._line_width

    @line_width.setter
    def line_width(self, val: float):
        self._line_width = val
        self.request_repaint()

    @property
    def bar_radius(self) -> float:
        return self._bar_radius

    @bar_radius.setter
    def bar_radius(self, val: float):
        self._bar_radius = val
        self.request_repaint()

    @property
    def inner_radius_ratio(self) -> float:
        return self._inner_radius_ratio

    @inner_radius_ratio.setter
    def inner_radius_ratio(self, val: float):
        self._inner_radius_ratio = val
        self.request_repaint()

    _grid_color: Optional[Color]

    @property
    def grid_color(self) -> Optional[Color]:
        return self._grid_color

    @grid_color.setter
    def grid_color(self, val: Optional[Color]):
        if getattr(self, "_grid_color", None) == val:
            return
        self._grid_color = val
        self.request_repaint()

    @property
    def effective_grid_color(self) -> Color:
        """最终生效的网格色（用户值优先于主题 border_secondary）。"""
        if self._grid_color is not None:
            return self._grid_color
        return theme_manager.current_theme.border_secondary

    @property
    def reference_lines(self) -> List[Dict[str, Any]]:
        return self._reference_lines

    @reference_lines.setter
    def reference_lines(self, val: List[Dict[str, Any]]):
        self._reference_lines = val or []
        self.request_repaint()

    @property
    def tooltip(self) -> bool:
        return self._tooltip

    @tooltip.setter
    def tooltip(self, val: bool):
        self._tooltip = val
        self.request_repaint()

    @property
    def legend(self) -> bool:
        return self._legend

    @legend.setter
    def legend(self, val: bool):
        self._legend = val
        self.request_repaint()

    @property
    def subtitle(self) -> str:
        return self._subtitle

    @subtitle.setter
    def subtitle(self, val: str):
        self._subtitle = val or ""
        self.request_layout()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, val: str):
        self._title = val or ""
        self.request_layout()

    @property
    def background_color(self) -> Optional[Color]:
        return self._background_color

    @background_color.setter
    def background_color(self, val: Optional[Color]):
        # 仅接受 Color 实例；None 表示无背景
        self._background_color = val
        self.request_repaint()

    @property
    def stacked(self) -> bool:
        return self._stacked

    @stacked.setter
    def stacked(self, val: bool):
        self._stacked = val
        self.request_repaint()

    @property
    def index_axis(self) -> str:
        return self._index_axis

    @index_axis.setter
    def index_axis(self, val: str):
        self._index_axis = val
        self.request_repaint()

    @property
    def scales(self) -> Dict[str, Any]:
        return self._scales

    @scales.setter
    def scales(self, val: Dict[str, Any]):
        self._scales = val or {}
        self.request_repaint()

    def __init__(
        self,
        type: Union[ChartType, str] = ChartType.LINE,
        data: Optional[List] = None,
        datasets: Optional[List[Dict[str, Any]]] = None,
        labels: Optional[List[str]] = None,
        colors: Optional[List[Color]] = None,
        fill: bool = False,
        smooth: bool = False,
        show_dots: bool = True,
        show_values: bool = False,
        show_grid: bool = True,
        show_labels: bool = True,
        show_percent: bool = True,
        line_width: float = 2.0,
        bar_radius: float = 2.0,
        inner_radius_ratio: float = 0.5,
        grid_color: Optional[Color] = None,
        reference_lines: Optional[List[Dict[str, Any]]] = None,
        tooltip: bool = True,
        legend: bool = True,
        title: str = "",
        subtitle: str = "",
        background_color: Optional[Color] = None,
        stacked: bool = False,
        index_axis: str = "x",
        scales: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        """
        Args:
            type: 图表类型（ChartType.LINE / BAR / PIE / DOUGHNUT / RADAR / POLAR_AREA / SCATTER / BUBBLE）
            data: 数据集（简化接口，用于单系列图表）
            datasets: 多系列数据集，每项包含 data, label, color 等
            labels: 数据标签列表
            colors: 颜色列表（自动循环使用，None 使用默认配色）
            fill: 是否填充面积（折线图）
            smooth: 是否使用平滑曲线（折线图）
            show_dots: 是否显示数据点
            show_values: 是否在数据点上显示数值
            show_grid: 是否显示网格线
            show_labels: 是否显示轴标签
            show_percent: 是否显示百分比（饼图/环形图）
            line_width: 折线宽度
            bar_radius: 柱状图圆角半径
            inner_radius_ratio: 环形图内径比例
            grid_color: 网格线颜色
            reference_lines: 参考线列表，每项包含 value, label, color 等（None 表示无参考线）
            tooltip: 是否启用悬浮提示
            legend: 是否显示图例
            title: 标题文字
            subtitle: 副标题文字
            background_color: 背景色（空字符串表示无背景）
            stacked: 是否堆叠（柱状图）
            index_axis: 索引轴方向（"x" 或 "y"）
            scales: 刻度配置，如 {"x": {"min": 0, "max": 100}}（None 表示自动刻度）
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)
        self.type = self.convert_enum(type, ChartType)
        self._datasets = []
        self.datasets = datasets or []
        self.data = data
        self.labels = labels or []
        self._colors = colors if colors is not None else self._default_colors()
        self.fill = fill
        self.smooth = smooth
        self.show_dots = show_dots
        self.show_values = show_values
        self.show_grid = show_grid
        self.show_labels = show_labels
        self.show_percent = show_percent
        self.line_width = line_width
        self.bar_radius = bar_radius
        self.inner_radius_ratio = inner_radius_ratio
        self._grid_color = grid_color
        self.reference_lines = reference_lines or []
        self.tooltip = tooltip
        self.legend = legend
        self.title = title
        self.subtitle = subtitle
        self.background_color = background_color
        self.stacked = stacked
        self.index_axis = index_axis
        self.scales = scales or {}
        self._rebuild_datasets()

        self._hover_point: Optional[Tuple[int, int]] = None
        self._hover_bar: Optional[Tuple[int, int]] = None
        self._hover_slice: Optional[int] = None
        self._tooltip_text = ""
        self._tooltip_x: float = 0
        self._tooltip_y: float = 0
        self._tooltip_visible = False

        self._chart_tooltip = Tooltip()
        self._chart_tooltip.parent = self

        self._cached_points: Dict[Tuple[int, int], Tuple[float, float]] = {}
        self._cached_bars: Dict[Tuple[int, int], Tuple[float, float, float, float]] = {}
        self._cached_pie_slices: Dict[int, Tuple[float, float]] = {}
        self._cached_radar_points: Dict[Tuple[int, int], Tuple[float, float]] = {}
        self._cached_scatter_points: Dict[Tuple[int, int], Tuple[float, float]] = {}
        self._cached_bubble_points: Dict[Tuple[int, int], Tuple[float, float, float]] = {}

        self.on(EventType.MOUSE_MOVE, self._on_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._on_mouse_leave)

    def _default_colors(self) -> List[Color]:
        """从主题色板动态派生 10 个默认图表色（切主题自动更新）。"""
        theme = theme_manager.current_theme
        return [
            theme.primary,      # 1
            theme.success,      # 2
            theme.warning,      # 3
            theme.error,        # 4
            theme.info,         # 5
            theme.primary_palette[5],   # primary[5] = hover
            theme.success_palette[5],   # success[5] = hover
            theme.warning_palette[5],   # warning[5] = hover
            theme.error_palette[5],     # error[5] = hover
            theme.info_palette[5],      # info[5] = hover
        ]

    # ==================== 数据处理 ====================

    def _rebuild_datasets(self):
        if self._data and not self._datasets:
            self._datasets = [{"data": list(self._data)}]

    def _get_series_data(self) -> List[List[float]]:
        return [ds.get("data", []) for ds in self._datasets]

    def _get_series_color(self, index: int) -> Color:
        if index < len(self._datasets):
            ds_color = self._datasets[index].get("color")
            if ds_color:
                return cast(Color, ds_color)
        return self._colors[index % len(self._colors)]

    def _get_series_name(self, index: int) -> str:
        if index < len(self._datasets):
            return str(self._datasets[index].get("label", ""))
        return ""

    def _get_point_color(self, series_index: int, point_index: int) -> Optional[Color]:
        if series_index < len(self._datasets):
            point_colors = self._datasets[series_index].get("point_colors", [])
            if point_index < len(point_colors) and point_colors[point_index]:
                return cast(Color, point_colors[point_index])
        return None

    def _get_bar_color(self, series_index: int, group_index: int) -> Optional[Color]:
        if series_index < len(self._datasets):
            bar_colors = self._datasets[series_index].get("bar_colors", [])
            if group_index < len(bar_colors) and bar_colors[group_index]:
                return cast(Color, bar_colors[group_index])
        return None

    def _get_slice_color(self, slice_index: int) -> Color:
        if self._datasets:
            slice_colors = self._datasets[0].get("slice_color", [])
            if slice_index < len(slice_colors) and slice_colors[slice_index]:
                return cast(Color, slice_colors[slice_index])
        return self._colors[slice_index % len(self._colors)]

    def _get_xy_data(self) -> List[List[Any]]:
        return [ds.get("data", []) for ds in self._datasets]

    def _get_scale_config(self, axis: str) -> Dict[str, Any]:
        return cast(Dict[str, Any], self._scales.get(axis, {}))

    # ==================== 鼠标事件 ====================

    def _on_mouse_move(self, event):
        if not self._tooltip:
            return
        # 鼠标事件坐标为窗口绝对坐标；命中测试与 _cached_* 均为局部坐标
        abs_x, abs_y = self.get_absolute_position()
        mx, my = event.local_x, event.local_y

        if self._type in (ChartType.PIE, ChartType.DOUGHNUT):
            self._hit_test_pie(mx, my)
        elif self._type == ChartType.BAR:
            self._hit_test_bar(mx, my)
        elif self._type == ChartType.RADAR:
            self._hit_test_radar(mx, my)
        elif self._type == ChartType.POLAR_AREA:
            self._hit_test_polar(mx, my)
        elif self._type == ChartType.SCATTER:
            self._hit_test_scatter(mx, my)
        elif self._type == ChartType.BUBBLE:
            self._hit_test_bubble(mx, my)
        else:
            self._hit_test_line(mx, my)

        if self._tooltip_visible and self._tooltip_text:
            self._chart_tooltip.content = self._tooltip_text
            # Tooltip.show 需要窗口绝对坐标：局部 tooltip 位置 + 组件绝对偏移
            self._chart_tooltip.show(abs_x + self._tooltip_x, abs_y + self._tooltip_y)
        elif not self._tooltip_visible and self._chart_tooltip._visible_tooltip:
            self._chart_tooltip.hide()

    def _on_mouse_leave(self, event):
        if self._tooltip_visible:
            self._tooltip_visible = False
            self._hover_point = None
            self._hover_bar = None
            self._hover_slice = None
            self._chart_tooltip.hide()
            self.request_repaint()

    def _hit_test_line(self, local_x, local_y):
        hit_radius = 12.0
        best = None
        best_dist = hit_radius
        for (si, pi), (px, py) in self._cached_points.items():
            dist = math.dist((local_x, local_y), (px, py))
            if dist < best_dist:
                best_dist = dist
                best = (si, pi)
        old_hover = self._hover_point
        self._hover_point = best
        if best:
            si, pi = best
            series = self._get_series_data()
            if si < len(series) and pi < len(series[si]):
                val = series[si][pi]
                name = self._get_series_name(si)
                label = self._labels[pi] if pi < len(self._labels) else f"#{pi + 1}"
                parts = []
                if name:
                    parts.append(name)
                parts.append(f"{label}: {val}")
                self._tooltip_text = "\n".join(parts)
                px, py = self._cached_points[(si, pi)]
                self._tooltip_x = float(px)
                self._tooltip_y = float(py)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_point:
            self.request_repaint()

    def _hit_test_bar(self, local_x, local_y):
        best = None
        for (si, gi), (bx, by, bw, bh) in self._cached_bars.items():
            if bx <= local_x <= bx + bw and by <= local_y <= by + bh:
                best = (si, gi)
                break
        old_hover = self._hover_bar
        self._hover_bar = best
        if best:
            si, gi = best
            series = self._get_series_data()
            if si < len(series) and gi < len(series[si]):
                val = series[si][gi]
                name = self._get_series_name(si)
                label = self._labels[gi] if gi < len(self._labels) else f"#{gi + 1}"
                parts = []
                if name:
                    parts.append(name)
                parts.append(f"{label}: {val}")
                self._tooltip_text = "\n".join(parts)
                bx, by, bw, bh = self._cached_bars[(si, gi)]
                self._tooltip_x = float(bx + bw / 2)
                self._tooltip_y = float(by)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_bar:
            self.request_repaint()

    def _hit_test_pie(self, mx, my):
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area()
        cx = plot_x + plot_w / 2
        cy = plot_y + plot_h / 2
        dist = math.dist((mx, my), (cx, cy))
        radius = min(plot_w, plot_h) / 2 - 20
        if dist > radius:
            self._hover_slice = None
            self._tooltip_visible = False
            return
        if self._type == ChartType.DOUGHNUT:
            inner_r = radius * self._inner_radius_ratio
            if dist < inner_r:
                self._hover_slice = None
                self._tooltip_visible = False
                return
        angle = (math.degrees(math.atan2(my - cy, mx - cx)) + 90) % 360
        best = None
        for i, (start, sweep) in self._cached_pie_slices.items():
            start_norm = (start + 90) % 360
            if start_norm <= angle < start_norm + sweep:
                best = i
                break
        old_hover = self._hover_slice
        self._hover_slice = best
        if best is not None:
            data = self._datasets[0].get("data", []) if self._datasets else []
            total = sum(data) if data else 0
            if best < len(data) and total > 0:
                val = data[best]
                label = self._labels[best] if best < len(self._labels) else f"#{best + 1}"
                pct = (val / total) * 100
                self._tooltip_text = f"{label}: {val} ({pct:.1f}%)"
                self._tooltip_x = float(cx)
                self._tooltip_y = float(cy)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_slice:
            self.request_repaint()

    def _hit_test_radar(self, local_x, local_y):
        hit_radius = 12.0
        best = None
        best_dist = hit_radius
        for (si, pi), (px, py) in self._cached_radar_points.items():
            dist = math.dist((local_x, local_y), (px, py))
            if dist < best_dist:
                best_dist = dist
                best = (si, pi)
        old_hover = self._hover_point
        self._hover_point = best
        if best:
            si, pi = best
            series = self._get_series_data()
            if si < len(series) and pi < len(series[si]):
                val = series[si][pi]
                name = self._get_series_name(si)
                label = self._labels[pi] if pi < len(self._labels) else f"#{pi + 1}"
                parts = []
                if name:
                    parts.append(name)
                parts.append(f"{label}: {val}")
                self._tooltip_text = "\n".join(parts)
                px, py = self._cached_radar_points[(si, pi)]
                self._tooltip_x = float(px)
                self._tooltip_y = float(py)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_point:
            self.request_repaint()

    def _hit_test_polar(self, local_x, local_y):
        self._hit_test_pie(local_x, local_y)

    def _hit_test_scatter(self, local_x, local_y):
        hit_radius = 12.0
        best = None
        best_dist = hit_radius
        for (si, pi), (px, py) in self._cached_scatter_points.items():
            dist = math.dist((local_x, local_y), (px, py))
            if dist < best_dist:
                best_dist = dist
                best = (si, pi)
        old_hover = self._hover_point
        self._hover_point = best
        if best:
            si, pi = best
            xy_data = self._get_xy_data()
            if si < len(xy_data) and pi < len(xy_data[si]):
                pt = xy_data[si][pi]
                name = self._get_series_name(si)
                parts = []
                if name:
                    parts.append(name)
                parts.append(f"x: {pt.get('x', 0)}, y: {pt.get('y', 0)}")
                self._tooltip_text = "\n".join(parts)
                px, py = self._cached_scatter_points[(si, pi)]
                self._tooltip_x = float(px)
                self._tooltip_y = float(py)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_point:
            self.request_repaint()

    def _hit_test_bubble(self, local_x, local_y):
        best = None
        for (si, pi), (px, py, br) in self._cached_bubble_points.items():
            dist = math.dist((local_x, local_y), (px, py))
            if dist <= br:
                best = (si, pi)
                break
        old_hover = self._hover_point
        self._hover_point = best
        if best:
            si, pi = best
            xy_data = self._get_xy_data()
            if si < len(xy_data) and pi < len(xy_data[si]):
                pt = xy_data[si][pi]
                name = self._get_series_name(si)
                parts = []
                if name:
                    parts.append(name)
                parts.append(f"x: {pt.get('x', 0)}, y: {pt.get('y', 0)}, r: {pt.get('r', 0)}")
                self._tooltip_text = "\n".join(parts)
                px, py, _ = self._cached_bubble_points[(si, pi)]
                self._tooltip_x = float(px)
                self._tooltip_y = float(py)
                self._tooltip_visible = True
        else:
            self._tooltip_visible = False
        if old_hover != self._hover_point:
            self.request_repaint()

    # ==================== 布局 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._type in (ChartType.PIE, ChartType.DOUGHNUT, ChartType.RADAR, ChartType.POLAR_AREA):
            return (280, 280)
        return (self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    # ==================== 渲染入口 ====================

    def render(self, context: IGraphicsContext):
        self._cached_points.clear()
        self._cached_bars.clear()
        self._cached_pie_slices.clear()
        self._cached_radar_points.clear()
        self._cached_scatter_points.clear()
        self._cached_bubble_points.clear()

        # 绘制背景色
        if self._background_color is not None:
            # ✅ self._background_color 已是 Color 实例
            context.draw_rectangle(Rect(0, 0, self.width, self.height), fill_color=self._background_color, radius=4)

        if self._type in (ChartType.PIE, ChartType.DOUGHNUT):
            self._render_pie(context)
        elif self._type == ChartType.BAR:
            self._render_bar(context)
        elif self._type == ChartType.RADAR:
            self._render_radar(context)
        elif self._type == ChartType.POLAR_AREA:
            self._render_polar_area(context)
        elif self._type == ChartType.SCATTER:
            self._render_scatter(context)
        elif self._type == ChartType.BUBBLE:
            self._render_bubble(context)
        else:
            self._render_line(context)

        if self._legend and self._datasets:
            self._render_legend(context)
        if self._title:
            self._render_title(context)
        if self._subtitle:
            self._render_subtitle(context)

    # ==================== Tooltip ====================

    # 改用 Tooltip 组件（self._chart_tooltip），在 _on_mouse_move/_on_mouse_leave 中控制。

    # ==================== 图例 ====================

    def _render_legend(self, context):
        if not self._datasets:
            return
        if self._type in (ChartType.PIE, ChartType.DOUGHNUT, ChartType.POLAR_AREA):
            data = self._datasets[0].get("data", []) if self._datasets else []
            items = [
                (self._labels[i] if i < len(self._labels) else f"#{i + 1}", self._get_slice_color(i))
                for i in range(len(data))
            ]
        else:
            items = [
                (ds.get("label", f"系列{si + 1}"), self._get_series_color(si)) for si, ds in enumerate(self._datasets)
            ]
        if not items:
            return
        font = Font(size=11, weight=400)
        box_size = 10
        gap = 6
        item_gap = 16
        total_w = 0
        item_widths = []
        for label, _ in items:
            tw, _ = context.measure_text(label, font) if hasattr(context, "measure_text") else (len(label) * 7, 11)
            w = box_size + gap + tw + item_gap
            item_widths.append(w)
            total_w += w
        start_x = (self.width - total_w) / 2
        y = self.height - self._legend_offset() + 4
        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        text_color = theme_manager.current_theme.text_secondary
        x = start_x
        for i, (label, color) in enumerate(items):
            # ✅ color 已是 Color 实例（来自 _get_series_color / _get_slice_color）
            context.draw_rectangle(Rect(x, y, box_size, box_size), fill_color=color, radius=2)
            tw, th = context.measure_text(label, font) if hasattr(context, "measure_text") else (len(label) * 7, 11)
            context.draw_text(label, Rect(x + box_size + gap, y - 1, tw, th), font, text_color)
            x += item_widths[i]

    # ==================== 副标题 ====================

    def _render_subtitle(self, context):
        font = Font(size=11, weight=400)
        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        text_color = theme_manager.current_theme.text_secondary
        tw, th = (
            context.measure_text(self._subtitle, font)
            if hasattr(context, "measure_text")
            else (len(self._subtitle) * 7, 11)
        )
        y = self._title_offset() + 4
        context.draw_text(self._subtitle, Rect((self.width - tw) / 2, y, tw, th), font, text_color)

    # ==================== 标题 ====================

    def _render_title(self, context):
        font = Font(size=14, weight=700)
        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        text_color = theme_manager.current_theme.text
        tw, th = (
            context.measure_text(self._title, font) if hasattr(context, "measure_text") else (len(self._title) * 9, 14)
        )
        context.draw_text(self._title, Rect((self.width - tw) / 2, 4, tw, th), font, text_color)

    # ==================== 折线图 ====================

    def _render_line(self, context):
        series_list = self._get_series_data()
        if not series_list or not series_list[0]:
            return
        min_val, max_val = self._get_value_range(series_list)
        for ref in self._reference_lines:
            ref_val = ref.get("value", 0)
            min_val = min(min_val, ref_val)
            max_val = max(max_val, ref_val)
        ticks = self._nice_ticks(min_val, max_val)
        if ticks:
            min_val = ticks[0]
            max_val = ticks[-1]
        y_axis_width = self._calc_label_width([self._format_tick(t) for t in ticks])
        right_margin = self._calc_label_half_width(self._labels)
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area(y_axis_width, right_margin)
        if plot_w <= 0 or plot_h <= 0:
            return
        num_points = max(len(self._labels), max(len(s) for s in series_list)) if series_list else len(self._labels)
        self._draw_axes(context, plot_x, plot_y, plot_w, plot_h, min_val, max_val, ticks, num_points)
        val_range = max_val - min_val if max_val != min_val else 1
        for ref in self._reference_lines:
            self._render_reference_line(context, ref, plot_x, plot_y, plot_w, plot_h, min_val, val_range)
        for si, series in enumerate(series_list):
            # ✅ _get_series_color 已返回 Color 实例
            line_color = self._get_series_color(si)
            if len(series) < 1:
                continue
            points = self._calc_points(series, plot_x, plot_y, plot_w, plot_h, min_val, val_range, num_points)
            for pi, (px, py) in enumerate(points):
                self._cached_points[(si, pi)] = (px, py)
            if self._fill and len(points) >= 2:
                fill_color = line_color.with_alpha(50)
                path = context.create_path()
                path.move_to(points[0][0], plot_y + plot_h)
                if self._smooth and len(points) >= 3:
                    path.line_to(points[0][0], points[0][1])
                    for i in range(1, len(points)):
                        prev = points[i - 1]
                        curr = points[i]
                        cpx = (prev[0] + curr[0]) / 2
                        path.bezier_to(cpx, prev[1], cpx, curr[1], curr[0], curr[1])
                else:
                    for px, py in points:
                        path.line_to(px, py)
                path.line_to(points[-1][0], plot_y + plot_h)
                path.close()
                context.draw_path(path, fill_color=fill_color)
            if len(points) >= 2:
                if self._smooth and len(points) >= 3:
                    path = context.create_path()
                    path.move_to(points[0][0], points[0][1])
                    for i in range(1, len(points)):
                        prev = points[i - 1]
                        curr = points[i]
                        cpx = (prev[0] + curr[0]) / 2
                        path.bezier_to(cpx, prev[1], cpx, curr[1], curr[0], curr[1])
                    context.draw_path(path, border_color=line_color, border_width=self._line_width)
                else:
                    for i in range(len(points) - 1):
                        context.draw_line(
                            points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], line_color, self._line_width
                        )
            if self._show_values:
                val_font = Font(size=9, weight=400)
                # ✅ theme_manager.current_theme.X 已是 Color 实例
                axis_text_color = theme_manager.current_theme.text_secondary
                for pi, (px, py) in enumerate(points):
                    val = series[pi]
                    val_text = f"{val:.0f}" if val == int(val) else f"{val:.1f}"
                    tw, th = (
                        context.measure_text(val_text, val_font)
                        if hasattr(context, "measure_text")
                        else (len(val_text) * 6, 9)
                    )
                    context.draw_text(
                        val_text, Rect(px - tw / 2, py - th - 4, tw, th), val_font, axis_text_color
                    )
            if self._show_dots:
                dot_r = max(2, self._line_width + 1)
                bg_color = theme_manager.current_theme.bg_container
                for pi, (px, py) in enumerate(points):
                    pt_color = self._get_point_color(si, pi) or line_color
                    is_hovered = self._hover_point == (si, pi)
                    r = dot_r + 3 if is_hovered else dot_r
                    context.draw_ellipse(Rect(px - r, py - r, r * 2, r * 2), pt_color)
                    inner_r = max(1, r - 1.5)
                    context.draw_ellipse(
                        Rect(px - inner_r, py - inner_r, inner_r * 2, inner_r * 2), bg_color
                    )

    # ==================== 控制线 ====================

    def _render_reference_line(self, context, ref, plot_x, plot_y, plot_w, plot_h, min_val, val_range):
        ref_val = ref.get("value", 0)
        ref_label = ref.get("label", "")
        ref_color = ref.get("color", theme_manager.current_theme.error)
        ref_style = ref.get("style", "dashed")
        ref_width = ref.get("width", 1.5)
        ratio = (ref_val - min_val) / val_range
        y_pos = plot_y + plot_h - ratio * plot_h
        # ref_color 应为 Color 实例（默认 theme_manager.current_theme.error）
        ref_line_color = ref_color
        if ref_style == "dashed":
            x = plot_x
            while x < plot_x + plot_w:
                end_x = min(x + 6, plot_x + plot_w)
                context.draw_line(x, y_pos, end_x, y_pos, ref_line_color, ref_width)
                x += 10
        else:
            context.draw_line(plot_x, y_pos, plot_x + plot_w, y_pos, ref_line_color, ref_width)
        if ref_label:
            label_font = Font(size=10, weight=400)
            tw, th = (
                context.measure_text(ref_label, label_font)
                if hasattr(context, "measure_text")
                else (len(ref_label) * 7, 10)
            )
            context.draw_text(
                ref_label, Rect(plot_x + plot_w - tw - 4, y_pos - th - 4, tw, th), label_font, ref_line_color
            )

    # ==================== 柱状图 ====================

    def _render_bar(self, context):
        series_list = self._get_series_data()
        if not series_list or not series_list[0]:
            return
        horizontal = self._index_axis == "y"
        min_val, max_val = self._get_value_range(series_list, include_zero=True)
        for ref in self._reference_lines:
            ref_val = ref.get("value", 0)
            min_val = min(min_val, ref_val)
            max_val = max(max_val, ref_val)
        ticks = self._nice_ticks(min_val, max_val)
        if ticks:
            min_val = ticks[0]
            max_val = ticks[-1]
        if horizontal:
            y_axis_width = self._calc_label_width(self._labels)
            right_margin = self._calc_label_half_width([self._format_tick(t) for t in ticks])
        else:
            y_axis_width = self._calc_label_width([self._format_tick(t) for t in ticks])
            right_margin = self._calc_label_half_width(self._labels)
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area(y_axis_width, right_margin)
        if plot_w <= 0 or plot_h <= 0:
            return
        num_groups = max(len(self._labels), len(series_list[0])) if series_list else len(self._labels)
        if horizontal:
            self._draw_axes_horizontal(context, plot_x, plot_y, plot_w, plot_h, min_val, max_val, ticks, num_groups)
        else:
            self._draw_axes(context, plot_x, plot_y, plot_w, plot_h, min_val, max_val, ticks, num_groups)
        val_range = max_val - min_val if max_val != min_val else 1
        for ref in self._reference_lines:
            self._render_reference_line(context, ref, plot_x, plot_y, plot_w, plot_h, min_val, val_range)
        num_series = len(series_list)
        if self._stacked:
            self._render_bar_stacked(
                context, plot_x, plot_y, plot_w, plot_h, min_val, val_range, num_groups, num_series, series_list
            )
        else:
            self._render_bar_grouped(
                context,
                plot_x,
                plot_y,
                plot_w,
                plot_h,
                min_val,
                val_range,
                num_groups,
                num_series,
                series_list,
                horizontal,
            )

    def _render_bar_grouped(
        self,
        context,
        plot_x,
        plot_y,
        plot_w,
        plot_h,
        min_val,
        val_range,
        num_groups,
        num_series,
        series_list,
        horizontal,
    ):
        zero_y = plot_y + plot_h - ((0 - min_val) / val_range) * plot_h
        zero_x = plot_x + ((0 - min_val) / val_range) * plot_w
        if horizontal:
            group_height = plot_h / num_groups if num_groups > 0 else plot_h
            group_padding = group_height * 0.2
            bar_area = group_height - group_padding
            bar_h = bar_area / num_series * 0.9 if num_series > 1 else bar_area * 0.6
        else:
            group_width = plot_w / num_groups if num_groups > 0 else plot_w
            group_padding = group_width * 0.2
            bar_area = group_width - group_padding
            bar_w = bar_area / num_series * 0.9 if num_series > 1 else bar_area * 0.6
        for gi in range(num_groups):
            for si, series in enumerate(series_list):
                if gi >= len(series):
                    continue
                val = series[gi]
                # ✅ _get_bar_color / _get_series_color 已返回 Color 实例
                bar_color = self._get_bar_color(si, gi) or self._get_series_color(si)
                if horizontal:
                    bar_y = (
                        plot_y + gi * group_height + group_padding / 2 + si * (bar_h + bar_h * 0.11)
                        if num_series > 1
                        else plot_y + gi * group_height + group_height / 2 - bar_h / 2
                    )
                    val_ratio = (val - min_val) / val_range
                    bar_end_x = plot_x + val_ratio * plot_w
                    if val >= 0:
                        bar_rect = Rect(zero_x, bar_y, bar_end_x - zero_x, bar_h)
                    else:
                        bar_rect = Rect(bar_end_x, bar_y, zero_x - bar_end_x, bar_h)
                else:
                    bar_x = (
                        plot_x + gi * group_width + group_padding / 2 + si * (bar_w + bar_w * 0.11)
                        if num_series > 1
                        else plot_x + gi * group_width + group_width / 2 - bar_w / 2
                    )
                    val_ratio = (val - min_val) / val_range
                    bar_top_y = plot_y + plot_h - val_ratio * plot_h
                    if val >= 0:
                        bar_rect = Rect(bar_x, bar_top_y, bar_w, zero_y - bar_top_y)
                    else:
                        bar_rect = Rect(bar_x, zero_y, bar_w, bar_top_y - zero_y)
                is_hovered = self._hover_bar == (si, gi)
                if is_hovered:
                    # 通道加亮（保留原 +30 行为）
                    hover_color = Color(
                        min(255, bar_color.r + 30),
                        min(255, bar_color.g + 30),
                        min(255, bar_color.b + 30),
                    )
                    context.draw_rectangle(bar_rect, fill_color=hover_color, radius=self._bar_radius)
                else:
                    context.draw_rectangle(bar_rect, fill_color=bar_color, radius=self._bar_radius)
                self._cached_bars[(si, gi)] = (bar_rect.x, bar_rect.y, bar_rect.width, bar_rect.height)
                if self._show_values:
                    self._render_bar_value(context, val, bar_rect, horizontal)

    def _render_bar_stacked(
        self, context, plot_x, plot_y, plot_w, plot_h, min_val, val_range, num_groups, num_series, series_list
    ):
        stacked_max = [0.0] * num_groups
        stacked_min = [0.0] * num_groups
        for si, series in enumerate(series_list):
            for gi in range(min(num_groups, len(series))):
                val = series[gi]
                if val >= 0:
                    stacked_max[gi] += val
                else:
                    stacked_min[gi] += val
        all_stacked = stacked_max + stacked_min
        cur_min, cur_max = min_val, min_val + val_range
        if all_stacked:
            new_min = min(all_stacked)
            new_max = max(all_stacked)
            if new_min < cur_min or new_max > cur_max:
                cur_min = min(cur_min, new_min)
                cur_max = max(cur_max, new_max)
                ticks = self._nice_ticks(cur_min, cur_max)
                if ticks:
                    cur_min = ticks[0]
                    cur_max = ticks[-1]
                val_range = cur_max - cur_min if cur_max != cur_min else 1
                min_val = cur_min
        zero_y = plot_y + plot_h - ((0 - min_val) / val_range) * plot_h
        group_width = plot_w / num_groups if num_groups > 0 else plot_w
        bar_width = group_width * 0.6
        for gi in range(num_groups):
            bar_x = plot_x + gi * group_width + group_width / 2 - bar_width / 2
            pos_base_y = zero_y
            neg_base_y = zero_y
            for si, series in enumerate(series_list):
                if gi >= len(series):
                    continue
                val = series[gi]
                # ✅ _get_bar_color / _get_series_color 已返回 Color 实例
                bar_color = self._get_bar_color(si, gi) or self._get_series_color(si)
                if val >= 0:
                    bar_top_y = pos_base_y - (val / val_range) * plot_h
                    bar_rect = Rect(bar_x, bar_top_y, bar_width, pos_base_y - bar_top_y)
                    pos_base_y = bar_top_y
                else:
                    bar_bottom_y = neg_base_y + (abs(val) / val_range) * plot_h
                    bar_rect = Rect(bar_x, neg_base_y, bar_width, bar_bottom_y - neg_base_y)
                    neg_base_y = bar_bottom_y
                is_hovered = self._hover_bar == (si, gi)
                if is_hovered:
                    # 通道加亮（保留原 +30 行为）
                    hover_color = Color(
                        min(255, bar_color.r + 30),
                        min(255, bar_color.g + 30),
                        min(255, bar_color.b + 30),
                    )
                    context.draw_rectangle(bar_rect, fill_color=hover_color, radius=self._bar_radius)
                else:
                    context.draw_rectangle(bar_rect, fill_color=bar_color, radius=self._bar_radius)
                self._cached_bars[(si, gi)] = (bar_rect.x, bar_rect.y, bar_rect.width, bar_rect.height)
                if self._show_values and val != 0:
                    self._render_bar_value(context, val, bar_rect, False)

    def _render_bar_value(self, context, val, bar_rect, horizontal):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        axis_text_color = theme_manager.current_theme.text_secondary
        val_text = f"{val:.0f}" if val == int(val) else f"{val:.1f}"
        val_font = Font(size=9, weight=400)
        tw, th = (
            context.measure_text(val_text, val_font) if hasattr(context, "measure_text") else (len(val_text) * 6, 9)
        )
        if horizontal:
            val_x = bar_rect.x + bar_rect.width + 4 if val >= 0 else bar_rect.x - tw - 4
            val_rect = Rect(val_x, bar_rect.y + bar_rect.height / 2 - th / 2, tw, th)
        else:
            val_y = bar_rect.y - th - 2 if val >= 0 else bar_rect.y + bar_rect.height + 2
            val_rect = Rect(bar_rect.x + bar_rect.width / 2 - tw / 2, val_y, tw, th)
        context.draw_text(val_text, val_rect, val_font, axis_text_color)

    # ==================== 饼图 ====================

    def _render_pie(self, context):
        if not self._datasets:
            return
        data = self._datasets[0].get("data", [])
        if not data:
            return
        total = sum(data)
        if total <= 0:
            return
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area()
        cx = plot_x + plot_w / 2
        cy = plot_y + plot_h / 2
        radius = min(plot_w, plot_h) / 2 - 20
        if radius <= 0:
            return
        is_doughnut = self._type == ChartType.DOUGHNUT
        start_angle = -90
        self._cached_pie_slices.clear()
        for i, val in enumerate(data):
            if val <= 0:
                continue
            sweep = (val / total) * 360
            self._cached_pie_slices[i] = (start_angle, sweep)
            # ✅ _get_slice_color 已返回 Color 实例
            slice_color = self._get_slice_color(i)
            is_hovered = self._hover_slice == i
            offset = 6 if is_hovered else 0
            mid_rad = math.radians(start_angle + sweep / 2)
            draw_cx = cx + offset * math.cos(mid_rad)
            draw_cy = cy + offset * math.sin(mid_rad)
            path = context.create_path()
            path.move_to(draw_cx, draw_cy)
            path.arc_to(Rect(draw_cx - radius, draw_cy - radius, radius * 2, radius * 2), start_angle, sweep)
            path.close()
            context.draw_path(path, fill_color=slice_color)
            if self._show_labels or self._show_percent:
                mid_rad = math.radians(start_angle + sweep / 2)
                label_r = radius * 0.65 if not is_doughnut else radius * (1 + self._inner_radius_ratio) / 2 * 0.85
                lx = draw_cx + label_r * math.cos(mid_rad)
                ly = draw_cy + label_r * math.sin(mid_rad)
                label_parts = []
                if self._show_labels and i < len(self._labels):
                    label_parts.append(self._labels[i])
                if self._show_percent:
                    label_parts.append(f"{(val / total) * 100:.0f}%")
                if label_parts:
                    label_text = " ".join(label_parts)
                    label_font = Font(size=10, weight=700)
                    tw, th = (
                        context.measure_text(label_text, label_font)
                        if hasattr(context, "measure_text")
                        else (len(label_text) * 7, 10)
                    )
                    brightness = slice_color.r * 0.299 + slice_color.g * 0.587 + slice_color.b * 0.114
                    text_color = theme_manager.current_theme.white if brightness < 150 else theme_manager.current_theme.text
                    context.draw_text(label_text, Rect(lx - tw / 2, ly - th / 2, tw, th), label_font, text_color)
            if self._show_values:
                val_text = f"{val:.0f}" if val == int(val) else f"{val:.1f}"
                val_font = Font(size=9, weight=400)
                tw, th = (
                    context.measure_text(val_text, val_font)
                    if hasattr(context, "measure_text")
                    else (len(val_text) * 6, 9)
                )
                val_mid_rad = math.radians(start_angle + sweep / 2)
                vx = draw_cx + radius * 0.85 * math.cos(val_mid_rad)
                vy = draw_cy + radius * 0.85 * math.sin(val_mid_rad)
                brightness = slice_color.r * 0.299 + slice_color.g * 0.587 + slice_color.b * 0.114
                val_text_color = theme_manager.current_theme.white if brightness < 150 else theme_manager.current_theme.text
                context.draw_text(val_text, Rect(vx - tw / 2, vy - th / 2, tw, th), val_font, val_text_color)
            start_angle += sweep
        if is_doughnut:
            inner_r = radius * self._inner_radius_ratio
            # ✅ theme_manager.current_theme.bg_container 已是 Color 实例
            context.draw_ellipse(Rect(cx - inner_r, cy - inner_r, inner_r * 2, inner_r * 2), theme_manager.current_theme.bg_container)

    # ==================== 雷达图 ====================

    def _render_radar(self, context):
        series_list = self._get_series_data()
        if not series_list or not series_list[0]:
            return
        num_axes = len(self._labels)
        if num_axes < 3:
            return
        all_vals = [v for s in series_list for v in s]
        if not all_vals:
            return
        r_config = self._get_scale_config("r")
        max_val = r_config.get("max", max(all_vals))
        min_val = r_config.get("min", 0)
        val_range = max_val - min_val if max_val != min_val else 1
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area()
        cx = plot_x + plot_w / 2
        cy = plot_y + plot_h / 2
        radius = min(plot_w, plot_h) / 2 - 30
        if radius <= 0:
            return
        # ✅ self._grid_color / theme_manager.current_theme.X 已是 Color 实例
        grid_color = self.effective_grid_color
        axis_text_color = theme_manager.current_theme.text_secondary
        # 同心多边形网格
        num_rings = 5
        for ring in range(1, num_rings + 1):
            r = radius * ring / num_rings
            path = context.create_path()
            for j in range(num_axes):
                angle = math.radians(-90 + j * 360 / num_axes)
                px = cx + r * math.cos(angle)
                py = cy + r * math.sin(angle)
                if j == 0:
                    path.move_to(px, py)
                else:
                    path.line_to(px, py)
            path.close()
            context.draw_path(path, border_color=grid_color, border_width=0.5)
        # 轴线
        for j in range(num_axes):
            angle = math.radians(-90 + j * 360 / num_axes)
            context.draw_line(cx, cy, cx + radius * math.cos(angle), cy + radius * math.sin(angle), grid_color, 0.5)
        # 轴标签
        label_font = Font(size=10, weight=400)
        for j in range(num_axes):
            angle = math.radians(-90 + j * 360 / num_axes)
            lx = cx + (radius + 12) * math.cos(angle)
            ly = cy + (radius + 12) * math.sin(angle)
            label = self._labels[j] if j < len(self._labels) else f"#{j + 1}"
            tw, th = (
                context.measure_text(label, label_font) if hasattr(context, "measure_text") else (len(label) * 7, 10)
            )
            context.draw_text(label, Rect(lx - tw / 2, ly - th / 2, tw, th), label_font, axis_text_color)
        # 数据系列
        for si, series in enumerate(series_list):
            # ✅ _get_series_color 已返回 Color 实例
            line_color = self._get_series_color(si)
            points = []
            for j in range(min(num_axes, len(series))):
                angle = math.radians(-90 + j * 360 / num_axes)
                r = radius * (series[j] - min_val) / val_range
                px = cx + r * math.cos(angle)
                py = cy + r * math.sin(angle)
                points.append((px, py))
                self._cached_radar_points[(si, j)] = (px, py)
            if len(points) >= 3:
                fill_color = line_color.with_alpha(40)
                path = context.create_path()
                path.move_to(points[0][0], points[0][1])
                for px, py in points[1:]:
                    path.line_to(px, py)
                path.close()
                context.draw_path(path, fill_color=fill_color, border_color=line_color, border_width=self._line_width)
            if self._show_dots:
                dot_r = max(2, self._line_width + 1)
                bg_color = theme_manager.current_theme.bg_container
                for pi, (px, py) in enumerate(points):
                    pt_color = self._get_point_color(si, pi) or line_color
                    is_hovered = self._hover_point == (si, pi)
                    r = dot_r + 3 if is_hovered else dot_r
                    context.draw_ellipse(Rect(px - r, py - r, r * 2, r * 2), pt_color)
                    inner_r = max(1, r - 1.5)
                    context.draw_ellipse(
                        Rect(px - inner_r, py - inner_r, inner_r * 2, inner_r * 2), bg_color
                    )
            if self._show_values:
                val_font = Font(size=9, weight=400)
                # ✅ theme_manager.current_theme.X 已是 Color 实例
                axis_text_color = theme_manager.current_theme.text_secondary
                for j in range(min(num_axes, len(series))):
                    px, py = self._cached_radar_points.get((si, j), (0, 0))
                    val = series[j]
                    val_text = f"{val:.0f}" if val == int(val) else f"{val:.1f}"
                    tw, th = (
                        context.measure_text(val_text, val_font)
                        if hasattr(context, "measure_text")
                        else (len(val_text) * 6, 9)
                    )
                    context.draw_text(
                        val_text, Rect(px - tw / 2, py - th - 4, tw, th), val_font, axis_text_color
                    )

    # ==================== 极地图 ====================

    def _render_polar_area(self, context):
        if not self._datasets:
            return
        data = self._datasets[0].get("data", [])
        if not data:
            return
        total = sum(data)
        if total <= 0:
            return
        max_val = max(data)
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area()
        cx = plot_x + plot_w / 2
        cy = plot_y + plot_h / 2
        radius = min(plot_w, plot_h) / 2 - 20
        if radius <= 0:
            return
        # ✅ self._grid_color 已是 Color 实例
        grid_color = self.effective_grid_color
        # 同心圆网格
        for ring in range(1, 6):
            r = radius * ring / 5
            context.draw_ellipse(
                Rect(cx - r, cy - r, r * 2, r * 2), fill_color=Color(0, 0, 0, 0), border_color=grid_color
            )
        start_angle = -90.0
        self._cached_pie_slices.clear()
        for i, val in enumerate(data):
            if val <= 0:
                continue
            sweep = 360 / len(data)
            self._cached_pie_slices[i] = (start_angle, sweep)
            # ✅ _get_slice_color 已返回 Color 实例
            slice_base_color = self._get_slice_color(i)
            slice_color = slice_base_color.with_alpha(180)
            r = radius * (val / max_val) if max_val > 0 else 0
            is_hovered = self._hover_slice == i
            offset = 4 if is_hovered else 0
            mid_rad = math.radians(start_angle + sweep / 2)
            draw_cx = cx + offset * math.cos(mid_rad)
            draw_cy = cy + offset * math.sin(mid_rad)
            path = context.create_path()
            path.move_to(draw_cx, draw_cy)
            path.arc_to(Rect(draw_cx - r, draw_cy - r, r * 2, r * 2), start_angle, sweep)
            path.close()
            context.draw_path(path, fill_color=slice_color, border_color=slice_base_color, border_width=1.0)
            if self._show_labels and i < len(self._labels):
                mid_rad = math.radians(start_angle + sweep / 2)
                lx = draw_cx + r * 0.6 * math.cos(mid_rad)
                ly = draw_cy + r * 0.6 * math.sin(mid_rad)
                label_font = Font(size=10, weight=700)
                tw, th = (
                    context.measure_text(self._labels[i], label_font)
                    if hasattr(context, "measure_text")
                    else (len(self._labels[i]) * 7, 10)
                )
                brightness = slice_base_color.r * 0.299 + slice_base_color.g * 0.587 + slice_base_color.b * 0.114
                text_color = theme_manager.current_theme.white if brightness < 150 else theme_manager.current_theme.text
                context.draw_text(self._labels[i], Rect(lx - tw / 2, ly - th / 2, tw, th), label_font, text_color)
            if self._show_values:
                val_text = f"{val:.0f}" if val == int(val) else f"{val:.1f}"
                val_font = Font(size=9, weight=400)
                tw, th = (
                    context.measure_text(val_text, val_font)
                    if hasattr(context, "measure_text")
                    else (len(val_text) * 6, 9)
                )
                mid_rad = math.radians(start_angle + sweep / 2)
                vx = draw_cx + r * 0.8 * math.cos(mid_rad)
                vy = draw_cy + r * 0.8 * math.sin(mid_rad)
                brightness = slice_base_color.r * 0.299 + slice_base_color.g * 0.587 + slice_base_color.b * 0.114
                val_text_color = theme_manager.current_theme.white if brightness < 150 else theme_manager.current_theme.text
                context.draw_text(val_text, Rect(vx - tw / 2, vy - th / 2, tw, th), val_font, val_text_color)
            start_angle += sweep

    # ==================== 散点图 ====================

    def _render_scatter(self, context):
        xy_data_list = self._get_xy_data()
        if not xy_data_list or not xy_data_list[0]:
            return
        all_x, all_y = [], []
        for xy_data in xy_data_list:
            for pt in xy_data:
                if isinstance(pt, dict):
                    all_x.append(pt.get("x", 0))
                    all_y.append(pt.get("y", 0))
        if not all_x:
            return
        x_config = self._get_scale_config("x")
        y_config = self._get_scale_config("y")
        x_min = x_config.get("min", min(all_x))
        x_max = x_config.get("max", max(all_x))
        y_min = y_config.get("min", min(all_y))
        y_max = y_config.get("max", max(all_y))
        x_margin = (x_max - x_min) * 0.05 or 1
        y_margin = (y_max - y_min) * 0.05 or 1
        x_min -= x_margin
        x_max += x_margin
        y_min -= y_margin
        y_max += y_margin
        x_ticks = self._nice_ticks(x_min, x_max)
        y_ticks = self._nice_ticks(y_min, y_max)
        if x_ticks:
            x_min = x_ticks[0]
            x_max = x_ticks[-1]
        if y_ticks:
            y_min = y_ticks[0]
            y_max = y_ticks[-1]
        y_axis_width = self._calc_label_width([self._format_tick(t) for t in y_ticks])
        right_margin = self._calc_label_half_width([self._format_tick(t) for t in x_ticks])
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area(y_axis_width, right_margin)
        if plot_w <= 0 or plot_h <= 0:
            return
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        self._draw_xy_axes(context, plot_x, plot_y, plot_w, plot_h, x_min, x_max, y_min, y_max, x_ticks, y_ticks)
        for si, xy_data in enumerate(xy_data_list):
            # ✅ _get_series_color 已返回 Color 实例
            pt_color = self._get_series_color(si)
            for pi, pt in enumerate(xy_data):
                if not isinstance(pt, dict):
                    continue
                x_val, y_val = pt.get("x", 0), pt.get("y", 0)
                px = plot_x + ((x_val - x_min) / x_range) * plot_w
                py = plot_y + plot_h - ((y_val - y_min) / y_range) * plot_h
                self._cached_scatter_points[(si, pi)] = (px, py)
                is_hovered = self._hover_point == (si, pi)
                dot_r = 6 if is_hovered else 4
                context.draw_ellipse(Rect(px - dot_r, py - dot_r, dot_r * 2, dot_r * 2), pt_color)
                if self._show_values:
                    val_font = Font(size=9, weight=400)
                    # ✅ theme_manager.current_theme.X 已是 Color 实例
                    axis_text_color = theme_manager.current_theme.text_secondary
                    val_text = f"({x_val}, {y_val})"
                    tw, th = (
                        context.measure_text(val_text, val_font)
                        if hasattr(context, "measure_text")
                        else (len(val_text) * 6, 9)
                    )
                    context.draw_text(
                        val_text, Rect(px - tw / 2, py - th - 4, tw, th), val_font, axis_text_color
                    )

    # ==================== 气泡图 ====================

    def _render_bubble(self, context):
        xy_data_list = self._get_xy_data()
        if not xy_data_list or not xy_data_list[0]:
            return
        all_x, all_y, all_r = [], [], []
        for xy_data in xy_data_list:
            for pt in xy_data:
                if isinstance(pt, dict):
                    all_x.append(pt.get("x", 0))
                    all_y.append(pt.get("y", 0))
                    all_r.append(pt.get("r", 5))
        if not all_x:
            return
        x_config = self._get_scale_config("x")
        y_config = self._get_scale_config("y")
        x_min = x_config.get("min", min(all_x))
        x_max = x_config.get("max", max(all_x))
        y_min = y_config.get("min", min(all_y))
        y_max = y_config.get("max", max(all_y))
        x_margin = (x_max - x_min) * 0.05 or 1
        y_margin = (y_max - y_min) * 0.05 or 1
        x_min -= x_margin
        x_max += x_margin
        y_min -= y_margin
        y_max += y_margin
        x_ticks = self._nice_ticks(x_min, x_max)
        y_ticks = self._nice_ticks(y_min, y_max)
        if x_ticks:
            x_min = x_ticks[0]
            x_max = x_ticks[-1]
        if y_ticks:
            y_min = y_ticks[0]
            y_max = y_ticks[-1]
        y_axis_width = self._calc_label_width([self._format_tick(t) for t in y_ticks])
        right_margin = self._calc_label_half_width([self._format_tick(t) for t in x_ticks])
        plot_x, plot_y, plot_w, plot_h = self._get_plot_area(y_axis_width, right_margin)
        if plot_w <= 0 or plot_h <= 0:
            return
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        self._draw_xy_axes(context, plot_x, plot_y, plot_w, plot_h, x_min, x_max, y_min, y_max, x_ticks, y_ticks)
        max_r = max(all_r) if all_r else 1
        max_pixel_r = min(plot_w, plot_h) * 0.08
        for si, xy_data in enumerate(xy_data_list):
            # ✅ _get_series_color 已返回 Color 实例
            base_color = self._get_series_color(si)
            pt_color = base_color.with_alpha(180)
            for pi, pt in enumerate(xy_data):
                if not isinstance(pt, dict):
                    continue
                x_val, y_val, r_val = pt.get("x", 0), pt.get("y", 0), pt.get("r", 5)
                px = plot_x + ((x_val - x_min) / x_range) * plot_w
                py = plot_y + plot_h - ((y_val - y_min) / y_range) * plot_h
                pixel_r = (r_val / max_r) * max_pixel_r if max_r > 0 else max_pixel_r
                self._cached_bubble_points[(si, pi)] = (px, py, pixel_r)
                is_hovered = self._hover_point == (si, pi)
                if is_hovered:
                    # 通道加亮 + alpha=200（保留原行为）
                    hover_color = Color(
                        min(255, base_color.r + 30),
                        min(255, base_color.g + 30),
                        min(255, base_color.b + 30),
                        200,
                    )
                    context.draw_ellipse(Rect(px - pixel_r, py - pixel_r, pixel_r * 2, pixel_r * 2), hover_color)
                else:
                    context.draw_ellipse(Rect(px - pixel_r, py - pixel_r, pixel_r * 2, pixel_r * 2), pt_color)
                if self._show_values:
                    val_font = Font(size=9, weight=400)
                    # ✅ theme_manager.current_theme.X 已是 Color 实例
                    axis_text_color = theme_manager.current_theme.text_secondary
                    val_text = f"({x_val}, {y_val})"
                    tw, th = (
                        context.measure_text(val_text, val_font)
                        if hasattr(context, "measure_text")
                        else (len(val_text) * 6, 9)
                    )
                    context.draw_text(
                        val_text,
                        Rect(px - tw / 2, py - pixel_r - th - 2, tw, th),
                        val_font,
                        axis_text_color,
                    )

    # ==================== 工具方法 ====================

    # ==================== 布局计算 ====================

    TITLE_HEIGHT = 22
    SUBTITLE_HEIGHT = 16
    LEGEND_HEIGHT = 20
    X_AXIS_HEIGHT = 20  # X轴标签区域高度
    Y_LABEL_GAP = 5  # Y轴标签与绘图区域的间距
    AXIS_TOP_MARGIN = 5  # 顶部边距，防止Y轴最上方标签溢出
    CHAR_WIDTH = 7  # 10px 字体每字符估算宽度

    def _has_axes(self) -> bool:
        return self._type not in (ChartType.PIE, ChartType.DOUGHNUT, ChartType.RADAR, ChartType.POLAR_AREA)

    def _title_offset(self) -> float:
        return self.TITLE_HEIGHT if self._title else 0

    def _subtitle_offset(self) -> float:
        return self.SUBTITLE_HEIGHT if self._subtitle else 0

    def _legend_offset(self) -> float:
        return self.LEGEND_HEIGHT if (self._legend and self._datasets) else 0

    @staticmethod
    def _format_tick(tick: float) -> str:
        return f"{tick:.0f}" if tick == int(tick) else f"{tick:.1f}"

    @classmethod
    def _calc_label_width(cls, labels: List[str]) -> float:
        """根据标签文字估算最大宽度（含间距）"""
        if not labels:
            return 0
        return max(len(s) for s in labels) * cls.CHAR_WIDTH + cls.Y_LABEL_GAP

    @classmethod
    def _calc_label_half_width(cls, labels: List[str]) -> float:
        """标签最大宽度的一半，用于右边界防止溢出"""
        if not labels:
            return 0
        return max(len(s) for s in labels) * cls.CHAR_WIDTH / 2

    def _get_plot_area(self, y_axis_width: float = 0, right_margin: float = 0) -> Tuple[float, float, float, float]:
        top_extra = self._title_offset() + self._subtitle_offset()
        bottom_extra = self._legend_offset()
        if self._has_axes():
            top_extra += self.AXIS_TOP_MARGIN
            bottom_extra += self.X_AXIS_HEIGHT
            left_extra = y_axis_width
        else:
            left_extra = 0
        return (
            left_extra,
            top_extra,
            self.width - left_extra - right_margin,
            self.height - top_extra - bottom_extra,
        )

    def _get_value_range(self, series_list: List[List[float]], include_zero: bool = False) -> Tuple[float, float]:
        all_vals = [v for s in series_list for v in s]
        if not all_vals:
            return (0, 100)
        min_val = min(all_vals)
        max_val = max(all_vals)
        if include_zero:
            min_val = min(0, min_val)
        margin = (max_val - min_val) * 0.1 or max_val * 0.1 or 10
        return (min_val - margin, max_val + margin)

    def _nice_ticks(self, min_val: float, max_val: float, count: int = 5) -> List[float]:
        if max_val == min_val:
            return [min_val]
        raw_step = (max_val - min_val) / count
        magnitude = 10 ** math.floor(math.log10(abs(raw_step)))
        residual = raw_step / magnitude
        if residual <= 1.5:
            nice_step = magnitude
        elif residual <= 3:
            nice_step = 2 * magnitude
        elif residual <= 7:
            nice_step = 5 * magnitude
        else:
            nice_step = 10 * magnitude
        tick_min = math.floor(min_val / nice_step) * nice_step
        tick_max = math.ceil(max_val / nice_step) * nice_step
        ticks = []
        v = tick_min
        while v <= tick_max + nice_step * 0.01:
            ticks.append(round(v, 10))
            v += nice_step
        return ticks

    def _calc_points(self, series, plot_x, plot_y, plot_w, plot_h, min_val, val_range, num_points):
        points = []
        for i, val in enumerate(series):
            x = plot_x + plot_w / 2 if num_points <= 1 else plot_x + (i / (num_points - 1)) * plot_w
            y = plot_y + plot_h - ((val - min_val) / val_range) * plot_h
            points.append((x, y))
        return points

    def _draw_axes(self, context, plot_x, plot_y, plot_w, plot_h, min_val, max_val, ticks, num_points):
        # ✅ self._grid_color / theme_manager.current_theme.X 已是 Color 实例
        grid_color = self.effective_grid_color
        axis_text_color = theme_manager.current_theme.text_secondary
        axis_font = Font(size=10, weight=400)
        val_range = max_val - min_val if max_val != min_val else 1
        for tick in ticks:
            ratio = (tick - min_val) / val_range
            y_pos = plot_y + plot_h - ratio * plot_h
            if self._show_grid:
                context.draw_line(plot_x, y_pos, plot_x + plot_w, y_pos, grid_color, 1.0)
            tick_text = f"{tick:.0f}" if tick == int(tick) else f"{tick:.1f}"
            tw, th = (
                context.measure_text(tick_text, axis_font)
                if hasattr(context, "measure_text")
                else (len(tick_text) * 7, 10)
            )
            context.draw_text(tick_text, Rect(plot_x - tw - 5, y_pos - th / 2, tw, th), axis_font, axis_text_color)
        for i, label in enumerate(self._labels[:num_points]):
            x_pos = plot_x + plot_w / 2 if num_points <= 1 else plot_x + (i / (num_points - 1)) * plot_w
            tw, th = (
                context.measure_text(label, axis_font) if hasattr(context, "measure_text") else (len(label) * 7, 10)
            )
            context.draw_text(label, Rect(x_pos - tw / 2, plot_y + plot_h + 5, tw, th), axis_font, axis_text_color)

    def _draw_axes_horizontal(self, context, plot_x, plot_y, plot_w, plot_h, min_val, max_val, ticks, num_groups):
        # ✅ self._grid_color / theme_manager.current_theme.X 已是 Color 实例
        grid_color = self.effective_grid_color
        axis_text_color = theme_manager.current_theme.text_secondary
        axis_font = Font(size=10, weight=400)
        val_range = max_val - min_val if max_val != min_val else 1
        # X轴刻度（值轴）
        for tick in ticks:
            ratio = (tick - min_val) / val_range
            x_pos = plot_x + ratio * plot_w
            if self._show_grid:
                context.draw_line(x_pos, plot_y, x_pos, plot_y + plot_h, grid_color, 1.0)
            tick_text = f"{tick:.0f}" if tick == int(tick) else f"{tick:.1f}"
            tw, th = (
                context.measure_text(tick_text, axis_font)
                if hasattr(context, "measure_text")
                else (len(tick_text) * 7, 10)
            )
            context.draw_text(tick_text, Rect(x_pos - tw / 2, plot_y + plot_h + 5, tw, th), axis_font, axis_text_color)
        # Y轴标签
        group_height = plot_h / num_groups if num_groups > 0 else plot_h
        for i, label in enumerate(self._labels[:num_groups]):
            y_pos = plot_y + i * group_height + group_height / 2
            tw, th = (
                context.measure_text(label, axis_font) if hasattr(context, "measure_text") else (len(label) * 7, 10)
            )
            context.draw_text(label, Rect(plot_x - tw - 5, y_pos - th / 2, tw, th), axis_font, axis_text_color)

    def _draw_xy_axes(self, context, plot_x, plot_y, plot_w, plot_h, x_min, x_max, y_min, y_max, x_ticks, y_ticks):
        # ✅ self._grid_color / theme_manager.current_theme.X 已是 Color 实例
        grid_color = self.effective_grid_color
        axis_text_color = theme_manager.current_theme.text_secondary
        axis_font = Font(size=10, weight=400)
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        # X轴刻度
        for tick in x_ticks:
            ratio = (tick - x_min) / x_range
            x_pos = plot_x + ratio * plot_w
            if self._show_grid:
                context.draw_line(x_pos, plot_y, x_pos, plot_y + plot_h, grid_color, 1.0)
            tick_text = f"{tick:.0f}" if tick == int(tick) else f"{tick:.1f}"
            tw, th = (
                context.measure_text(tick_text, axis_font)
                if hasattr(context, "measure_text")
                else (len(tick_text) * 7, 10)
            )
            context.draw_text(tick_text, Rect(x_pos - tw / 2, plot_y + plot_h + 5, tw, th), axis_font, axis_text_color)
        # Y轴刻度
        for tick in y_ticks:
            ratio = (tick - y_min) / y_range
            y_pos = plot_y + plot_h - ratio * plot_h
            if self._show_grid:
                context.draw_line(plot_x, y_pos, plot_x + plot_w, y_pos, grid_color, 1.0)
            tick_text = f"{tick:.0f}" if tick == int(tick) else f"{tick:.1f}"
            tw, th = (
                context.measure_text(tick_text, axis_font)
                if hasattr(context, "measure_text")
                else (len(tick_text) * 7, 10)
            )
            context.draw_text(tick_text, Rect(plot_x - tw - 5, y_pos - th / 2, tw, th), axis_font, axis_text_color)
