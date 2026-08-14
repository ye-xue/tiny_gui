"""
Wrap 自动换行布局组件（Flutter Wrap）

支持水平和垂直两个方向，子组件沿主轴排列，
超出可用空间时自动换行/列。
"""

from typing import List, Optional, Tuple, Union

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import RunAlignment, WrapAlignment, WrapCrossAlignment, WrapDirection
from .flexible import Flexible

INF = float("inf")


class Wrap(Component):
    """自动换行布局容器（Flutter Wrap）

    子组件沿主轴排列，超出可用空间时自动换行/换列。
    支持 Flexible/Expanded 子组件，弹性子组件按 flex 比例分配行内剩余空间。

    Args:
        direction: 排列方向，HORIZONTAL 从左到右换行，VERTICAL 从上到下换列
        alignment: 主轴对齐方式（行/列内子组件的对齐）
        run_alignment: 行/列对齐方式（多行/列在交叉轴上的对齐）
        cross_axis_align: 交叉轴对齐方式（行/列内子组件在交叉轴上的对齐）
        spacing: 主轴方向子组件间距
        run_spacing: 行/列间距
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        direction: Union[WrapDirection, str] = WrapDirection.HORIZONTAL,
        spacing: int = 0,
        run_spacing: int = 0,
        alignment: Union[WrapAlignment, str] = WrapAlignment.START,
        run_alignment: Union[RunAlignment, str] = RunAlignment.START,
        cross_axis_align: Union[WrapCrossAlignment, str] = WrapCrossAlignment.START,
        child: Optional[Component] = None,
        key=None,
    ):
        super().__init__(key=key)
        self.direction = self.convert_enum(direction, WrapDirection)
        self.spacing = spacing
        self.run_spacing = run_spacing
        self.alignment = self.convert_enum(alignment, WrapAlignment)
        self.run_alignment = self.convert_enum(run_alignment, RunAlignment)
        self.cross_axis_align = self.convert_enum(cross_axis_align, WrapCrossAlignment)

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def direction(self) -> WrapDirection:
        return self._direction

    @direction.setter
    def direction(self, value: Union[WrapDirection, str]):
        self._direction = self.convert_enum(value, WrapDirection)
        self.request_layout()

    @property
    def alignment(self) -> WrapAlignment:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[WrapAlignment, str]):
        self._alignment = self.convert_enum(value, WrapAlignment)
        self.request_layout()

    @property
    def run_alignment(self) -> RunAlignment:
        return self._run_alignment

    @run_alignment.setter
    def run_alignment(self, value: Union[RunAlignment, str]):
        self._run_alignment = self.convert_enum(value, RunAlignment)
        self.request_layout()

    @property
    def cross_axis_align(self) -> WrapCrossAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[WrapCrossAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, WrapCrossAlignment)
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

    @staticmethod
    def _is_flexible(child: Component) -> bool:
        return isinstance(child, Flexible)

    def get_preferred_size(self) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)

        is_horizontal = self._direction == WrapDirection.HORIZONTAL
        total_main = 0.0
        max_cross = 0.0
        for child in children:
            w, h = child.get_preferred_size()
            main, cross = (w, h) if is_horizontal else (h, w)
            total_main += main + self.spacing
            max_cross = max(max_cross, cross)
        total_main -= self.spacing
        if is_horizontal:
            return (total_main, max_cross)
        else:
            return (max_cross, total_main)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        # 忽略隐藏的子组件：布局与间距只针对可见元素计算
        children = [c for c in self._children if c.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        is_horizontal = self._direction == WrapDirection.HORIZONTAL

        if is_horizontal:
            return self._layout_horizontal(constraints, children)
        else:
            return self._layout_vertical(constraints, children)

    # ============================================================
    # 水平方向布局（从左到右，超出宽度换行）
    # ============================================================

    def _layout_horizontal(self, constraints: BoxConstraints, children) -> Tuple[float, float]:
        available_width = constraints.max_width
        if available_width == INF:
            available_width = 10000

        # Phase 1: 测量非 flex 子组件，收集 flex 子组件
        child_sizes: List[Optional[Tuple[float, float]]] = [None] * len(children)
        flex_indices = []
        non_flex_indices = []

        for i, child in enumerate(children):
            if self._is_flexible(child):
                flex_indices.append(i)
            else:
                non_flex_indices.append(i)

        for i in non_flex_indices:
            child = children[i]
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=available_width,
                min_height=0,
                max_height=INF,
            )
            child_w, child_h = child.layout(child_constraints)
            if child_w == INF:
                child_w = available_width
            if child_h == INF:
                child_h = 100
            child_sizes[i] = (child_w, child_h)

        # 测量 flex 子组件的内在尺寸
        for i in flex_indices:
            child = children[i]
            inner = child._children[0] if child._children else None
            if inner:
                inner_w, inner_h = inner.get_preferred_size()
                if inner_w == INF:
                    inner_w = 0
                if inner_h == INF:
                    inner_h = 100
            else:
                inner_w, inner_h = 0, 0
            child_sizes[i] = (inner_w, inner_h)

        # Phase 2: 分行
        rows = self._split_rows_horizontal(child_sizes, available_width, children)

        # Phase 3: 为每行中的 flex 子组件分配空间
        self._layout_flex_in_rows(rows, child_sizes, available_width, children)

        # Phase 4: 计算总尺寸
        total_height, max_row_width = self._calc_total_size_h(rows, child_sizes, children)

        final_width = max(max_row_width, 0)
        final_height = max(total_height, 0)
        self.width, self.height = constraints.constrain(final_width, final_height)
        final_width, final_height = self.width, self.height

        # Phase 5: 定位
        self._position_horizontal(rows, child_sizes, final_width, final_height, children)

        return (self.width, self.height)

    def _split_rows_horizontal(self, child_sizes, available_width, children):
        """水平方向分行"""
        rows = []
        current_row_indices: List[int] = []
        current_row_width = 0.0
        current_row_max_h = 0.0

        for i, child in enumerate(children):
            child_w, child_h = child_sizes[i]
            is_flex = self._is_flexible(child)

            if not is_flex and current_row_indices and current_row_width + child_w + self.spacing > available_width:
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
                if len(current_row_indices) > 1:
                    prev_non_flex = any(not self._is_flexible(children[j]) for j in current_row_indices[:-1])
                    if prev_non_flex:
                        current_row_width += self.spacing
                current_row_width += child_w

            current_row_max_h = max(current_row_max_h, child_h)

        if current_row_indices:
            rows.append((current_row_indices, current_row_max_h))

        return rows

    def _layout_flex_in_rows(self, rows, child_sizes, available_width, children):
        """为每行中的 flex 子组件分配空间"""
        for row_idx, (row_indices, row_h) in enumerate(rows):
            non_flex_width = 0
            non_flex_gaps = 0
            row_flex_indices = []
            prev_was_non_flex = False

            for i in row_indices:
                child = children[i]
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
                total_flex = sum(children[i].flex for i in row_flex_indices)

                for i in row_flex_indices:
                    flex_child = children[i]
                    alloc_w = int(remaining_width * flex_child.flex / total_flex) if total_flex > 0 else 0

                    child_constraints = BoxConstraints(
                        min_width=alloc_w,
                        max_width=alloc_w,
                        min_height=0,
                        max_height=INF,
                    )
                    child_w, child_h = flex_child.layout(child_constraints)
                    if child_w == INF:
                        child_w = alloc_w
                    if child_h == INF:
                        child_h = 100
                    child_sizes[i] = (child_w, child_h)

                new_row_h = max(child_sizes[i][1] for i in row_indices)
                rows[row_idx] = (row_indices, new_row_h)

    def _calc_total_size_h(self, rows, child_sizes, children):
        """计算水平方向总尺寸"""
        total_height = 0
        max_row_width = 0
        for row_idx, (row_indices, row_h) in enumerate(rows):
            total_height += row_h
            if row_idx < len(rows) - 1:
                total_height += self.run_spacing
            row_w = 0
            prev_non_flex = False
            for i in row_indices:
                child = children[i]
                if self._is_flexible(child):
                    row_w += child_sizes[i][0]
                    prev_non_flex = False
                else:
                    if prev_non_flex:
                        row_w += self.spacing
                    row_w += child_sizes[i][0]
                    prev_non_flex = True
            max_row_width = max(max_row_width, row_w)

        return total_height, max_row_width

    def _position_horizontal(self, rows, child_sizes, final_width, final_height, children):
        """水平方向定位子组件"""
        cross_align = self._cross_axis_align

        # 计算所有行的总交叉轴尺寸
        total_rows_height = 0
        for row_idx, (row_indices, row_h) in enumerate(rows):
            total_rows_height += row_h
            if row_idx < len(rows) - 1:
                total_rows_height += self.run_spacing

        # 根据 run_alignment 计算起始偏移
        run_offset = self._calc_run_offset(self._run_alignment, final_height, total_rows_height, len(rows))

        current_y = run_offset
        for row_idx, (row_indices, row_h) in enumerate(rows):
            row_items = [(children[i], child_sizes[i][0], child_sizes[i][1]) for i in row_indices]

            row_total_w = self._calc_row_total_w(row_items)

            available_space = max(0, final_width - row_total_w)

            # 根据 alignment 计算行内偏移
            offset, gap = self._calc_alignment_offset(self._alignment, available_space, len(row_items))

            current_x = offset
            for j, (child, child_w, child_h) in enumerate(row_items):
                child_y, actual_h = self._resolve_cross_align_h(child_h, row_h, cross_align)
                child.set_bounds_internal(int(current_x), int(current_y + child_y), int(child_w), int(actual_h))

                extra = gap if gap > 0 else 0
                if gap == 0 and j < len(row_items) - 1:
                    next_child = row_items[j + 1][0]
                    if not self._is_flexible(child) and not self._is_flexible(next_child):
                        extra = self.spacing
                current_x += child_w + extra

            current_y += row_h + self.run_spacing

    def _calc_row_total_w(self, row_items):
        """计算行内所有子组件总宽度（含间距）"""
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
        return row_total_w

    def _calc_col_total_h(self, col_items):
        """计算列内所有子组件总高度（含间距）"""
        col_total_h = 0
        prev_non_flex = False
        for child, child_w, child_h in col_items:
            if self._is_flexible(child):
                col_total_h += child_h
                prev_non_flex = False
            else:
                if prev_non_flex:
                    col_total_h += self.spacing
                col_total_h += child_h
                prev_non_flex = True
        return col_total_h

    # ============================================================
    # 垂直方向布局（从上到下，超出高度换列）
    # ============================================================

    def _layout_vertical(self, constraints: BoxConstraints, children) -> Tuple[float, float]:
        available_height = constraints.max_height
        if available_height == INF:
            available_height = 10000

        available_width = constraints.max_width
        if available_width == INF:
            available_width = 10000

        # Phase 1: 测量非 flex 子组件
        child_sizes: List[Optional[Tuple[float, float]]] = [None] * len(children)
        flex_indices = []
        non_flex_indices = []

        for i, child in enumerate(children):
            if self._is_flexible(child):
                flex_indices.append(i)
            else:
                non_flex_indices.append(i)

        for i in non_flex_indices:
            child = children[i]
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=available_width,
                min_height=0,
                max_height=available_height,
            )
            child_w, child_h = child.layout(child_constraints)
            if child_w == INF:
                child_w = available_width
            if child_h == INF:
                child_h = 100
            child_sizes[i] = (child_w, child_h)

        for i in flex_indices:
            child = children[i]
            inner = child._children[0] if child._children else None
            if inner:
                inner_w, inner_h = inner.get_preferred_size()
                if inner_w == INF:
                    inner_w = 0
                if inner_h == INF:
                    inner_h = 100
            else:
                inner_w, inner_h = 0, 0
            child_sizes[i] = (inner_w, inner_h)

        # Phase 2: 分列
        cols = self._split_cols_vertical(child_sizes, available_height, children)

        # Phase 3: 为每列中的 flex 子组件分配空间
        self._layout_flex_in_cols(cols, child_sizes, available_height, children)

        # Phase 4: 计算总尺寸
        total_width, max_col_height = self._calc_total_size_vertical(cols, child_sizes, children)

        final_width = max(total_width, 0)
        final_height = max(max_col_height, 0)
        self.width, self.height = constraints.constrain(final_width, final_height)
        final_width, final_height = self.width, self.height

        # Phase 5: 定位
        self._position_vertical(cols, child_sizes, final_width, final_height, children)

        return (self.width, self.height)

    def _split_cols_vertical(self, child_sizes, available_height, children):
        """垂直方向分列"""
        cols = []
        current_col_indices: List[int] = []
        current_col_height = 0.0
        current_col_max_w = 0.0

        for i, child in enumerate(children):
            child_w, child_h = child_sizes[i]
            is_flex = self._is_flexible(child)

            if not is_flex and current_col_indices and current_col_height + child_h + self.spacing > available_height:
                cols.append((current_col_indices, current_col_max_w))
                current_col_indices = []
                current_col_height = 0
                current_col_max_w = 0

            if is_flex:
                col_fills = current_col_height >= available_height
                if col_fills and current_col_indices:
                    cols.append((current_col_indices, current_col_max_w))
                    current_col_indices = []
                    current_col_height = 0
                    current_col_max_w = 0

            current_col_indices.append(i)

            if not is_flex:
                if len(current_col_indices) > 1:
                    prev_non_flex = any(not self._is_flexible(children[j]) for j in current_col_indices[:-1])
                    if prev_non_flex:
                        current_col_height += self.spacing
                current_col_height += child_h

            current_col_max_w = max(current_col_max_w, child_w)

        if current_col_indices:
            cols.append((current_col_indices, current_col_max_w))

        return cols

    def _layout_flex_in_cols(self, cols, child_sizes, available_height, children):
        """为每列中的 flex 子组件分配空间"""
        for col_idx, (col_indices, col_w) in enumerate(cols):
            non_flex_height = 0
            non_flex_gaps = 0
            col_flex_indices = []
            prev_was_non_flex = False

            for i in col_indices:
                child = children[i]
                if self._is_flexible(child):
                    col_flex_indices.append(i)
                    prev_was_non_flex = False
                else:
                    non_flex_height += child_sizes[i][1]
                    if prev_was_non_flex:
                        non_flex_gaps += 1
                    prev_was_non_flex = True

            if col_flex_indices:
                spacing_height = self.spacing * non_flex_gaps
                remaining_height = max(0, available_height - non_flex_height - spacing_height)
                total_flex = sum(children[i].flex for i in col_flex_indices)

                for i in col_flex_indices:
                    flex_child = children[i]
                    alloc_h = int(remaining_height * flex_child.flex / total_flex) if total_flex > 0 else 0

                    child_constraints = BoxConstraints(
                        min_width=0,
                        max_width=INF,
                        min_height=alloc_h,
                        max_height=alloc_h,
                    )
                    child_w, child_h = flex_child.layout(child_constraints)
                    if child_w == INF:
                        child_w = 100
                    if child_h == INF:
                        child_h = alloc_h
                    child_sizes[i] = (child_w, child_h)

                new_col_w = max(child_sizes[i][0] for i in col_indices)
                cols[col_idx] = (col_indices, new_col_w)

    def _calc_total_size_vertical(self, cols, child_sizes, children):
        """计算垂直方向总尺寸"""
        total_width = 0
        max_col_height = 0
        for col_idx, (col_indices, col_w) in enumerate(cols):
            total_width += col_w
            if col_idx < len(cols) - 1:
                total_width += self.run_spacing
            col_h = 0
            prev_non_flex = False
            for i in col_indices:
                child = children[i]
                if self._is_flexible(child):
                    col_h += child_sizes[i][1]
                    prev_non_flex = False
                else:
                    if prev_non_flex:
                        col_h += self.spacing
                    col_h += child_sizes[i][1]
                    prev_non_flex = True
            max_col_height = max(max_col_height, col_h)

        return total_width, max_col_height

    def _position_vertical(self, cols, child_sizes, final_width, final_height, children):
        """垂直方向定位子组件"""
        cross_align = self._cross_axis_align

        # 计算所有列的总主轴尺寸
        total_cols_width = 0
        for col_idx, (col_indices, col_w) in enumerate(cols):
            total_cols_width += col_w
            if col_idx < len(cols) - 1:
                total_cols_width += self.run_spacing

        # 根据 run_alignment 计算起始偏移
        run_offset = self._calc_run_offset(self._run_alignment, final_width, total_cols_width, len(cols))

        current_x = run_offset
        for col_idx, (col_indices, col_w) in enumerate(cols):
            col_items = [(children[i], child_sizes[i][0], child_sizes[i][1]) for i in col_indices]

            col_total_h = self._calc_col_total_h(col_items)

            available_space = max(0, final_height - col_total_h)

            # 根据 alignment 计算列内偏移
            offset, gap = self._calc_alignment_offset(self._alignment, available_space, len(col_items))

            current_y = offset
            for j, (child, child_w, child_h) in enumerate(col_items):
                child_x, actual_w = self._resolve_cross_align_v(child_w, col_w, cross_align)
                child.set_bounds_internal(int(current_x + child_x), int(current_y), int(actual_w), int(child_h))

                extra = gap if gap > 0 else 0
                if gap == 0 and j < len(col_items) - 1:
                    next_child = col_items[j + 1][0]
                    if not self._is_flexible(child) and not self._is_flexible(next_child):
                        extra = self.spacing
                current_y += child_h + extra

            current_x += col_w + self.run_spacing

    # ============================================================
    # 通用辅助方法
    # ============================================================

    def _calc_run_offset(self, run_alignment, total_cross, content_cross, run_count):
        """根据 run_alignment 计算行/列的起始偏移"""
        available = total_cross - content_cross
        if available < 0:
            available = 0

        if run_alignment == RunAlignment.CENTER:
            return available // 2
        elif run_alignment == RunAlignment.END:
            return available
        elif run_alignment == RunAlignment.SPACE_BETWEEN:
            return 0
        elif run_alignment == RunAlignment.SPACE_AROUND:
            if run_count > 0:
                return available / run_count / 2
            return 0
        elif run_alignment == RunAlignment.SPACE_EVENLY:
            if run_count >= 0:
                return available / (run_count + 1)
            return 0
        else:  # START
            return 0

    def _calc_alignment_offset(self, alignment, available_space, item_count):
        """根据 alignment 计算行/列内偏移和间距

        Returns:
            (offset, gap): 起始偏移和额外间距
        """
        if available_space < 0:
            available_space = 0

        if alignment == WrapAlignment.CENTER:
            return (available_space // 2, 0)
        elif alignment == WrapAlignment.END:
            return (available_space, 0)
        elif alignment == WrapAlignment.SPACE_BETWEEN:
            if item_count > 1:
                return (0, available_space / (item_count - 1))
            return (0, 0)
        elif alignment == WrapAlignment.SPACE_AROUND:
            if item_count > 0:
                gap = available_space / item_count
                return (gap / 2, gap)
            return (0, 0)
        elif alignment == WrapAlignment.SPACE_EVENLY:
            if item_count >= 0:
                gap = available_space / (item_count + 1)
                return (gap, gap)
            return (0, 0)
        else:  # START
            return (0, 0)

    @staticmethod
    def _resolve_cross_align_h(child_h: float, row_h: float, align: WrapCrossAlignment) -> Tuple[float, float]:
        """水平方向时，交叉轴（垂直）对齐。返回 (y_offset, actual_height)"""
        if align == WrapCrossAlignment.CENTER:
            return ((row_h - child_h) // 2, child_h)
        elif align == WrapCrossAlignment.END:
            return (row_h - child_h, child_h)
        return (0, child_h)  # START

    @staticmethod
    def _resolve_cross_align_v(child_w: float, col_w: float, align: WrapCrossAlignment) -> Tuple[float, float]:
        """垂直方向时，交叉轴（水平）对齐。返回 (x_offset, actual_width)"""
        if align == WrapCrossAlignment.CENTER:
            return ((col_w - child_w) // 2, child_w)
        elif align == WrapCrossAlignment.END:
            return (col_w - child_w, child_w)
        return (0, child_w)  # START

    def render(self, context: IGraphicsContext):
        for child in self._children:
            child.paint(context)
