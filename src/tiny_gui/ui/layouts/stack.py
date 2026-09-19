"""
Stack 堆叠布局组件 + Positioned 定位组件
"""

from typing import List, Optional, Tuple, Union

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import StackAlignment, StackFit


class Positioned(Component):
    """定位组件（Flutter Positioned）

    用于 Stack 的子组件，通过 top/left/right/bottom 精确定位子组件位置。
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        top: Optional[int] = None,
        left: Optional[int] = None,
        right: Optional[int] = None,
        bottom: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        key=None,
    ):
        """初始化 Positioned

        Args:
            child: 被定位的子组件
            top: 距离顶部的偏移量（None 表示自动定位）
            left: 距离左侧的偏移量（None 表示自动定位）
            right: 距离右侧的偏移量（None 表示自动定位）
            bottom: 距离底部的偏移量（None 表示自动定位）
            width: 固定宽度（None 表示自动计算）
            height: 固定高度（None 表示自动计算）
            key: 组件的可选标识 key
        """
        super().__init__(key=key)
        self.top = top
        self.left = left
        self.right = right
        self.bottom = bottom
        self.preferred_width = width
        self.preferred_height = height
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

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._children:
            child_w, child_h = self._children[0].get_preferred_size()
            return (float(child_w), float(child_h))
        return (0.0, 0.0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        child = self._children[0]

        child_width: float = 0
        child_height: float = 0

        if self.preferred_width is not None:
            child_width = self.preferred_width
        elif self.left is not None and self.right is not None:
            child_width = constraints.max_width - self.left - self.right

        if self.preferred_height is not None:
            child_height = self.preferred_height
        elif self.top is not None and self.bottom is not None:
            child_height = constraints.max_height - self.top - self.bottom

        child_constraints = BoxConstraints(
            min_width=child_width if child_width > 0 else 0,
            max_width=child_width if child_width > 0 else constraints.max_width,
            min_height=child_height if child_height > 0 else 0,
            max_height=child_height if child_height > 0 else constraints.max_height,
        )

        actual_w, actual_h = child.layout(child_constraints)
        child.set_bounds_internal(0, 0, actual_w, actual_h)

        return constraints.constrain(actual_w, actual_h)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            child.paint(context)


class Stack(Component):
    """堆叠布局容器（Flutter Stack）

    子组件按 Z 轴方向堆叠，后添加的子组件在上层。
    支持 Positioned 子组件进行精确定位，非 Positioned 子组件按 alignment 对齐。
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        alignment: Union[StackAlignment, str] = StackAlignment.TOP_LEFT,
        fit: Union[StackFit, str] = StackFit.LOOSE,
        clip_behavior: bool = False,
        child: Optional[Component] = None,
        key=None,
    ):
        """初始化 Stack

        Args:
            children: 子组件列表
            alignment: 堆叠对齐方式，决定非 Positioned 子组件在容器中的位置
            fit: 非 Positioned 子组件的尺寸适配方式（LOOSE/EXPAND）
            clip_behavior: 是否裁剪超出容器范围的子组件
            child: 单个子组件
            key: 组件的可选标识 key
        """
        super().__init__(key=key)
        self.alignment = self.convert_enum(alignment, StackAlignment)
        self.fit = self.convert_enum(fit, StackFit)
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

    @property
    def clip_behavior(self):
        return self._clip_behavior

    @clip_behavior.setter
    def clip_behavior(self, value):
        self._clip_behavior = value

    def get_preferred_size(self) -> Tuple[float, float]:
        if not self._children:
            return (0.0, 0.0)

        max_w = 0.0
        max_h = 0.0
        for child in self._children:
            if isinstance(child, Positioned) or not child.visible:
                continue
            w, h = child.get_preferred_size()
            max_w = max(max_w, w)
            max_h = max(max_h, h)

        return (max_w or 100, max_h or 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        # 忽略隐藏的子组件：只对可见元素计算尺寸与位置
        if not any(c.visible for c in self._children):
            result = constraints.constrain(0, 0)
            self.width, self.height = result
            return result

        non_positioned_sizes = []

        # 根据 fit 决定非 Positioned 子组件的约束
        # LOOSE: 0..max (默认，子组件可保持自身尺寸)
        # EXPAND: tight 约束，子组件必须填满 Stack 尺寸
        if (
            self._fit == StackFit.EXPAND
            and constraints.max_width != float("inf")
            and constraints.max_height != float("inf")
        ):
            non_positioned_constraints = BoxConstraints.tight(constraints.max_width, constraints.max_height)
        else:
            non_positioned_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width if constraints.max_width != float("inf") else float("inf"),
                min_height=0,
                max_height=constraints.max_height if constraints.max_height != float("inf") else float("inf"),
            )

        for child in self._children:
            if isinstance(child, Positioned) or not child.visible:
                continue
            child_w, child_h = child.layout(non_positioned_constraints)
            non_positioned_sizes.append((child, child_w, child_h))

        # 计算自身尺寸（Flutter RenderStack）：从 constraints.min 起取非定位子组件最大值；
        # 无可见非定位子组件时使用有限的最大约束。layout 返回值必须落在约束内。
        stack_width = constraints.min_width
        stack_height = constraints.min_height
        if non_positioned_sizes:
            stack_width = max(stack_width, max(w for _, w, _ in non_positioned_sizes))
            stack_height = max(stack_height, max(h for _, _, h in non_positioned_sizes))
        else:
            if constraints.max_width != float("inf"):
                stack_width = max(stack_width, constraints.max_width)
            if constraints.max_height != float("inf"):
                stack_height = max(stack_height, constraints.max_height)

        self.width, self.height = constraints.constrain(stack_width, stack_height)

        # Positioned 子组件：基于最终自身尺寸布局与定位
        for child in self._children:
            if not isinstance(child, Positioned) or not child.visible:
                continue
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self.width if self.width > 0 else float("inf"),
                min_height=0,
                max_height=self.height if self.height > 0 else float("inf"),
            )
            child_w, child_h = child.layout(child_constraints)
            child_pos_x = 0.0
            child_pos_y = 0.0

            if child.left is not None:
                child_pos_x = child.left
            elif child.right is not None:
                child_pos_x = self.width - child_w - child.right
            if child.top is not None:
                child_pos_y = child.top
            elif child.bottom is not None:
                child_pos_y = self.height - child_h - child.bottom

            child.set_bounds_internal(child_pos_x, child_pos_y, child_w, child_h)

        for child, child_w, child_h in non_positioned_sizes:
            pos_x, pos_y = self._resolve_alignment(child_w, child_h, self.width, self.height)
            child.set_bounds_internal(pos_x, pos_y, child_w, child_h)

        return (self.width, self.height)

    def _resolve_alignment(self, child_w: float, child_h: float, stack_w: float, stack_h: float) -> Tuple[float, float]:
        if self._alignment == StackAlignment.TOP_LEFT:
            ax, ay = 0.0, 0.0
        elif self._alignment == StackAlignment.TOP_CENTER:
            ax, ay = 0.5, 0.0
        elif self._alignment == StackAlignment.TOP_RIGHT:
            ax, ay = 1.0, 0.0
        elif self._alignment == StackAlignment.CENTER_LEFT:
            ax, ay = 0.0, 0.5
        elif self._alignment == StackAlignment.CENTER:
            ax, ay = 0.5, 0.5
        elif self._alignment == StackAlignment.CENTER_RIGHT:
            ax, ay = 1.0, 0.5
        elif self._alignment == StackAlignment.BOTTOM_LEFT:
            ax, ay = 0.0, 1.0
        elif self._alignment == StackAlignment.BOTTOM_CENTER:
            ax, ay = 0.5, 1.0
        elif self._alignment == StackAlignment.BOTTOM_RIGHT:
            ax, ay = 1.0, 1.0
        x = int((stack_w - child_w) * ax)
        y = int((stack_h - child_h) * ay)
        return (max(0, x), max(0, y))

    def render(self, context: IGraphicsContext):
        if self.clip_behavior:
            context.save_clip()
            # 裁剪框为局部 (0, 0, w, h)
            context.clip_rect(0, 0, self.width, self.height)

        for child in self._children:
            child.paint(context)

        if self.clip_behavior:
            context.restore_clip()
