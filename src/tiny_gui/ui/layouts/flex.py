"""弹性布局容器（Ant Design ``Flex``）。

对外使用 AntD 词汇（``vertical / justify / align / gap / wrap / flex``），
内部复用 ``HBox`` / ``VBox`` / ``Wrap``，布局仍走单趟约束协议。
"""

from typing import List, Optional, Tuple, Union, cast

from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import (
    ComponentSize,
    CrossAxisAlignment,
    MainAxisAlignment,
    MainAxisSize,
    WrapAlignment,
    WrapCrossAlignment,
)
from .primitives import HBox, VBox, normalize_align, normalize_justify
from .wrap import Wrap

__all__ = ["Flex"]

_GAP_SIZES = {
    ComponentSize.SMALL: 8,
    ComponentSize.MEDIUM: 16,
    ComponentSize.LARGE: 24,
}


def _normalize_gap(value: Union[int, float, ComponentSize, str]) -> int:
    if isinstance(value, bool):
        raise ValueError(f"Flex.gap 只接受非负数或 small/medium/middle/large，收到 {value!r}")
    if isinstance(value, ComponentSize):
        return _GAP_SIZES[value]
    if isinstance(value, str):
        key = value.strip().lower()
        if key == "middle":
            key = "medium"
        try:
            return _GAP_SIZES[ComponentSize(key)]
        except ValueError:
            raise ValueError(f"Flex.gap 只接受非负数或 small/medium/middle/large，收到 {value!r}")
    if isinstance(value, (int, float)):
        if value < 0 or value != value or value == float("inf"):
            raise ValueError(f"Flex.gap 必须是非负有限值，收到 {value!r}")
        return int(value)
    raise ValueError(f"Flex.gap 只接受非负数或 small/medium/middle/large，收到 {value!r}")


def _normalize_wrap(value) -> bool:
    if isinstance(value, str):
        key = value.strip().lower()
        if key in ("nowrap", "no", "false"):
            return False
        if key in ("wrap", "yes", "true"):
            return True
        if key == "wrap-reverse":
            raise ValueError("Flex.wrap='wrap-reverse' 暂不支持")
        raise ValueError(f"Flex.wrap 只接受布尔值或 wrap / nowrap，收到 {value!r}")
    return bool(value)


