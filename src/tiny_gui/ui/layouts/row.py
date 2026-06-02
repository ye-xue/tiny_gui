"""
Row 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from .flexible import Flexible
from ..enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize


class Row(Component):
    """水平布局容器（Flutter Row）

    子组件按水平方向排列，从左到右。

    Args:
        children: 子组件列表
        main_axis_align: 主轴对齐方式
        cross_axis_align: 交叉轴对齐方式
        main_axis_size: 主轴尺寸策略 ('min' - 适应内容, 'max' - 填满父容器)
        spacing: 子组件间距
        padding: 内边距
    """

    def __init__(self,
                 children: List[Component] = None,
                 main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.CENTER,
                 main_axis_size: Union[MainAxisSize, str] = MainAxisSize.MAX,
                 spacing: int = DesignTokens.spacing.SPACING_2,
                 padding: int = DesignTokens.spacing.SPACING_2,
                 child: Component = None, key=None):

        super().__init__(key=key)
        self.main_axis_align = main_axis_align
        self.cross_axis_align = cross_axis_align
        self.main_axis_size = main_axis_size
        self.spacing = spacing
        self.padding = padding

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

    @property
    def main_axis_size(self) -> MainAxisSize:
        return self._main_axis_size

    @main_axis_size.setter
    def main_axis_size(self, value: Union[MainAxisSize, str]):
        self._main_axis_size = self.convert_enum(value, MainAxisSize)

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 50)

        total_width = 0
        max_height = 0

        for child in self._children:
            w, h = child.get_preferred_size()
            total_width += w + self.spacing
            max_height = max(max_height, h)

        total_width += self.padding * 2 - self.spacing
        return (total_width, max_height + self.padding * 2)

    @staticmethod
    def _is_flexible(child: Component) -> bool:
        return isinstance(child, Flexible)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        flex_children = []
        non_flex_indices = []
        flex_indices = []

        for i, child in enumerate(self._children):
            if self._is_flexible(child):
                flex_children.append(child)
                flex_indices.append(i)
            else:
                non_flex_indices.append(i)

        has_flex = len(flex_children) > 0

        max_child_height = 0
        non_flex_width = 0

        child_sizes = [None] * len(self._children)

        available_height = constraints.max_height - 2 * self.padding
        if available_height < 0:
            available_height = float('inf')

        for i in non_flex_indices:
            child = self._children[i]
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=float('inf'),
                min_height=0,
                max_height=available_height
            )
            child_width, child_height = child.layout(child_constraints)

            if child_width == float('inf'):
                child_width = 100
            if child_height == float('inf'):
                child_height = int(available_height) if available_height != float('inf') else 100

            child_sizes[i] = (child_width, child_height)
            non_flex_width += child_width
            max_child_height = max(max_child_height, child_height)

        total_width_with_spacing = non_flex_width + self.spacing * (len(self._children) - 1)
        total_width = total_width_with_spacing + 2 * self.padding

        if self._main_axis_size == MainAxisSize.MIN:
            final_width = total_width
        else:
            if constraints.max_width == float('inf'):
                final_width = total_width
            else:
                final_width = constraints.max_width

        if has_flex and constraints.max_width != float('inf'):
            total_gaps = len(self._children) - 1
            used_width = non_flex_width + self.spacing * total_gaps + 2 * self.padding
            remaining_width = max(0, constraints.max_width - used_width)

            total_flex = sum(c.flex for c in flex_children)
            allocated_widths = []
            for fc in flex_children:
                alloc = int(remaining_width * fc.flex / total_flex) if total_flex > 0 else 0
                allocated_widths.append(alloc)

            from ..enums import FlexFit
            for idx, fc in enumerate(flex_children):
                alloc_w = allocated_widths[idx]
                child_constraints = BoxConstraints(
                    min_width=alloc_w if fc.fit == FlexFit.FILL else 0,
                    max_width=alloc_w,
                    min_height=0,
                    max_height=available_height
                )
                child_w, child_h = fc.layout(child_constraints)
                if child_w == float('inf'):
                    child_w = alloc_w
                if child_h == float('inf'):
                    child_h = int(available_height) if available_height != float('inf') else 100

                original_index = flex_indices[idx]
                child_sizes[original_index] = (child_w, child_h)
                max_child_height = max(max_child_height, child_h)

            if constraints.max_width != float('inf'):
                final_width = constraints.max_width
        else:
            if has_flex:
                flex_width = 0
                for idx, fi in enumerate(flex_indices):
                    child = self._children[fi]
                    child_constraints = BoxConstraints(
                        min_width=0,
                        max_width=float('inf'),
                        min_height=0,
                        max_height=available_height
                    )
                    child_w, child_h = child.layout(child_constraints)
                    if child_w == float('inf'):
                        child_w = 100
                    if child_h == float('inf'):
                        child_h = int(available_height) if available_height != float('inf') else 100
                    child_sizes[fi] = (child_w, child_h)
                    max_child_height = max(max_child_height, child_h)
                    flex_width += child_w

                if self._main_axis_size == MainAxisSize.MIN:
                    total_width_with_spacing = non_flex_width + flex_width + self.spacing * (len(self._children) - 1)
                    final_width = total_width_with_spacing + 2 * self.padding

            if self._main_axis_size == MainAxisSize.MAX and constraints.max_width != float('inf'):
                final_width = constraints.max_width

        final_height = max_child_height + 2 * self.padding

        tight_height = max_child_height
        for i in range(len(self._children)):
            if child_sizes[i] is not None and not self._is_flexible(self._children[i]):
                child = self._children[i]
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=float('inf'),
                    min_height=0,
                    max_height=tight_height
                )
                child_w, child_h = child.layout(child_constraints)
                if child_w == float('inf'):
                    child_w = child_sizes[i][0]
                if child_h == float('inf'):
                    child_h = tight_height
                child_sizes[i] = (child_w, child_h)

        current_x = self.padding

        all_widths = [s[0] for s in child_sizes if s is not None]
        total_all_width = sum(all_widths)

        main_align = self._main_axis_align
        is_space_align = main_align in (
            MainAxisAlignment.SPACE_BETWEEN,
            MainAxisAlignment.SPACE_AROUND,
            MainAxisAlignment.SPACE_EVENLY,
        )

        if main_align == MainAxisAlignment.CENTER:
            available_space = final_width - 2 * self.padding - total_all_width
            current_x = self.padding + available_space // 2
        elif main_align == MainAxisAlignment.END:
            available_space = final_width - 2 * self.padding - total_all_width
            current_x = final_width - self.padding - total_all_width
        elif is_space_align:
            available_space = final_width - 2 * self.padding - total_all_width
            if available_space > 0:
                if main_align == MainAxisAlignment.SPACE_BETWEEN:
                    gap = available_space / (len(self._children) - 1) if len(self._children) > 1 else 0
                    current_x = self.padding
                elif main_align == MainAxisAlignment.SPACE_AROUND:
                    gap = available_space / len(self._children)
                    current_x = self.padding + gap / 2
                else:
                    gap = available_space / (len(self._children) + 1)
                    current_x = self.padding + gap
            else:
                gap = self.spacing
        else:
            gap = self.spacing

        cross_align = self._cross_axis_align
        for i, child in enumerate(self._children):
            child_width, child_height = child_sizes[i]

            if cross_align == CrossAxisAlignment.CENTER:
                child_y = self.padding + (max_child_height - child_height) // 2
            elif cross_align == CrossAxisAlignment.END:
                child_y = self.padding + (max_child_height - child_height)
            elif cross_align == CrossAxisAlignment.STRETCH:
                child_y = self.padding
                child_height = max_child_height
            else:
                child_y = self.padding

            child.set_bounds_internal(current_x, child_y, child_width, child_height)

            extra_spacing = 0
            if i < len(self._children) - 1:
                if is_space_align and available_space > 0:
                    extra_spacing = gap
                else:
                    extra_spacing = self.spacing

            current_x += child_width + extra_spacing

        self.width, self.height = constraints.constrain(final_width, final_height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)
