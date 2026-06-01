"""
Tabs 选项卡组件（组合式架构）
支持多个标签页切换
"""

from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ..layouts import Row, Column, Container
from ..display import Text
from ...platform.rendering import IGraphicsContext, Color
from ...theme import DesignTokens


class TabItem:
    """选项卡项"""

    def __init__(self, label: str, child: Component = None, disabled: bool = False):
        self.label = label
        self.child = child
        self.disabled = disabled


class Tabs(Component):
    """
    选项卡组件

    组合式架构：
    Tabs
    └── _root (Column)
        ├── _tab_bar (Row)
        │   ├── Container(Text("标签1"), on_click)
        │   ├── Container(Text("标签2"), on_click)
        │   └── Container(Text("标签3"), on_click)
        ├── _indicator (Container, 激活标签底部指示条)
        └── _content_area (active child 渲染区)

    特性：
    - 支持多个标签页
    - 支持禁用标签
    - 支持自定义激活颜色
    - 底部指示条
    - 内容区域自动切换

    用法：
        tabs = Tabs(
            items=[
                TabItem("首页", child=Text(text="首页内容")),
                TabItem("设置", child=Text(text="设置内容")),
            ]
        )
    """

    DEFAULT_TAB_HEIGHT = 40
    DEFAULT_FONT_SIZE = DesignTokens.typography.FONT_SIZE_BASE
    DEFAULT_INDICATOR_HEIGHT = 3

    @property
    def active_index(self) -> int:
        return self._active_index

    @active_index.setter
    def active_index(self, idx: int):
        if 0 <= idx < len(self._items) and not self._items[idx].disabled:
            self._active_index = idx
            self._update_child_visibility()
            self.request_layout()

    @property
    def items(self) -> List[TabItem]:
        return self._items

    @items.setter
    def items(self, value: List[TabItem]):
        self._items = value or []
        self._rebuild_tab_bar()
        for item in self._items:
            if item.child and item.child not in self._children:
                self.add_child(item.child)
        self._update_child_visibility()
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self._rebuild_tab_bar()

    @property
    def tab_height(self) -> Optional[int]:
        return self._tab_height

    @tab_height.setter
    def tab_height(self, value: Optional[int]):
        self._tab_height = value
        self._rebuild_tab_bar()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self._rebuild_tab_bar()

    @property
    def indicator_height(self) -> Optional[int]:
        return self._indicator_height

    @indicator_height.setter
    def indicator_height(self, value: Optional[int]):
        self._indicator_height = value
        if self._indicator:
            self._indicator._fixed_height = value
        self.request_layout()

    def __init__(
        self,
        items: List[TabItem] = None,
        active_index: int = 0,
        on_change: Callable[[int], None] = None,
        color: str = DesignTokens.colors.primary,
        tab_height: int = DEFAULT_TAB_HEIGHT,
        font_size: int = DEFAULT_FONT_SIZE,
        indicator_height: int = DEFAULT_INDICATOR_HEIGHT,
        **kwargs
    ):
        self._on_change = on_change
        self._active_index = 0
        self._tab_bar = None
        self._indicator = None
        self._root = None
        self._items = items or []
        self._color = color
        self._tab_height = tab_height
        self._font_size = font_size
        self._indicator_height = indicator_height

        super().__init__(**kwargs)

        self._rebuild_tab_bar()
        self.active_index = active_index

        for item in self._items:
            if item.child:
                self.add_child(item.child)
        self._update_child_visibility()

    def _on_tab_click(self, idx: int):
        if idx == self._active_index:
            return
        item = self._items[idx]
        if item.disabled:
            return
        self._active_index = idx
        self._update_child_visibility()
        if self._on_change:
            self._on_change(idx)
        self.request_layout()

    def _rebuild_tab_bar(self):
        if not self._items:
            self._tab_bar = None
            self._indicator = None
            return

        tab_containers = []
        for i, item in enumerate(self._items):
            is_active = (i == self._active_index)

            tab_text = Text(
                text=item.label,
                font_size=self._font_size,
                bold=is_active,
                type="primary" if is_active else "default",
            )
            if item.disabled:
                tab_text = Text(
                    text=item.label,
                    font_size=self._font_size,
                    type="default",
                )

            tab_container = Container(
                child=tab_text,
                height=self._tab_height,
                color=DesignTokens.colors.bg_white,
                alignment="center",
                on_click=lambda idx=i: self._on_tab_click(idx),
            )
            tab_containers.append(tab_container)

        if self._tab_bar and self._tab_bar in self._children:
            self._children.remove(self._tab_bar)
        self._tab_bar = Container(
            child=Row(children=tab_containers, spacing=0, padding=0),
            height=self._tab_height,
            color=DesignTokens.colors.bg_white,
        )
        self._children.append(self._tab_bar)
        self._tab_bar.parent = self

        if self._indicator and self._indicator in self._children:
            self._children.remove(self._indicator)
        self._indicator = Container(
            height=self._indicator_height,
            color=self._color,
        )
        self._children.append(self._indicator)
        self._indicator.parent = self
        self._indicator.visible = len(self._items) > 0

    def _update_child_visibility(self):
        for i, item in enumerate(self._items):
            if item.child:
                item.child.visible = (i == self._active_index)

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, self._tab_height + 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = max(constraints.min_width, min(300, constraints.max_width))

        content_height = 0
        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child:
                content_constraints = BoxConstraints(
                    min_width=0,
                    max_width=self.width,
                    min_height=0,
                    max_height=constraints.max_height - self._tab_height,
                )
                child_w, child_h = active_child.layout(content_constraints)
                active_child.set_bounds_internal(0, self._tab_height, child_w, child_h)
                content_height = child_h

        self.height = self._tab_height + max(content_height, 50)
        if constraints.max_height != float('inf'):
            self.height = min(self.height, constraints.max_height)
        if constraints.min_height > self.height:
            self.height = constraints.min_height

        if self._tab_bar:
            tab_constraints = BoxConstraints.tight(self.width, self._tab_height)
            self._tab_bar.layout(tab_constraints)
            self._tab_bar.set_bounds_internal(0, 0, self.width, self._tab_height)

        if self._indicator and len(self._items) > 0:
            tab_width = self.width / len(self._items)
            indicator_x = self._active_index * tab_width
            indicator_y = self._tab_height - self._indicator_height
            indicator_constraints = BoxConstraints.tight(tab_width, self._indicator_height)
            self._indicator.layout(indicator_constraints)
            self._indicator.set_bounds_internal(indicator_x, indicator_y, tab_width, self._indicator_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._tab_bar:
            self._tab_bar.render(context)

        if self._indicator:
            self._indicator.render(context)

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        context.draw_line(
            self.x, self.y + self._tab_height,
            self.x + self.width, self.y + self._tab_height,
            Color.from_tuple(border_rgb), 1,
        )

        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child and active_child.visible:
                active_child.render(context)

    def find_component_at(self, x, y):
        if self._tab_bar:
            child_x = x - self._tab_bar.offset_x
            child_y = y - self._tab_bar.offset_y
            result = self._tab_bar.find_component_at(child_x, child_y)
            if result:
                return result

        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child and active_child.visible:
                child_x = x - active_child.offset_x
                child_y = y - active_child.offset_y
                result = active_child.find_component_at(child_x, child_y)
                if result:
                    return result

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
