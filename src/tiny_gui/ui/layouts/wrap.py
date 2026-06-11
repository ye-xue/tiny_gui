"""
Wrap 自动换行布局组件（Flutter Wrap）
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import WrapAlignment, CrossAxisAlignment, FlexFit
from .flexible import Flexible


class Wrap(Component):
    """自动换行布局容器（Flutter Wrap）

    子组件按水平方向排列，超出可用宽度时自动换行。
    支持 Flexible/Expanded 子组件，弹性子组件按 flex 比例分配行内剩余空间。
    """

    def __init__(self,
                 children: List[Component] = None,
                 spacing: int = 10,
                 run_spacing: int = 10,
                 alignment: Union[WrapAlignment, str] = WrapAlignment.START,
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
                 child: Component = None, key=None):
        """初始化 Wrap

        Args:
            children: 子组件列表
            spacing: 主轴方向子组件间距
            run_spacing: 行间距
            alignment: 主轴对齐方式
            cross_axis_align: 交叉轴对齐方式
            child: 单个子组件
            key: 组件的可选标识 key
        """
        super().__init__(key=key)
        self.spacing = spacing
        self.run_spacing = run_spacing
        self.alignment = alignment
        self.cross_axis_align = cross_axis_align

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def alignment(self) -> WrapAlignment:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[WrapAlignment, str]):
        self._alignment = self.convert_enum(value, WrapAlignment)

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment)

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

    @staticmethod
    def _is_flexible(child: Component) -> bool:
        return isinstance(child, Flexible)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        available_width = constraints.max_width
        if available_width == float('inf'):
            available_width = 10000

        # ===== Phase 1: 测量非 flex 子组件，收集 flex 子组件 =====
        child_sizes = [None] * len(self._children)
        flex_indices = []
        non_flex_indices = []

        for i, child in enumerate(self._children):
            if self._is_flexible(child):
                flex_indices.append(i)
            else:
                non_flex_indices.append(i)

        # 测量非 flex 子组件
        for i in non_flex_indices:
            child = self._children[i]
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
            child_sizes[i] = (child_w, child_h)

        # 测量 flex 子组件的内在尺寸
        for i in flex_indices:
            child = self._children[i]
            inner = child._children[0] if child._children else None
            if inner:
                inner_w, inner_h = inner.get_preferred_size()
                if inner_w == float('inf'):
                    inner_w = 0
                if inner_h == float('inf'):
                    inner_h = 100
            else:
                inner_w, inner_h = 0, 0
            child_sizes[i] = (inner_w, inner_h)

        # ===== Phase 2: 分行（flex 子组件宽度视为 0） =====
        rows = []
        current_row_indices = []
        current_row_width = 0
        current_row_max_h = 0

        def _prev_non_flex(row_indices):
            for idx in reversed(row_indices):
                if not self._is_flexible(self._children[idx]):
                    return True
            return False

        for i, child in enumerate(self._children):
            child_w, child_h = child_sizes[i]
            is_flex = self._is_flexible(child)

            if not is_flex and current_row_indices and \
               current_row_width + child_w + self.spacing > available_width:
                rows.append((current_row_indices, current_row_max_h))
                current_row_indices = []
                current_row_width = 0
                current_row_max_h = 0

            if is_flex:
                row_fills = current_row_width >= available_width
                if row_fills and current_row_indices:
                    rows.append((current_row_indices, current_row_max_h))
                    current_row_indices = []
                    current_row_width = 0
                    current_row_max_h = 0

            current_row_indices.append(i)

            if not is_flex:
                if len(current_row_indices) > 1 and _prev_non_flex(current_row_indices[:-1]):
                    current_row_width += self.spacing
                current_row_width += child_w

            current_row_max_h = max(current_row_max_h, child_h)

        if current_row_indices:
            rows.append((current_row_indices, current_row_max_h))

        # ===== Phase 3: 为每行中的 flex 子组件分配空间 =====
        for row_indices, row_h in rows:
            non_flex_width = 0
            non_flex_gaps = 0
            row_flex_indices = []
            prev_was_non_flex = False

            for idx_i, i in enumerate(row_indices):
                child = self._children[i]
                if self._is_flexible(child):
                    row_flex_indices.append(i)
                    prev_was_non_flex = False
                else:
                    non_flex_width += child_sizes[i][0]
                    if prev_was_non_flex:
                        non_flex_gaps += 1
                    prev_was_non_flex = True

            if row_flex_indices:
                spacing_width = self.spacing * non_flex_gaps
                remaining_width = max(0, available_width - non_flex_width - spacing_width)
                total_flex = sum(self._children[i].flex for i in row_flex_indices)

                for i in row_flex_indices:
                    flex_child = self._children[i]
                    alloc_w = int(remaining_width * flex_child.flex / total_flex) if total_flex > 0 else 0

                    child_constraints = BoxConstraints(
                        min_width=alloc_w,
                        max_width=alloc_w,
                        min_height=0,
                        max_height=float('inf')
                    )
                    child_w, child_h = flex_child.layout(child_constraints)
                    if child_w == float('inf'):
                        child_w = alloc_w
                    if child_h == float('inf'):
                        child_h = 100
                    child_sizes[i] = (child_w, child_h)

                new_row_h = max(child_sizes[i][1] for i in row_indices)
                idx = rows.index((row_indices, row_h))
                rows[idx] = (row_indices, new_row_h)

        # ===== Phase 4: 计算总尺寸 =====
        total_height = 0
        max_row_width = 0
        for row_items_indices, row_h in rows:
            total_height += row_h
            if len(rows) > 1:
                total_height += self.run_spacing
            row_w = 0
            prev_non_flex = False
            for i in row_items_indices:
                child = self._children[i]
                if self._is_flexible(child):
                    row_w += child_sizes[i][0]
                    prev_non_flex = False
                else:
                    if prev_non_flex:
                        row_w += self.spacing
                    row_w += child_sizes[i][0]
                    prev_non_flex = True
            max_row_width = max(max_row_width, row_w)

        final_width = max(max_row_width, 0)
        final_height = max(total_height, 0)
        self.width, self.height = constraints.constrain(final_width, final_height)
        final_width, final_height = self.width, self.height

        # ===== Phase 5: 定位 =====
        cross_align = self._cross_axis_align

        current_y = 0
        for row_idx, (row_items_indices, row_h) in enumerate(rows):
            row_items = [(self._children[i], child_sizes[i][0], child_sizes[i][1])
                         for i in row_items_indices]

            row_total_w = 0
            prev_non_flex = False
            for child, child_w, child_h in row_items:
                if self._is_flexible(child):
                    row_total_w += child_w
                    prev_non_flex = False
                else:
                    if prev_non_flex:
                        row_total_w += self.spacing
                    row_total_w += child_w
                    prev_non_flex = True

            available_space = final_width - row_total_w
            if available_space < 0:
                available_space = 0

            if self._alignment == WrapAlignment.CENTER:
                offset = available_space // 2
            elif self._alignment == WrapAlignment.END:
                offset = available_space
            elif self._alignment == WrapAlignment.SPACE_BETWEEN:
                offset = 0
                if len(row_items) > 1:
                    gap = available_space / (len(row_items) - 1)
                    current_x = 0
                    for child, child_w, child_h in row_items:
                        child_y, actual_h = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y),
                                                  int(child_w), int(actual_h))
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            elif self._alignment == WrapAlignment.SPACE_AROUND:
                if len(row_items) > 0:
                    gap = available_space / len(row_items)
                    current_x = gap / 2
                    for child, child_w, child_h in row_items:
                        child_y, actual_h = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y),
                                                  int(child_w), int(actual_h))
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            elif self._alignment == WrapAlignment.SPACE_EVENLY:
                if len(row_items) > 0:
                    gap = available_space / (len(row_items) + 1)
                    current_x = gap
                    for child, child_w, child_h in row_items:
                        child_y, actual_h = self._resolve_cross_align(child_h, row_h, cross_align)
                        child.set_bounds_internal(int(current_x), int(current_y + child_y),
                                                  int(child_w), int(actual_h))
                        current_x += child_w + self.spacing + gap
                    current_y += row_h + self.run_spacing
                    continue
            else:
                offset = 0

            current_x = offset
            for j, (child, child_w, child_h) in enumerate(row_items):
                child_y, actual_h = self._resolve_cross_align(child_h, row_h, cross_align)
                child.set_bounds_internal(int(current_x), int(current_y + child_y),
                                          int(child_w), int(actual_h))

                extra = 0
                if j < len(row_items) - 1:
                    next_child = row_items[j + 1][0]
                    if not self._is_flexible(child) and not self._is_flexible(next_child):
                        extra = self.spacing
                current_x += child_w + extra

            current_y += row_h + self.run_spacing

        return (self.width, self.height)

    @staticmethod
    def _resolve_cross_align(child_h: float, row_h: float,
                              align: CrossAxisAlignment) -> Tuple[float, float]:
        """返回 (y_offset, actual_height)"""
        if align == CrossAxisAlignment.CENTER:
            return ((row_h - child_h) // 2, child_h)
        elif align == CrossAxisAlignment.END:
            return (row_h - child_h, child_h)
        elif align == CrossAxisAlignment.STRETCH:
            return (0, row_h)
        return (0, child_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)
