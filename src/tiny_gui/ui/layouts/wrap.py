"""
Wrap 自动换行布局组件（Flutter Wrap）
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import WrapAlignment, CrossAxisAlignment


class Wrap(Component):
    """自动换行布局容器（Flutter Wrap）

    子组件按水平方向排列，超出可用宽度时自动换行。

    Args:
        children: 子组件列表
        spacing: 主轴方向间距
        run_spacing: 行间距
        alignment: 主轴对齐方式
        cross_axis_align: 交叉轴对齐方式
    """

    _ALIGNMENT_MAP = {
        WrapAlignment.START: 'start',
        WrapAlignment.CENTER: 'center',
        WrapAlignment.END: 'end',
        WrapAlignment.SPACE_BETWEEN: 'spaceBetween',
        WrapAlignment.SPACE_AROUND: 'spaceAround',
        WrapAlignment.SPACE_EVENLY: 'spaceEvenly',
    }

    def __init__(self,
                 children: List[Component] = None,
                 spacing: int = 10,
                 run_spacing: int = 10,
                 alignment: Union[WrapAlignment, str] = WrapAlignment.START,
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
                 child: Component = None):
        super().__init__()
        self.spacing = spacing
        self.run_spacing = run_spacing
        self._alignment = self.convert_enum(alignment, WrapAlignment, WrapAlignment.START)
        self._cross_axis_align = self.convert_enum(cross_axis_align, CrossAxisAlignment, CrossAxisAlignment.START)

        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)

    @property
    def alignment(self) -> WrapAlignment:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[WrapAlignment, str]):
        self._alignment = self.convert_enum(value, WrapAlignment, WrapAlignment.START)

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment, CrossAxisAlignment.START)

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        total_w = 0
        max_h = 0
        for child in self._children:
            w, h = child.get_preferred_size()
            total_w += w + self.spacing
            max_h = max(max_h, h)
        total_w -= self.spacing
        return (total_w, max_h)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        available_width = constraints.max_width
        if available_width == float('inf'):
            available_width = 10000

        rows = []
        current_row = []
        current_row_width = 0
        current_row_max_h = 0

        for child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=available_width,
                min_height=0,
                max_height=float('inf')
            )
            child_w, child_h = child.layout(child_constraints)

            if child_w == float('inf'):
                child_w = available_width
            if child_h == float('inf'):
                child_h = 100

            if current_row and current_row_width + child_w + self.spacing > available_width:
                rows.append((current_row, current_row_max_h))
                current_row = []
                current_row_width = 0
                current_row_max_h = 0

            current_row.append((child, child_w, child_h))
            current_row_width += child_w
            if len(current_row) > 1:
                current_row_width += self.spacing
            current_row_max_h = max(current_row_max_h, child_h)

        if current_row:
            rows.append((current_row, current_row_max_h))

        total_height = 0
        max_row_width = 0
        for row_items, row_h in rows:
            total_height += row_h
            if len(rows) > 1:
                total_height += self.run_spacing
            row_width = sum(w for _, w, _ in row_items) + self.spacing * (len(row_items) - 1)
            max_row_width = max(max_row_width, row_width)

        final_width = max(max_row_width, 0)
        final_height = max(total_height, 0)
        result = constraints.constrain(final_width, final_height)
        final_width, final_height = result

        align_key = self._ALIGNMENT_MAP.get(self._alignment, 'start')
        cross_align = self._cross_axis_align

        current_y = 0
        for row_items, row_h in rows:
            row_total_w = sum(w for _, w, _ in row_items) + self.spacing * (len(row_items) - 1)

            available_space = final_width - row_total_w
            if available_space < 0:
                available_space = 0

            if align_key == 'center':
                offset = available_space // 2
            elif align_key == 'end':
                offset = available_space
            elif align_key == 'spaceBetween':
                offset = 0
                if len(row_items) > 1:
                    gap = available_space / (len(row_items) - 1)
                    current_x = 0
                    for child, child_w, child_h in row_items:
                        child_y = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y), child_w, child_h)
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            elif align_key == 'spaceAround':
                if len(row_items) > 0:
                    gap = available_space / len(row_items)
                    current_x = gap / 2
                    for child, child_w, child_h in row_items:
                        child_y = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y), child_w, child_h)
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            elif align_key == 'spaceEvenly':
                if len(row_items) > 0:
                    gap = available_space / (len(row_items) + 1)
                    current_x = gap
                    for child, child_w, child_h in row_items:
                        child_y = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y), child_w, child_h)
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            else:
                offset = 0

            current_x = offset
            for child, child_w, child_h in row_items:
                child_y = self._resolve_cross_align(child_h, row_h, cross_align)
                child.set_bounds_internal(int(current_x), int(current_y + child_y), child_w, child_h)
                current_x += child_w + self.spacing

            current_y += row_h + self.run_spacing

        return result

    @staticmethod
    def _resolve_cross_align(child_h: float, row_h: float,
                              align: CrossAxisAlignment) -> float:
        if align == CrossAxisAlignment.CENTER:
            return (row_h - child_h) // 2
        elif align == CrossAxisAlignment.END:
            return row_h - child_h
        return 0

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y