class Flex(Component):
    """Ant Design ``Flex`` 容器。

    用法::

        Flex(children=[Button(text="取消"), Button(text="确定")], gap="middle")
        Flex(vertical=True, justify="center", gap=12, children=[...])
        Flex(wrap=True, justify="space-between", children=[...])
        Flex(flex=1, children=[...])          # 在 HBox/VBox 中按 grow 分配剩余空间

    语义说明：
    - ``justify``: start / end / center / space-between / space-around / space-evenly
    - ``align``: start / end / center / stretch（``baseline`` 暂不支持）
    - ``gap``: 非负数或 small(8) / medium|middle(16) / large(24)
    - ``wrap=True`` 时复用 ``Wrap``，不支持 ``align='stretch'``
    - ``flex``: 非负整数 grow 值；不接受 CSS 简写字符串
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        vertical: bool = False,
        justify: Union[MainAxisAlignment, str] = "start",
        align: Union[CrossAxisAlignment, str] = "start",
        gap: Union[int, float, ComponentSize, str] = 8,
        wrap: bool = False,
        flex: int = 0,
        child: Optional[Component] = None,
        key=None,
    ):
        super().__init__(key=key)
        # 手写 property 的相等守卫依赖这些字段（§11）：super 之后、setter 之前初始化
        self._vertical = False
        self._wrap = False
        self._justify = MainAxisAlignment.START
        self._align = CrossAxisAlignment.START
        self._gap = 8
        self._flex = 0

        self._items: List[Component] = []
        self._root: Optional[Component] = None
        self._built_config: Optional[Tuple[bool, bool, MainAxisAlignment, CrossAxisAlignment, int]] = None
        self._building = False

        self.vertical = vertical
        self.justify = cast(MainAxisAlignment, justify)
        self.align = cast(CrossAxisAlignment, align)
        self.gap = cast(int, gap)
        self.wrap = wrap
        self.flex = flex

        for c in children or []:
            self._items.append(c)
        if child is not None:
            self._items.append(child)
        self._ensure_root()

    # ==================== 配置 ====================

    @property
    def vertical(self) -> bool:
        return self._vertical

    @vertical.setter
    def vertical(self, value: bool):
        value = bool(value)
        if self._vertical == value:
            return
        self._vertical = value
        self.request_layout()

    @property
    def wrap(self) -> bool:
        return self._wrap

    @wrap.setter
    def wrap(self, value):
        value = _normalize_wrap(value)
        if self._wrap == value:
            return
        self._wrap = value
        self.request_layout()

    @property
    def justify(self) -> MainAxisAlignment:
        return self._justify

    @justify.setter
    def justify(self, value: Union[MainAxisAlignment, str]):
        converted = normalize_justify(self, value)
        if self._justify == converted:
            return
        self._justify = converted
        self.request_layout()

    @property
    def align(self) -> CrossAxisAlignment:
        return self._align

    @align.setter
    def align(self, value: Union[CrossAxisAlignment, str]):
        converted = normalize_align(self, value)
        if self._align == converted:
            return
        self._align = converted
        self.request_layout()

    @property
    def gap(self) -> int:
        return self._gap

    @gap.setter
    def gap(self, value: Union[int, float, ComponentSize, str]):
        converted = _normalize_gap(value)
        if self._gap == converted:
            return
        self._gap = converted
        self.request_layout()

    @property
    def flex(self) -> int:
        return self._flex

    @flex.setter
    def flex(self, value: int):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError("Flex.flex 只接受非负整数 grow 值（不接受 CSS 简写字符串）")
        if self._flex == value:
            return
        self._flex = value
        self.request_layout()

    @property
    def items(self) -> List[Component]:
        """Flex 管理的子组件（只读副本）。"""
        return list(self._items)

    # ==================== 根容器 ====================

    def _ensure_root(self) -> None:
        config = (self._vertical, self._wrap, self._justify, self._align, self._gap)
        if self._root is not None and config == self._built_config:
            return
        if self._wrap and self._align == CrossAxisAlignment.STRETCH:
            raise ValueError("Flex(wrap=True) 暂不支持 align='stretch'")

        self._building = True
        try:
            old_root = self._root
            if old_root is not None:
                for item in self._items:
                    if item.parent is old_root:
                        old_root.detach_child(item)

            root: Component
            if self._wrap:
                root = Wrap(
                    children=list(self._items),
                    spacing=self._gap,
                    run_spacing=self._gap,
                    alignment=WrapAlignment(self._justify.value),
                    cross_axis_align=WrapCrossAlignment(self._align.value),
                )
            elif self._vertical:
                root = VBox(
                    children=list(self._items),
                    spacing=self._gap,
                    main_axis_align=self._justify,
                    cross_axis_align=self._align,
                    main_axis_size=MainAxisSize.MIN,
                )
            else:
                root = HBox(
                    children=list(self._items),
                    spacing=self._gap,
                    main_axis_align=self._justify,
                    cross_axis_align=self._align,
                    main_axis_size=MainAxisSize.MAX,
                )

            self._root = root
            if old_root is None:
                super().add_child(root)
            elif old_root in self._children:
                super().replace_child(old_root, root)
            else:
                super().add_child(root)
            self._built_config = config
        finally:
            self._building = False

    def add_child(self, child: Component):
        """追加子组件并重建根容器。"""
        if self._building or child is self._root:
            super().add_child(child)
            return
        if child not in self._items:
            self._items.append(child)
        self._built_config = None
        self._ensure_root()

    # ==================== 布局 / 绘制 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        self._ensure_root()
        if self._root is None:
            return (0.0, 0.0)
        return self._root.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self._ensure_root()
        if self._root is None:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)
        width, height = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._root is not None:
            self._root.paint(context)
