"""
Chart 图表组件
参考 Chart.js 的接口设计，提供统一的图表入口
"""

from typing import Any, Dict, List, Optional, Union

from ...core import Color
from ...core.events import EventType
from ...theme import DesignTokens
from ...theme.tokens import ColorTokens
from ..core import Component
from ..enums import ChartType
from ..feedback.tooltip import Tooltip
from ._chart_common_mixin import _ChartCommonMixin
from ._chart_renderers_mixin import _ChartRenderersMixin

DEFAULT_COLORS: List[Color] = [
    DesignTokens.colors.primary,  # #409EFF - 品牌蓝
    DesignTokens.colors.success,  # #67C23A - 成功绿
    DesignTokens.colors.warning,  # #E6A23C - 警告橙
    DesignTokens.colors.danger,  # #F56C6C - 危险红
    DesignTokens.colors.info,  # #909399 - 信息灰
    Color.from_hex("#9B59B6"),
    Color.from_hex("#1ABC9C"),
    Color.from_hex("#E74C3C"),
    Color.from_hex("#3498DB"),
    Color.from_hex("#2ECC71"),
]

CHART_LINE = ChartType.LINE
CHART_BAR = ChartType.BAR
CHART_PIE = ChartType.PIE
CHART_DOUGHNUT = ChartType.DOUGHNUT
CHART_RADAR = ChartType.RADAR
CHART_POLAR_AREA = ChartType.POLAR_AREA
CHART_SCATTER = ChartType.SCATTER
CHART_BUBBLE = ChartType.BUBBLE


class Chart(_ChartCommonMixin, _ChartRenderersMixin, Component):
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
        self._colors = list(DEFAULT_COLORS) if val is None else list(val)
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

    @property
    def grid_color(self) -> Color:
        return self._grid_color

    @grid_color.setter
    def grid_color(self, val: Color):
        # 仅接受 Color 实例
        self._grid_color = val
        self.request_repaint()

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
        grid_color: Color = ColorTokens.BORDER_LIGHTER,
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
        self.type = type
        self._datasets = []
        self.datasets = datasets
        self.data = data
        self.labels = labels
        self.colors = colors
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
        self.grid_color = grid_color
        self.reference_lines = reference_lines
        self.tooltip = tooltip
        self.legend = legend
        self.title = title
        self.subtitle = subtitle
        self.background_color = background_color
        self.stacked = stacked
        self.index_axis = index_axis
        self.scales = scales
        self._rebuild_datasets()

        self._hover_point = None
        self._hover_bar = None
        self._hover_slice = None
        self._tooltip_text = ""
        self._tooltip_x = 0
        self._tooltip_y = 0
        self._tooltip_visible = False

        self._chart_tooltip = Tooltip()
        self._chart_tooltip.parent = self

        self._cached_points = {}
        self._cached_bars = {}
        self._cached_pie_slices = {}
        self._cached_radar_points = {}
        self._cached_scatter_points = {}
        self._cached_bubble_points = {}

        self.on(EventType.MOUSE_MOVE, self._on_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._on_mouse_leave)

    # ==================== 数据处理 ====================

    # ==================== 鼠标事件 ====================

    # ==================== 布局 ====================

    # ==================== 渲染入口 ====================

    # ==================== Tooltip ====================

    # 改用 Tooltip 组件（self._chart_tooltip），在 _on_mouse_move/_on_mouse_leave 中控制。

    # ==================== 图例 ====================

    # ==================== 副标题 ====================

    # ==================== 标题 ====================

    # ==================== 折线图 ====================

    # ==================== 控制线 ====================

    # ==================== 柱状图 ====================

    # ==================== 饼图 ====================

    # ==================== 雷达图 ====================

    # ==================== 极地图 ====================

    # ==================== 散点图 ====================

    # ==================== 气泡图 ====================

    # ==================== 工具方法 ====================

    # ==================== 布局计算 ====================

    TITLE_HEIGHT = 22
    SUBTITLE_HEIGHT = 16
    LEGEND_HEIGHT = 20
    X_AXIS_HEIGHT = 20  # X轴标签区域高度
    Y_LABEL_GAP = 5  # Y轴标签与绘图区域的间距
    AXIS_TOP_MARGIN = 5  # 顶部边距，防止Y轴最上方标签溢出
    CHAR_WIDTH = 7  # 10px 字体每字符估算宽度
