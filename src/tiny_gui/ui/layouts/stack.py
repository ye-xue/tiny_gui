"""
Stack 堆叠布局组件 + Positioned 定位组件
"""

from typing import List, Optional, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ..enums import StackAlignment, StackFit


class Positioned(Component):
    """定位组件（Flutter Positioned）

    用于 Stack 的子组件，通过 top/left/right/bottom 精确定位子组件位置。

    Args:
        child: 子组件
        top: 距离顶部的距离（None 表示不约束顶部）
        left: 距离左侧的距离（None 表示不约束左侧）
        right: 距离右侧的距离（None 表示不约束右侧）
        bottom: 距离底部的距离（None 表示不约束底部）
        width: 固定宽度
        height: 固定高度
    """

    def __init__(self, child: Component = None,
                 top: int = None, left: int = None,
                 right: int = None, bottom: int = None,
                 width: int = None, height: int = None, key=None):
        super().__init__(key=key)
        self.top = top
        self.left = left
        self.right = right
        self.bottom = bottom
        self.fixed_width = width
        self.fixed_height = height
        if child:
            self.add_child(child)

    @property
    def top(self) -> Optional[int]:
        return self._top

    @top.setter
    def top(self, value: Optional[int]):
        self._top = value
        self.request_layout()

    @property
    def left(self) -> Optional[int]:
        return self._left

    @left.setter
    def left(self, value: Optional[int]):
        self._left = value
        self.request_layout()

    @property
    def right(self) -> Optional[int]:
        return self._right

    @right.setter
    def right(self, value: Optional[int]):
        self._right = value
        self.request_layout()

    @property
    def bottom(self) -> Optional[int]:
        return self._bottom

    @bottom.setter
    def bottom(self, value: Optional[int]):
        self._bottom = value
        self.request_layout()

    @property
    def fixed_width(self) -> Optional[int]:
        return self._fixed_width

    @fixed_width.setter
    def fixed_width(self, value: Optional[int]):
        self._fixed_width = value
        self.request_layout()

    @property
    def fixed_height(self) -> Optional[int]:
        return self._fixed_height

    @fixed_height.setter
    def fixed_height(self, value: Optional[int]):
        self._fixed_height = value
        self.request_layout()

    def get_preferred_size(self) -> Tuple[int, int]:
        if self._children:
            return self._children[0].get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        child = self._children[0]

        child_width = 0
        child_height = 0

        if self.fixed_width is not None:
            child_width = self.fixed_width
        elif self.left is not None and self.right is not None:
            child_width = constraints.max_width - self.left - self.right

        if self.fixed_height is not None:
            child_height = self.fixed_height
        elif self.top is not None and self.bottom is not None:
            child_height = constraints.max_height - self.top - self.bottom

        child_constraints = BoxConstraints(
            min_width=child_width if child_width > 0 else 0,
            max_width=child_width if child_width > 0 else constraints.max_width,
            min_height=child_height if child_height > 0 else 0,
            max_height=child_height if child_height > 0 else constraints.max_height
        )

        actual_w, actual_h = child.layout(child_constraints)
        child.set_bounds_internal(0, 0, actual_w, actual_h)

        return constraints.constrain(actual_w, actual_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y


class Stack(Component):
    """堆叠布局容器（Flutter Stack）

    子组件按 Z 轴方向堆叠，后添加的子组件在上层。
    支持 Positioned 子组件进行精确定位，非 Positioned 子组件按 alignment 对齐。

    Args:
        children: 子组件列表
        alignment: 非定位子组件的对齐方式
        fit: 非定位子组件尺寸策略 ('loose' - 子组件自身尺寸, 'expand' - 填满 Stack)
        clip_behavior: 是否裁剪超出部分
    """

    _ALIGNMENT_MAP = {
        StackAlignment.TOP_LEFT: (0, 0),
        StackAlignment.TOP_CENTER: (0.5, 0),
        StackAlignment.TOP_RIGHT: (1, 0),
        StackAlignment.CENTER_LEFT: (0, 0.5),
        StackAlignment.CENTER: (0.5, 0.5),
        StackAlignment.CENTER_RIGHT: (1, 0.5),
        StackAlignment.BOTTOM_LEFT: (0, 1),
        StackAlignment.BOTTOM_CENTER: (0.5, 1),
        StackAlignment.BOTTOM_RIGHT: (1, 1),
    }

    def __init__(self,
                 children: List[Component] = None,
                 alignment: Union[StackAlignment, str] = StackAlignment.TOP_LEFT,
                 fit: Union[StackFit, str] = StackFit.LOOSE,
                 clip_behavior: bool = False,
                 child: Component = None, key=None):
        super().__init__(key=key)
        self.alignment = alignment
        self.fit = fit
        self.clip_behavior = clip_behavior

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    @property
    def alignment(self) -> StackAlignment:
        return self._alignment

    @alignment.setter
    def alignment(self, value: Union[StackAlignment, str]):
        self._alignment = self.convert_enum(value, StackAlignment)

    @property
    def fit(self) -> StackFit:
        return self._fit

    @fit.setter
    def fit(self, value: Union[StackFit, str]):
        self._fit = self.convert_enum(value, StackFit)

    def get_preferred_size(self) -> Tuple[int, int]:
        if not self._children:
            return (100, 100)

        max_w = 0
        max_h = 0
        for child in self._children:
            if isinstance(child, Positioned):
                continue
            w, h = child.get_preferred_size()
            max_w = max(max_w, w)
            max_h = max(max_h, h)

        return (max_w or 100, max_h or 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        non_positioned_sizes = []

        for child in self._children:
            if isinstance(child, Positioned):
                continue
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width if constraints.max_width != float('inf') else float('inf'),
                min_height=0,
                max_height=constraints.max_height if constraints.max_height != float('inf') else float('inf')
            )
            child_w, child_h = child.layout(child_constraints)
            non_positioned_sizes.append((child, child_w, child_h))

        if non_positioned_sizes:
            stack_width = max(w for _, w, _ in non_positioned_sizes)
            stack_height = max(h for _, _, h in non_positioned_sizes)
        else:
            stack_width = 0
            stack_height = 0

        if constraints.max_width != float('inf'):
            stack_width = max(stack_width, constraints.max_width)
        if constraints.max_height != float('inf'):
            stack_height = max(stack_height, constraints.max_height)

        for child in self._children:
            if not isinstance(child, Positioned):
                continue
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=stack_width if stack_width > 0 else float('inf'),
                min_height=0,
                max_height=stack_height if stack_height > 0 else float('inf')
            )
            child_w, child_h = child.layout(child_constraints)
            child_pos_x = 0
            child_pos_y = 0

            if child.left is not None:
                child_pos_x = child.left
            elif child.right is not None:
                child_pos_x = stack_width - child_w - child.right
            if child.top is not None:
                child_pos_y = child.top
            elif child.bottom is not None:
                child_pos_y = stack_height - child_h - child.bottom

            child.set_bounds_internal(child_pos_x, child_pos_y, child_w, child_h)

        for child, child_w, child_h in non_positioned_sizes:
            pos_x, pos_y = self._resolve_alignment(child_w, child_h, stack_width, stack_height)
            child.set_bounds_internal(pos_x, pos_y, child_w, child_h)

        return constraints.constrain(stack_width, stack_height)

    def _resolve_alignment(self, child_w: float, child_h: float,
                            stack_w: float, stack_h: float) -> Tuple[float, float]:
        ax, ay = self._ALIGNMENT_MAP.get(self._alignment, (0, 0))
        x = int((stack_w - child_w) * ax)
        y = int((stack_h - child_h) * ay)
        return (max(0, x), max(0, y))

    def render(self, context: IGraphicsContext):
        if self.clip_behavior:
            context.save_clip()
            context.clip_rect(self.x, self.y, self.width, self.height)

        for child in self._children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y

        if self.clip_behavior:
            context.restore_clip()
