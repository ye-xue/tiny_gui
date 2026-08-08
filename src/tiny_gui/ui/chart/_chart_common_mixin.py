"""Chart 公共逻辑 mixin（阶段3.3 拆分）。

坐标轴 / 图例 / ticks / 调色板 / 值域 / 布局与渲染入口。
要求宿主为 Chart 组件（提供全部 property 状态）。
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from ..core import BoxConstraints
from ..enums import ChartType


class _ChartCommonMixin:
    """图表公共逻辑：坐标轴、图例、ticks、布局与渲染入口。"""

    def _rebuild_datasets(self):
            if self._data and not self._datasets:
                self._datasets = [{"data": list(self._data)}]

    def _get_series_data(self) -> List[List[float]]:
            return [ds.get("data", []) for ds in self._datasets]

    def _get_series_color(self, index: int) -> Color:
            if index < len(self._datasets):
                ds_color = self._datasets[index].get("color")
                if ds_color:
                    return ds_color
            return self._colors[index % len(self._colors)]

    def _get_series_name(self, index: int) -> str:
            if index < len(self._datasets):
                return self._datasets[index].get("label", "")
            return ""

    def _get_point_color(self, series_index: int, point_index: int) -> Optional[Color]:
            if series_index < len(self._datasets):
                point_colors = self._datasets[series_index].get("point_colors", [])
                if point_index < len(point_colors) and point_colors[point_index]:
                    return point_colors[point_index]
            return None

    def _get_bar_color(self, series_index: int, group_index: int) -> Optional[Color]:
            if series_index < len(self._datasets):
                bar_colors = self._datasets[series_index].get("bar_colors", [])
                if group_index < len(bar_colors) and bar_colors[group_index]:
                    return bar_colors[group_index]
            return None

    def _get_slice_color(self, slice_index: int) -> Color:
            if self._datasets:
                slice_colors = self._datasets[0].get("slice_color", [])
                if slice_index < len(slice_colors) and slice_colors[slice_index]:
                    return slice_colors[slice_index]
            return self._colors[slice_index % len(self._colors)]

    def _get_xy_data(self) -> List[List[Dict]]:
            return [ds.get("data", []) for ds in self._datasets]

    def _get_scale_config(self, axis: str) -> Dict[str, Any]:
            return self._scales.get(axis, {})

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

    def get_preferred_size(self) -> Tuple[float, float]:
            if self._type in (ChartType.PIE, ChartType.DOUGHNUT, ChartType.RADAR, ChartType.POLAR_AREA):
                return (280, 280)
            return (self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
            return self._apply_preferred_size(constraints)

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
            # ✅ DesignTokens.colors.X 已是 Color 实例，直接使用
            text_color = DesignTokens.colors.text_secondary
            x = start_x
            for i, (label, color) in enumerate(items):
                # ✅ color 已是 Color 实例（来自 _get_series_color / _get_slice_color）
                context.draw_rectangle(Rect(x, y, box_size, box_size), fill_color=color, radius=2)
                tw, th = context.measure_text(label, font) if hasattr(context, "measure_text") else (len(label) * 7, 11)
                context.draw_text(label, Rect(x + box_size + gap, y - 1, tw, th), font, text_color)
                x += item_widths[i]

    def _render_subtitle(self, context):
            font = Font(size=11, weight=400)
            # ✅ DesignTokens.colors.X 已是 Color 实例，直接使用
            text_color = DesignTokens.colors.text_secondary
            tw, th = (
                context.measure_text(self._subtitle, font)
                if hasattr(context, "measure_text")
                else (len(self._subtitle) * 7, 11)
            )
            y = self._title_offset() + 4
            context.draw_text(self._subtitle, Rect((self.width - tw) / 2, y, tw, th), font, text_color)

    def _render_title(self, context):
            font = Font(size=14, weight=700)
            # ✅ DesignTokens.colors.X 已是 Color 实例，直接使用
            text_color = DesignTokens.colors.text_primary
            tw, th = (
                context.measure_text(self._title, font) if hasattr(context, "measure_text") else (len(self._title) * 9, 14)
            )
            context.draw_text(self._title, Rect((self.width - tw) / 2, 4, tw, th), font, text_color)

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
            # ✅ self._grid_color / DesignTokens.colors.X 已是 Color 实例
            grid_color = self._grid_color
            axis_text_color = DesignTokens.colors.text_secondary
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
            # ✅ self._grid_color / DesignTokens.colors.X 已是 Color 实例
            grid_color = self._grid_color
            axis_text_color = DesignTokens.colors.text_secondary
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
            # ✅ self._grid_color / DesignTokens.colors.X 已是 Color 实例
            grid_color = self._grid_color
            axis_text_color = DesignTokens.colors.text_secondary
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
