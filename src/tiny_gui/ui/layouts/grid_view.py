"""
GridView 网格布局组件（Flutter GridView）
"""

from typing import List, Optional, Tuple, Union

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import CrossAxisAlignment, MainAxisAlignment

_GRID_MAIN_ALIGNMENTS = {
    MainAxisAlignment.START,
    MainAxisAlignment.CENTER,
    MainAxisAlignment.END,
}


class GridView(Component):
    """网格布局容器（Flutter GridView）

    将子组件按列数排列成网格。支持两种模式：
    1. 固定列数：通过 columns 参数指定
    2. 自适应列数：通过 max_cross_axis_extent 指定每个单元格的最大宽度，
       列数根据可用宽度自动计算（类似 Flutter 的
       SliverGridDelegateWithMaxCrossAxisExtent）

    main_axis_align 仅支持 START / CENTER / END（单元格内水平对齐），
    不支持 SPACE_BETWEEN / SPACE_AROUND / SPACE_EVENLY（仅用于 Flex 容器）。
    """

    def __init__(
        self,
        children: List[Component] = None,
        columns: int = 3,
        max_cross_axis_extent: Optional[int] = None,
        spacing: int = 10,
        run_spacing: int = 10,
        main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
        cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
        child: Component = None,
        key=None,
    ):
        """初始化 GridView

        Args:
            children: 子组件列表
            columns: 网格列数
            max_cross_axis_extent: 最大单元格宽度，设置后列数根据可用宽度自适应
            spacing: 主轴方向子组件间距
            run_spacing: 交叉轴方向行间距
            main_axis_align: 主轴对齐方式
            cross_axis_align: 交叉轴对齐方式
            child: 单个子组件
            key: 组件的可选标识 key
        """
        super().__init__(key=key)
        self.columns = columns
        self.max_cross_axis_extent = max_cross_axis_extent
        self.spacing = spacing
        self.run_spacing = run_spacing
        self.main_axis_align = main_axis_align
        self.cross_axis_align = cross_axis_align

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def columns(self) -> int:
        return self._columns

    @columns.setter
    def columns(self, value: int):
        self._columns = max(1, value)
        self.request_layout()

    @property
    def max_cross_axis_extent(self) -> Optional[int]:
        return self._max_cross_axis_extent

    @max_cross_axis_extent.setter
    def max_cross_axis_extent(self, value: Optional[int]):
        self._max_cross_axis_extent = value
        self.request_layout()

    @property
    def main_axis_align(self) -> MainAxisAlignment:
        return self._main_axis_align

    @main_axis_align.setter
    def main_axis_align(self, value: Union[MainAxisAlignment, str]):
        val = self.convert_enum(value, MainAxisAlignment)
        if val not in _GRID_MAIN_ALIGNMENTS:
            raise ValueError(
                f"GridView.main_axis_align does not support {val!r}. "
                f"Only {', '.join(m.name for m in sorted(_GRID_MAIN_ALIGNMENTS, key=lambda m: m.value))} are supported."
            )
        self._main_axis_align = val
        self.request_layout()

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment)
        self.request_layout()

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, value: int):
        self._spacing = value
        self.request_layout()

    @property
    def run_spacing(self) -> int:
        return self._run_spacing

    @run_spacing.setter
    def run_spacing(self, value: int):
        self._run_spacing = value
        self.request_layout()

    def _calc_columns(self, available_width: float) -> int:
        """根据可用宽度计算列数

        如果设置了 max_cross_axis_extent，则自适应计算列数；
        否则使用固定的 columns 值。
        """
        if self._max_cross_axis_extent is not None and self._max_cross_axis_extent > 0:
            # Flutter: columns = (width + spacing) / (max_extent + spacing)
            cols = int((available_width + self.spacing) / (self._max_cross_axis_extent + self.spacing))
            return max(1, cols)
        return self._columns

    def get_preferred_size(self) -> Tuple[int, int]:
        # 忽略隐藏的子组件：只对可见元素计算尺寸
        children = [c for c in self._children if c.visible]
        if not children:
            return (0, 0)

        cols = self._columns
        n = len(children)
        rows = (n + cols - 1) // cols

        max_cell_w = 0
        max_cell_h = 0
        for child in children:
            w, h = child.get_preferred_size()
            max_cell_w = max(max_cell_w, w)
            max_cell_h = max(max_cell_h, h)

        total_w = max_cell_w * cols + self.spacing * (cols - 1)
        total_h = max_cell_h * rows + self.run_spacing * (rows - 1)
        return (total_w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        # 忽略隐藏的子组件：隐藏项移出网格流，后续项紧凑重排
        children = [c for c in self._children if c.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        available_width = constraints.max_width
        if available_width == float("inf"):
            available_width = 10000

        # 计算实际列数（可能根据可用宽度自适应）
        columns = self._calc_columns(available_width)

        total_spacing_w = self.spacing * (columns - 1) if columns > 1 else 0
        cell_width = max(0, (available_width - total_spacing_w) / columns)

        cell_constraints = BoxConstraints(min_width=0, max_width=cell_width, min_height=0, max_height=float("inf"))

        row_heights = []
        n = len(children)
        rows = (n + columns - 1) // columns

        for row_idx in range(rows):
            max_h = 0
            for col_idx in range(columns):
                child_idx = row_idx * columns + col_idx
                if child_idx < n:
                    child = children[child_idx]
                    _, child_h = child.layout(cell_constraints)
                    if child_h == float("inf"):
                        child_h = 50
                    max_h = max(max_h, child_h)
            row_heights.append(max_h)

        total_height = sum(row_heights) + self.run_spacing * (len(row_heights) - 1) if row_heights else 0
        final_width = available_width
        final_height = max(total_height, constraints.min_height)
        self.width, self.height = constraints.constrain(final_width, final_height)
        final_width, final_height = self.width, self.height

        for row_idx in range(rows):
            y_offset = sum(row_heights[:row_idx]) + self.run_spacing * row_idx
            for col_idx in range(columns):
                child_idx = row_idx * columns + col_idx
                if child_idx < n:
                    child = children[child_idx]
                    child_h = row_heights[row_idx]

                    actual_child_w, actual_child_h = child.width, child.height

                    if self._cross_axis_align == CrossAxisAlignment.CENTER:
                        child_y = y_offset + (child_h - actual_child_h) // 2
                    elif self._cross_axis_align == CrossAxisAlignment.END:
                        child_y = y_offset + child_h - actual_child_h
                    elif self._cross_axis_align == CrossAxisAlignment.STRETCH:
                        child_y = y_offset
                        actual_child_h = child_h
                    else:
                        child_y = y_offset

                    cell_start_x = col_idx * (cell_width + self.spacing)

                    if self._main_axis_align == MainAxisAlignment.CENTER:
                        child_x = cell_start_x + (cell_width - actual_child_w) // 2
                    elif self._main_axis_align == MainAxisAlignment.END:
                        child_x = cell_start_x + (cell_width - actual_child_w)
                    else:
                        child_x = cell_start_x

                    child.set_bounds_internal(int(child_x), int(child_y), int(actual_child_w), int(actual_child_h))

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        context.save()
        context.translate(self.offset_x, self.offset_y)
        for child in self._children:
            if child.visible:
                child.render(context)
        context.restore()
