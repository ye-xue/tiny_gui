"""
GridView 网格布局组件（Flutter GridView）
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import CrossAxisAlignment, MainAxisAlignment


class GridView(Component):
    """网格布局容器（Flutter GridView）

    将子组件按固定列数排列成网格。

    Args:
        children: 子组件列表
        columns: 列数
        spacing: 水平间距
        run_spacing: 垂直间距（行间距）
        main_axis_align: 水平对齐方式
        cross_axis_align: 垂直对齐方式
    """

    def __init__(self,
                 children: List[Component] = None,
                 columns: int = 3,
                 spacing: int = 10,
                 run_spacing: int = 10,
                 main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
                 child: Component = None, key=None):
        super().__init__(key=key)
        self.columns = max(1, columns)
        self.spacing = spacing
        self.run_spacing = run_spacing
        self.init_props(main_axis_align=main_axis_align, cross_axis_align=cross_axis_align)

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def main_axis_align(self) -> MainAxisAlignment:
        return self._main_axis_align

    @main_axis_align.setter
    def main_axis_align(self, value: Union[MainAxisAlignment, str]):
        self._main_axis_align = self.convert_enum(value, MainAxisAlignment)

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment)

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        n = len(self._children)
        rows = (n + self.columns - 1) // self.columns

        max_cell_w = 0
        max_cell_h = 0
        for child in self._children:
            w, h = child.get_preferred_size()
            max_cell_w = max(max_cell_w, w)
            max_cell_h = max(max_cell_h, h)

        total_w = max_cell_w * self.columns + self.spacing * (self.columns - 1)
        total_h = max_cell_h * rows + self.run_spacing * (rows - 1)
        return (total_w, total_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        available_width = constraints.max_width
        if available_width == float('inf'):
            available_width = 10000

        available_height = constraints.max_height
        if available_height == float('inf'):
            available_height = 10000

        total_spacing_w = self.spacing * (self.columns - 1) if self.columns > 1 else 0
        cell_width = max(0, (available_width - total_spacing_w) / self.columns)

        cell_constraints = BoxConstraints(
            min_width=cell_width,
            max_width=cell_width,
            min_height=0,
            max_height=available_height
        )

        row_heights = []
        n = len(self._children)
        rows = (n + self.columns - 1) // self.columns

        for row_idx in range(rows):
            max_h = 0
            for col_idx in range(self.columns):
                child_idx = row_idx * self.columns + col_idx
                if child_idx < n:
                    child = self._children[child_idx]
                    _, child_h = child.layout(cell_constraints)
                    if child_h == float('inf'):
                        child_h = 50
                    max_h = max(max_h, child_h)
            row_heights.append(max_h)

        total_height = sum(row_heights) + self.run_spacing * (len(row_heights) - 1) if row_heights else 0
        final_width = available_width
        final_height = max(total_height, constraints.min_height)
        result = constraints.constrain(final_width, final_height)
        final_width, final_height = result

        for row_idx in range(rows):
            y_offset = sum(row_heights[:row_idx]) + self.run_spacing * row_idx
            for col_idx in range(self.columns):
                child_idx = row_idx * self.columns + col_idx
                if child_idx < n:
                    child = self._children[child_idx]
                    child_w = cell_width
                    child_h = row_heights[row_idx]

                    actual_child_w, actual_child_h = child.width, child.height

                    if self._cross_axis_align == CrossAxisAlignment.CENTER:
                        child_y = y_offset + (child_h - actual_child_h) // 2
                    elif self._cross_axis_align == CrossAxisAlignment.END:
                        child_y = y_offset + child_h - actual_child_h
                    else:
                        child_y = y_offset

                    child_x = col_idx * (cell_width + self.spacing)

                    child.set_bounds_internal(int(child_x), int(child_y), int(actual_child_w), int(actual_child_h))

        return result

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y
