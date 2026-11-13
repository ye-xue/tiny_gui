"""Layout 页面骨架（Ant Design ``Layout``）。

- ``Layout``：自动检测 Sider 决定水平布局，否则垂直堆叠；Header/Footer 固定高度，
  Content 与嵌套 Layout 填满剩余空间
- ``Header`` / ``Footer`` / ``Content`` / ``Sider``：带默认高度/宽度/内边距的槽位组件
"""

from typing import List, Optional, Tuple

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component

__all__ = ["Layout", "Header", "Footer", "Content", "Sider"]


class _SlotBase(Component):
    """单子组件槽位基类（布局由子类声明固定尺寸/伸缩性）。"""

    layout_fixed_height: Optional[float] = None
    layout_fixed_width: Optional[float] = None

    def __init__(
        self,
        child: Optional[Component] = None,
        *,
        padding: int = 0,
        color: Optional[Color] = None,
        key=None,
    ):
        super().__init__(key=key)
        self._child: Optional[Component] = None
        self.padding = int(padding)
        self.color = color
        if child is not None:
            self.set_child(child)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    def set_child(self, child: Optional[Component]):
        if self._child is child:
            return
        old = self._child
        if old is not None:
            self.remove_child(old)
        self._child = child
        if child is not None:
            self.add_child(child)
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        child_w = child_h = 0.0
        if self._child is not None:
            child_w, child_h = self._child.get_preferred_size()
        width = child_w + self.padding * 2
        height = child_h + self.padding * 2
        if self.layout_fixed_width is not None:
            width = self.layout_fixed_width
        if self.layout_fixed_height is not None:
            height = self.layout_fixed_height
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        width = constraints.max_width if constraints.max_width != float("inf") else pref_w
        height = constraints.max_height if constraints.max_height != float("inf") else pref_h
        if self.layout_fixed_width is not None:
            width = self.layout_fixed_width
        if self.layout_fixed_height is not None:
            height = self.layout_fixed_height
        self.width, self.height = constraints.constrain(width, height)
        if self._child is not None:
            inner = BoxConstraints(
                min_width=max(0.0, self.width - self.padding * 2),
                max_width=max(0.0, self.width - self.padding * 2),
                min_height=max(0.0, self.height - self.padding * 2),
                max_height=max(0.0, self.height - self.padding * 2),
            )
            child_w, child_h = self._child.layout(inner)
            self._child.set_bounds_internal(self.padding, self.padding, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self.color is not None:
            context.draw_rectangle(Rect(0, 0, self.width, self.height), fill_color=self.color)
        if self._child is not None and self._child.visible:
            self._child.paint(context)


class Header(_SlotBase):
    """页头（默认高度 64，内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, height: float = 64, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)
        self.layout_fixed_height = float(height)


class Footer(_SlotBase):
    """页脚（默认高度 64，内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, height: float = 64, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)
        self.layout_fixed_height = float(height)


class Sider(_SlotBase):
    """侧边栏（默认宽度 200，撑满高度）。"""

    def __init__(self, child: Optional[Component] = None, *, width: float = 200, padding: int = 16, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)
        self.layout_fixed_width = float(width)


class Content(_SlotBase):
    """内容区（填满剩余宽高，默认内边距 24）。"""

    def __init__(self, child: Optional[Component] = None, *, padding: int = 24, color=None, key=None):
        super().__init__(child, padding=padding, color=color, key=key)


class Layout(Component):
    """页面骨架。

    - 子组件含 ``Sider`` → 水平布局（Sider 固定宽度，其余槽位共享剩余宽度）
    - 否则垂直布局（Header/Footer 固定高度，Content / 嵌套 Layout 填满剩余高度）
    - ``direction="horizontal" | "vertical"`` 可显式覆盖自动检测
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        direction: Optional[str] = None,
        key=None,
    ):
        super().__init__(key=key)
        self._direction = direction
        for child in children or []:
            self.add_child(child)

    @property
    def direction(self) -> str:
        if self._direction is not None:
            return "horizontal" if str(self._direction).lower().startswith("h") else "vertical"
        if any(isinstance(child, Sider) for child in self._children):
            return "horizontal"
        return "vertical"

    @direction.setter
    def direction(self, value: Optional[str]):
        self._direction = value
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        if self.direction == "horizontal":
            width = sum(child.get_preferred_size()[0] for child in self._children)
            height = max((child.get_preferred_size()[1] for child in self._children), default=0.0)
            return (width, height)
        width = max((child.get_preferred_size()[0] for child in self._children), default=0.0)
        height = sum(child.get_preferred_size()[1] for child in self._children)
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        children = [child for child in self._children if child.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)
        if self.direction == "horizontal":
            self._layout_horizontal(children, constraints)
        else:
            self._layout_vertical(children, constraints)
        return (self.width, self.height)

    def _layout_horizontal(self, children: List[Component], constraints: BoxConstraints):
        pref_w, pref_h = self.get_preferred_size()
        max_w = constraints.max_width if constraints.max_width != float("inf") else pref_w
        max_h = constraints.max_height if constraints.max_height != float("inf") else pref_h
        if max_h <= 0:
            max_h = 1.0
        fixed = [child for child in children if getattr(child, "layout_fixed_width", None) is not None]
        flexible = [child for child in children if child not in fixed]
        used = sum(float(getattr(child, "layout_fixed_width", 0.0)) for child in fixed)
        share = max(0.0, (max_w - used) / len(flexible)) if flexible else 0.0
        x = 0.0
        for child in children:
            fixed_w = getattr(child, "layout_fixed_width", None)
            width = float(fixed_w) if fixed_w is not None else share
            child.layout(BoxConstraints.tight(width, max_h))
            child.set_bounds_internal(x, 0, width, max_h)
            x += width
        self.width = max(0.0, min(max_w, x))
        self.height = max(0.0, max_h)

    def _layout_vertical(self, children: List[Component], constraints: BoxConstraints):
        max_w = constraints.max_width if constraints.max_width != float("inf") else self.get_preferred_size()[0]
        max_h = constraints.max_height if constraints.max_height != float("inf") else 0.0
        fixed = [child for child in children if getattr(child, "layout_fixed_height", None) is not None]
        flexible = [child for child in children if child not in fixed]
        used = sum(float(getattr(child, "layout_fixed_height", 0.0)) for child in fixed)
        if max_h > 0 and flexible:
            share = max(0.0, (max_h - used) / len(flexible))
            fill = True
        else:
            share = 0.0
            fill = False
        y = 0.0
        for child in children:
            fixed_h = getattr(child, "layout_fixed_height", None)
            if fixed_h is not None:
                height = float(fixed_h)
            elif fill:
                height = share
            else:
                height = child.get_preferred_size()[1]
            child.layout(BoxConstraints.tight(max_w, height))
            child.set_bounds_internal(0, y, max_w, height)
            y += height
        self.width = max(0.0, max_w)
        self.height = max(0.0, y if not fill else max_h)
        if constraints.max_height != float("inf"):
            self.height = min(self.height, constraints.max_height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)
