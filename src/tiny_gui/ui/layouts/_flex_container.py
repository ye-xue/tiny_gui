"""
Flex 布局基类 - Column / Row 的公共逻辑

将主轴/交叉轴对称的布局计算统一到 _FlexContainer 中，
Column 和 Row 只需指定方向即可复用全部布局逻辑。
"""

from typing import List, Optional, Tuple, Union

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import CrossAxisAlignment, FlexFit, MainAxisAlignment, MainAxisSize
from .flexible import Flexible

INF = float("inf")


def _safe_int(value, fallback, available=None):
    """将布局尺寸转为 int，处理 float('inf') 的情况"""
    if value == INF:
        if available is not None and available != INF:
            return int(available)
        return fallback
    return int(value)


class _FlexContainer(Component):
    """Column / Row 的公共基类

    子类只需设置:
        _is_horizontal: True = Row(水平), False = Column(垂直)
        _default_main_axis_size: 默认主轴尺寸策略
        _default_cross_axis_align: 默认交叉轴对齐方式

    内部统一使用 main/cross 抽象主轴和交叉轴，
    通过 _is_horizontal 在与 BoxConstraints 交互时进行方向映射。
    """

    _is_horizontal: bool = True
    _default_main_axis_size: MainAxisSize = MainAxisSize.MAX
    _default_cross_axis_align: CrossAxisAlignment = CrossAxisAlignment.CENTER

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        main_axis_align: Union[MainAxisAlignment, str] = MainAxisAlignment.START,
        cross_axis_align: Union[CrossAxisAlignment, str, None] = None,
        main_axis_size: Union[MainAxisSize, str, None] = None,
        spacing: int = 0,
        padding: int = 0,
        child: Optional[Component] = None,
        key=None,
    ):
        """初始化 _FlexContainer

        Args:
            children: 子组件列表
            main_axis_align: 主轴对齐方式
            cross_axis_align: 交叉轴对齐方式（Row 默认为 START，Column 默认为 CENTER）
            main_axis_size: 主轴尺寸策略（默认为 MAX）
            spacing: 子组件间距
            padding: 内边距
            child: 单个子组件
            key: 组件的可选标识 key
        """
        super().__init__(key=key)
        self.main_axis_align = self.convert_enum(main_axis_align, MainAxisAlignment)
        self.cross_axis_align = (
            self.convert_enum(cross_axis_align, CrossAxisAlignment)
            if cross_axis_align is not None
            else self._default_cross_axis_align
        )
        self.main_axis_size = (
            self.convert_enum(main_axis_size, MainAxisSize) if main_axis_size is not None else self._default_main_axis_size
        )
        self.spacing = spacing
        self.padding = padding

        if children:
            for c in children:
                self.add_child(c)
        if child is not None:
            self.add_child(child)

    # ---- value properties ----

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, value: int):
        self._spacing = value
        self.request_layout()

    @property
    def padding(self) -> int:
        return self._padding

    @padding.setter
    def padding(self, value: int):
        self._padding = value
        self.request_layout()

    # ---- enum properties ----

    @property
    def main_axis_align(self) -> MainAxisAlignment:
        return self._main_axis_align

    @main_axis_align.setter
    def main_axis_align(self, value: Union[MainAxisAlignment, str]):
        self._main_axis_align = self.convert_enum(value, MainAxisAlignment)
        self.request_layout()

    @property
    def cross_axis_align(self) -> CrossAxisAlignment:
        return self._cross_axis_align

    @cross_axis_align.setter
    def cross_axis_align(self, value: Union[CrossAxisAlignment, str]):
        self._cross_axis_align = self.convert_enum(value, CrossAxisAlignment)
        self.request_layout()

    @property
    def main_axis_size(self) -> MainAxisSize:
        return self._main_axis_size

    @main_axis_size.setter
    def main_axis_size(self, value: Union[MainAxisSize, str]):
        self._main_axis_size = self.convert_enum(value, MainAxisSize)
        self.request_layout()

    # ---- helpers ----

    @staticmethod
    def _is_flexible(child: Component) -> bool:
        return isinstance(child, Flexible)

    def _to_main_cross(self, w, h):
        """将 layout 返回的 (width, height) 转为 (main, cross)"""
        return (w, h) if self._is_horizontal else (h, w)

    def _make_constraints(self, main_min=0, main_max=INF, cross_min=0, cross_max=INF):
        """根据方向创建 BoxConstraints"""
        if self._is_horizontal:
            return BoxConstraints(main_min, main_max, cross_min, cross_max)
        else:
            return BoxConstraints(cross_min, cross_max, main_min, main_max)

    def _set_child_bounds(self, child, main_pos, cross_pos, main_size, cross_size):
        """根据方向设置子组件边界"""
        if self._is_horizontal:
            child.set_bounds_internal(main_pos, cross_pos, main_size, cross_size)
        else:
            child.set_bounds_internal(cross_pos, main_pos, cross_size, main_size)

    # ---- layout ----

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        # 忽略隐藏的子组件：布局与间距只针对可见元素计算
        children = [c for c in self._children if c.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        # 从 constraints 中提取主轴/交叉轴最大值
        main_max, cross_max = self._to_main_cross(constraints.max_width, constraints.max_height)

        # 分类子组件
        flex_children = []
        non_flex_indices = []
        flex_indices = []
        for i, child in enumerate(children):
            if self._is_flexible(child):
                flex_children.append(child)
                flex_indices.append(i)
            else:
                non_flex_indices.append(i)

        has_flex = len(flex_children) > 0
        child_sizes: List[Optional[Tuple[float, float]]] = [None] * len(children)

        # 交叉轴可用空间（减去 padding）
        available_cross = cross_max - 2 * self.padding
        if available_cross < 0:
            available_cross = INF

        max_child_cross = 0
        non_flex_main = 0

        # ---- Phase 1: 布局非 flex 子组件 ----
        for i in non_flex_indices:
            child = children[i]
            child_constraints = self._make_constraints(
                main_min=0,
                main_max=INF,
                cross_min=0,
                cross_max=available_cross,
            )
            w, h = child.layout(child_constraints)
            child_main, child_cross = self._to_main_cross(w, h)

            child_main = _safe_int(child_main, 100)
            child_cross = _safe_int(child_cross, 100, available_cross)

            child_sizes[i] = (child_main, child_cross)
            non_flex_main += child_main
            max_child_cross = max(max_child_cross, child_cross)

        # ---- Phase 2: 布局 flex 子组件 ----
        total_gaps = len(children) - 1
        total_main_with_spacing = non_flex_main + self.spacing * total_gaps + 2 * self.padding

        # STRETCH 时，flex 子组件的交叉轴也应收紧（填满可用空间）
        stretch_cross_min = (
            available_cross if self._cross_axis_align == CrossAxisAlignment.STRETCH and available_cross != INF else 0
        )

        if has_flex and main_max != INF:
            # 有约束：按比例分配剩余空间
            remaining = max(0, main_max - total_main_with_spacing)
            total_flex = sum(int(getattr(c, "flex", 1)) for c in flex_children)
            allocated = []
            for fc in flex_children:
                alloc = int(remaining * int(getattr(fc, "flex", 1)) / total_flex) if total_flex > 0 else 0
                allocated.append(alloc)

            for idx, fc in enumerate(flex_children):
                alloc_main = allocated[idx]
                child_constraints = self._make_constraints(
                    main_min=alloc_main if getattr(fc, "fit", None) == FlexFit.FILL else 0,
                    main_max=alloc_main,
                    cross_min=stretch_cross_min,
                    cross_max=available_cross,
                )
                w, h = fc.layout(child_constraints)
                child_main, child_cross = self._to_main_cross(w, h)

                child_main = _safe_int(child_main, alloc_main)
                child_cross = _safe_int(child_cross, 100, available_cross)

                child_sizes[flex_indices[idx]] = (child_main, child_cross)
                max_child_cross = max(max_child_cross, child_cross)

            # flex 子组件填满了有界父容器，最终主轴尺寸 = 父容器最大值
            final_main = main_max

        elif has_flex:
            # 无约束：flex 子组件自由布局
            flex_main = 0
            for fi in flex_indices:
                child = children[fi]
                child_constraints = self._make_constraints(
                    main_min=0,
                    main_max=INF,
                    cross_min=stretch_cross_min,
                    cross_max=available_cross,
                )
                w, h = child.layout(child_constraints)
                child_main, child_cross = self._to_main_cross(w, h)

                child_main = _safe_int(child_main, 100)
                child_cross = _safe_int(child_cross, 100, available_cross)

                child_sizes[fi] = (child_main, child_cross)
                max_child_cross = max(max_child_cross, child_cross)
                flex_main += child_main

            # 无界父容器下，无论 MIN/MAX，flex 子组件的自然尺寸都必须计入
            total_main_with_spacing = non_flex_main + flex_main + self.spacing * total_gaps + 2 * self.padding

        # ---- 计算最终尺寸 ----
        if has_flex and main_max != INF:
            # flex 子组件填满有界父容器，已在 Phase 2 中设为 main_max
            pass
        elif self._main_axis_size == MainAxisSize.MIN:
            final_main = total_main_with_spacing
        else:
            final_main = main_max if main_max != INF else total_main_with_spacing

        final_cross = max_child_cross + 2 * self.padding

        # ---- Phase 2: 重布局非 flex 子组件（已知交叉轴最大值后收紧约束） ----
        # 所有非 flex 子组件在已知交叉轴最大值后重新布局，这使得
        # Divider/VerticalDivider 等组件可以填满交叉轴（Flutter 两阶段布局策略）。
        # - STRETCH 对齐：收紧约束（cross_min = tight_cross），子组件强制填满交叉轴
        # - 其他对齐：仅限制最大交叉轴（cross_min = 0），子组件可保持自然尺寸
        tight_cross = max_child_cross
        need_phase2 = tight_cross < available_cross
        if need_phase2:
            for i in range(len(children)):
                if child_sizes[i] is not None and not self._is_flexible(children[i]):
                    child = children[i]
                    cross_min = tight_cross if self._cross_axis_align == CrossAxisAlignment.STRETCH else 0
                    child_constraints = self._make_constraints(
                        main_min=0,
                        main_max=INF,
                        cross_min=cross_min,
                        cross_max=tight_cross,
                    )
                    w, h = child.layout(child_constraints)
                    child_main, child_cross = self._to_main_cross(w, h)
                    prev_size = child_sizes[i]
                    prev_main = prev_size[0] if prev_size is not None else 0
                    child_main = _safe_int(child_main, prev_main)
                    child_cross = _safe_int(child_cross, tight_cross)
                    child_sizes[i] = (child_main, child_cross)

        # ---- Phase 4: 计算位置 ----
        all_mains = [s[0] for s in child_sizes if s is not None]
        total_all_main = sum(all_mains)

        main_align = self._main_axis_align
        is_space_align = main_align in (
            MainAxisAlignment.SPACE_BETWEEN,
            MainAxisAlignment.SPACE_AROUND,
            MainAxisAlignment.SPACE_EVENLY,
        )

        # 实际主轴尺寸（约束钳制后的值）
        if self._is_horizontal:
            actual_main = max(constraints.min_width, min(final_main, constraints.max_width))
        else:
            actual_main = max(constraints.min_height, min(final_main, constraints.max_height))

        current_main: float = self.padding
        available_space = actual_main - 2 * self.padding - total_all_main
        gap = self.spacing  # 默认间距

        if main_align == MainAxisAlignment.CENTER:
            current_main = self.padding + available_space // 2
        elif main_align == MainAxisAlignment.END:
            current_main = actual_main - self.padding - total_all_main
        elif is_space_align:
            if available_space > 0:
                if main_align == MainAxisAlignment.SPACE_BETWEEN:
                    gap = available_space / (len(children) - 1) if len(children) > 1 else 0
                elif main_align == MainAxisAlignment.SPACE_AROUND:
                    gap = available_space / len(children)
                    current_main = self.padding + gap / 2
                else:  # SPACE_EVENLY
                    gap = available_space / (len(children) + 1)
                    current_main = self.padding + gap

        # 计算可用交叉轴空间（考虑约束收紧）
        if self._is_horizontal:
            constrained_cross = max(constraints.min_height, min(final_cross, constraints.max_height))
        else:
            constrained_cross = max(constraints.min_width, min(final_cross, constraints.max_width))
        avail_cross = constrained_cross - 2 * self.padding

        cross_align = self._cross_axis_align
        for i, child in enumerate(children):
            child_size = child_sizes[i]
            if child_size is None:
                continue
            child_main, child_cross = child_size

            # 交叉轴位置与尺寸（基于实际可用空间，而非 max_child_cross）
            if cross_align == CrossAxisAlignment.CENTER:
                child_cross_pos = self.padding + (avail_cross - child_cross) // 2
            elif cross_align == CrossAxisAlignment.END:
                child_cross_pos = self.padding + (avail_cross - child_cross)
            elif cross_align == CrossAxisAlignment.STRETCH:
                child_cross_pos = self.padding
                child_cross = cross_max - 2 * self.padding if cross_max != INF else avail_cross
            else:  # START
                child_cross_pos = self.padding

            self._set_child_bounds(child, current_main, child_cross_pos, child_main, child_cross)

            # 推进主轴位置
            if i < len(children) - 1:
                extra = gap if (is_space_align and available_space > 0) else self.spacing
            else:
                extra = 0
            current_main += child_main + extra

        # 设置自身尺寸
        if self._is_horizontal:
            self.width, self.height = constraints.constrain(final_main, final_cross)
        else:
            self.width, self.height = constraints.constrain(final_cross, final_main)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            child.paint(context)
