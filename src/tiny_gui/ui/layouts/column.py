"""
Column 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
from .flexible import Flexible
from ..enums import MainAxisAlignment, CrossAxisAlignment, MainAxisSize


class Column(Component):
    """垂直布局容器（Flutter Column）

    子组件按垂直方向排列，从上到下。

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
                 cross_axis_align: Union[CrossAxisAlignment, str] = CrossAxisAlignment.START,
                 main_axis_size: Union[MainAxisSize, str] = MainAxisSize.MIN,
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

        max_width = 0
        total_height = 0

        for child in self._children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            total_height += h + self.spacing

        total_height += self.padding * 2 - self.spacing
        return (max_width + self.padding * 2, total_height)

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

        max_child_width = 0
        non_flex_height = 0

        child_sizes = [None] * len(self._children)

        available_width = constraints.max_width - 2 * self.padding
        if available_width < 0:
            available_width = float('inf')

        for i in non_flex_indices:
            child = self._children[i]
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=available_width,
                min_height=0,
                max_height=float('inf')
            )
            child_width, child_height = child.layout(child_constraints)

            child_width = int(child_width) if child_width != float('inf') else int(available_width) if available_width != float('inf') else 100
            child_height = int(child_height) if child_height != float('inf') else 100

            child_sizes[i] = (child_width, child_height)
            non_flex_height += child_height
            max_child_width = max(max_child_width, child_width)

        total_height_with_spacing = non_flex_height + self.spacing * (len(self._children) - 1)
        total_height = total_height_with_spacing + 2 * self.padding

        if self._main_axis_size == MainAxisSize.MIN:
            final_height = total_height
        else:
            if constraints.max_height == float('inf'):
                final_height = total_height
            else:
                final_height = constraints.max_height

        if has_flex and constraints.max_height != float('inf'):
            total_gaps = len(self._children) - 1
            used_height = non_flex_height + self.spacing * total_gaps + 2 * self.padding
            remaining_height = max(0, constraints.max_height - used_height)

            total_flex = sum(c.flex for c in flex_children)
            allocated_heights = []
            for fc in flex_children:
                alloc = int(remaining_height * fc.flex / total_flex) if total_flex > 0 else 0
                allocated_heights.append(alloc)

            from ..enums import FlexFit
            for idx, fc in enumerate(flex_children):
                alloc_h = allocated_heights[idx]
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=available_width,
                    min_height=alloc_h if fc.fit == FlexFit.FILL else 0,
                    max_height=alloc_h
                )
                child_w, child_h = fc.layout(child_constraints)
                child_w = int(child_w) if child_w != float('inf') else int(available_width) if available_width != float('inf') else 100
                child_h = int(child_h) if child_h != float('inf') else alloc_h

                original_index = flex_indices[idx]
                child_sizes[original_index] = (child_w, child_h)
                max_child_width = max(max_child_width, child_w)

            if constraints.max_height != float('inf'):
                final_height = constraints.max_height
        else:
            if has_flex:
                flex_height = 0
                for idx, fi in enumerate(flex_indices):
                    child = self._children[fi]
                    child_constraints = BoxConstraints(
                        min_width=0,
                        max_width=available_width,
                        min_height=0,
                        max_height=float('inf')
                    )
                    child_w, child_h = child.layout(child_constraints)
                    child_w = int(child_w) if child_w != float('inf') else int(available_width) if available_width != float('inf') else 100
                    child_h = int(child_h) if child_h != float('inf') else 100
                    child_sizes[fi] = (child_w, child_h)
                    max_child_width = max(max_child_width, child_w)
                    flex_height += child_h

                if self._main_axis_size == MainAxisSize.MIN:
                    total_height_with_spacing = non_flex_height + flex_height + self.spacing * (len(self._children) - 1)
                    final_height = total_height_with_spacing + 2 * self.padding

            if self._main_axis_size == MainAxisSize.MAX and constraints.max_height != float('inf'):
                final_height = constraints.max_height

        final_width = max_child_width + 2 * self.padding

        tight_width = max_child_width
        for i in range(len(self._children)):
            if child_sizes[i] is not None and not self._is_flexible(self._children[i]):
                child = self._children[i]
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=tight_width,
                    min_height=0,
                    max_height=float('inf')
                )
                child_w, child_h = child.layout(child_constraints)
                if child_w == float('inf'):
                    child_w = tight_width
                if child_h == float('inf'):
                    child_h = child_sizes[i][1]
                child_sizes[i] = (child_w, child_h)

        current_y = self.padding

        all_heights = [s[1] for s in child_sizes if s is not None]
        total_all_height = sum(all_heights)

        main_align = self._main_axis_align
        is_space_align = main_align in (
            MainAxisAlignment.SPACE_BETWEEN,
            MainAxisAlignment.SPACE_AROUND,
            MainAxisAlignment.SPACE_EVENLY,
        )

        if main_align == MainAxisAlignment.CENTER:
            available_space = final_height - 2 * self.padding - total_all_height
            current_y = self.padding + available_space // 2
        elif main_align == MainAxisAlignment.END:
            available_space = final_height - 2 * self.padding - total_all_height
            current_y = final_height - self.padding - total_all_height
        elif is_space_align:
            available_space = final_height - 2 * self.padding - total_all_height
            if available_space > 0:
                if main_align == MainAxisAlignment.SPACE_BETWEEN:
                    gap = available_space / (len(self._children) - 1) if len(self._children) > 1 else 0
                    current_y = self.padding
                elif main_align == MainAxisAlignment.SPACE_AROUND:
                    gap = available_space / len(self._children)
                    current_y = self.padding + gap / 2
                else:
                    gap = available_space / (len(self._children) + 1)
                    current_y = self.padding + gap
            else:
                gap = self.spacing
        else:
            gap = self.spacing

        cross_align = self._cross_axis_align
        for i, child in enumerate(self._children):
            child_width, child_height = child_sizes[i]

            if cross_align == CrossAxisAlignment.CENTER:
                child_x = self.padding + (max_child_width - child_width) // 2
            elif cross_align == CrossAxisAlignment.END:
                child_x = self.padding + (max_child_width - child_width)
            elif cross_align == CrossAxisAlignment.STRETCH:
                child_x = self.padding
                if constraints.max_width != float('inf'):
                    child_width = constraints.max_width - 2 * self.padding
            else:
                child_x = self.padding

            child.set_bounds_internal(child_x, current_y, child_width, child_height)

            extra_spacing = 0
            if i < len(self._children) - 1:
                if is_space_align and available_space > 0:
                    extra_spacing = gap
                else:
                    extra_spacing = self.spacing

            current_y += child_height + extra_spacing

        self.width, self.height = constraints.constrain(final_width, final_height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.render(context)
