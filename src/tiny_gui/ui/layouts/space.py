"""Space 间距容器（Ant Design ``Space``）。

水平/垂直排列子组件并统一间距；``wrap=True`` 时水平方向自动换行。
内部复用 Row / Column / Wrap，Space 本身只负责根容器重建与布局代理。
"""

from typing import List, Optional, Tuple, Union

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, CrossAxisAlignment
from .column import Column
from .row import Row
from .wrap import Wrap

__all__ = ["Space"]

_SPACE_SIZES = {
    ComponentSize.SMALL: 8,
    ComponentSize.MEDIUM: 16,
    ComponentSize.LARGE: 24,
}


class Space(Component):
    """间距容器。

    用法::

        Space(children=[Button(text="取消"), Button(text="确定")], size="small")
        Space(direction="vertical", size=12, children=[...])
        Space(wrap=True, size="medium", children=[...])
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        direction: str = "horizontal",
        size: Union[int, ComponentSize, str] = ComponentSize.SMALL,
        wrap: bool = False,
        align: Union[CrossAxisAlignment, str] = "start",
        padding: int = 0,
        key=None,
    ):
        """
        Args:
            children: 子组件列表
            direction: 排列方向（horizontal / vertical）
            size: 间距（整数像素或 small / medium / large：8 / 16 / 24）
            wrap: 水平方向是否自动换行
            align: 交叉轴对齐（start / center / end / stretch）
            padding: 内边距
        """
        super().__init__(key=key)
        self._direction = "vertical" if str(direction).strip().lower() in ("vertical", "v") else "horizontal"
        if isinstance(size, ComponentSize):
            self._size: Union[int, ComponentSize] = size
        elif isinstance(size, str) and size.lower() in ("small", "medium", "large"):
            self._size = self.convert_enum(size, ComponentSize)
        else:
            self._size = max(0, int(size))
        self._wrap = bool(wrap)
        self._align = self.convert_enum(align, CrossAxisAlignment)
        self._padding = int(padding)
        self._space_items: List[Component] = list(children or [])
        self._root: Optional[Component] = None
        self._building = False
        self._rebuild()

    # ==================== 配置 ====================

    @property
    def direction(self) -> str:
        return self._direction

    @direction.setter
    def direction(self, value: str):
        normalized = "vertical" if str(value).strip().lower() in ("vertical", "v") else "horizontal"
        if self._direction == normalized:
            return
        self._direction = normalized
        self._rebuild()

    @property
    def size(self) -> Union[int, ComponentSize]:
        return self._size

    @size.setter
    def size(self, value: Union[int, ComponentSize, str]):
        normalized: Union[int, ComponentSize]
        if isinstance(value, ComponentSize):
            normalized = value
        elif isinstance(value, str) and value.lower() in ("small", "medium", "large"):
            normalized = self.convert_enum(value, ComponentSize)
        else:
            normalized = max(0, int(value))
        if self._size == normalized:
            return
        self._size = normalized
        self._rebuild()

    @property
    def wrap(self) -> bool:
        return self._wrap

    @wrap.setter
    def wrap(self, value: bool):
        value = bool(value)
        if self._wrap == value:
            return
        self._wrap = value
        self._rebuild()

    @property
    def align(self) -> CrossAxisAlignment:
        return self._align

    @align.setter
    def align(self, value: Union[CrossAxisAlignment, str]):
        converted = self.convert_enum(value, CrossAxisAlignment)
        if self._align == converted:
            return
        self._align = converted
        self._rebuild()

    @property
    def items(self) -> List[Component]:
        """Space 管理的子组件（只读副本）。"""
        return list(self._space_items)

    # ==================== 根容器 ====================

    def _spacing_px(self) -> int:
        if isinstance(self._size, ComponentSize):
            return _SPACE_SIZES[self._size]
        return int(self._size)

    def _rebuild(self) -> None:
        if self._building:
            return
        self._building = True
        try:
            old_root = self._root
            if old_root is not None:
                for item in self._space_items:
                    if item.parent is not None:
                        item.parent.detach_child(item)
            gap = self._spacing_px()
            if self._direction == "vertical":
                root: Component = Column(
                    children=list(self._space_items),
                    spacing=gap,
                    padding=self._padding,
                    main_axis_size="min",
                    cross_axis_align=self._align,
                )
            elif self._wrap:
                root = Wrap(
                    children=list(self._space_items),
                    spacing=gap,
                    run_spacing=gap,
                    cross_axis_align="start",
                )
            else:
                root = Row(
                    children=list(self._space_items),
                    spacing=gap,
                    padding=self._padding,
                    main_axis_size="min",
                    cross_axis_align=self._align,
                )
            self._root = root
            if old_root is None:
                super().add_child(root)
            elif old_root in self._children:
                super().replace_child(old_root, root)
            else:
                super().add_child(root)
        finally:
            self._building = False
        self.request_layout()

    def add_child(self, child: Component):
        """向 Space 追加子组件（触发根容器重建）。"""
        if self._building or child is self._root:
            super().add_child(child)
            return
        self._space_items.append(child)
        self._rebuild()

    # ==================== 布局 / 绘制 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._root is None:
            return (0.0, 0.0)
        return self._root.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._root is None:
            return (0.0, 0.0)
        width, height = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._root is not None:
            self._root.paint(context)
