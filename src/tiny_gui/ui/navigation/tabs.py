"""
Tabs 选项卡组件
支持多个标签页切换
"""

from dataclasses import dataclass
from typing import Optional, Callable, List, Tuple, Union, Any
from ..core import Component, BoxConstraints
from ..display import Text
from ..layouts import Container
from ...platform.rendering import IGraphicsContext
from ...core import Color, Rect
from ...theme import DesignTokens


@dataclass
class TabItem:
    """选项卡项"""

    label: str
    child: Component = None
    disabled: bool = False


class _TabTitle(Component):
    """Tab 标题组件 - 直接处理点击事件"""

    def __init__(
        self,
        label: str,
        idx: int,
        tabs_ref: "Tabs",
        disabled: bool = False,
        is_active: bool = False,
        font_size: int = 14,
        **kwargs,
    ):
        self._label = label
        self._idx = idx
        self._tabs_ref = tabs_ref
        self._disabled = disabled
        self._is_active = is_active
        self._font_size = font_size
        self._tab_width = 0

        # 注册点击回调
        super().__init__(on_click=self._handle_click, **kwargs)

        # 设置光标
        if not disabled:
            self.cursor = "hand"

    def _handle_click(self):
        if not self._disabled:
            self._tabs_ref._on_tab_click(self._idx)

    def get_preferred_size(self) -> Tuple[float, float]:
        # 文字测量
        text = Text(
            text=self._label,
            font_size=self._font_size,
            bold=self._is_active,
        )
        w, h = text.get_preferred_size()
        return (max(w, 40), h)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else 100
        self.height = constraints.max_height if constraints.max_height != float("inf") else 40
        self._tab_width = self.width
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._tabs_ref.items)
        if n == 0:
            return

        tab_height = self._tabs_ref._tab_height
        indicator_height = self._tabs_ref._indicator_height
        content_height = tab_height - indicator_height

        # 渲染背景
        bg_rgb = Color.from_hex(DesignTokens.colors.bg_white).to_rgb()
        context.draw_rectangle(
            Rect(self.x, self.y, self.width, tab_height),
            fill_color=Color.from_tuple(bg_rgb),
        )

        # 渲染文字（居中）
        if self._disabled:
            color = DesignTokens.colors.text_disabled
        elif self._is_active:
            color = DesignTokens.colors.primary
        else:
            color = DesignTokens.colors.text_primary

        text_rgb = Color.from_hex(color).to_rgb()
        text_w, text_h = self.get_preferred_size()
        text_x = self.x + (self.width - text_w) / 2
        text_y = self.y + (content_height - text_h) / 2

        from ...core import Font

        font = Font(size=self._font_size, weight=700 if self._is_active else 400)
        context.draw_text(
            self._label,
            Rect(text_x, text_y, text_w, text_h),
            font,
            Color.from_tuple(text_rgb),
        )


class Tabs(Component):
    """
    选项卡组件

    Tabs
    ├── _tab_titles (多个 _TabTitle 子组件，等宽排列)
    └── content children (TabItem.child 子组件)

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
            self._rebuild_tab_titles()
            self.request_layout()

    @property
    def items(self) -> List[TabItem]:
        return self._items

    @items.setter
    def items(self, value: List[TabItem]):
        self._items = value or []
        self._rebuild_tab_titles()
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
        self.request_layout()

    @property
    def tab_height(self) -> Optional[int]:
        return self._tab_height

    @tab_height.setter
    def tab_height(self, value: Optional[int]):
        self._tab_height = value
        self.request_layout()

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def indicator_height(self) -> Optional[int]:
        return self._indicator_height

    @indicator_height.setter
    def indicator_height(self, value: Optional[int]):
        self._indicator_height = value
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
        **kwargs,
    ):
        """
        Args:
            items: 选项卡项列表（None 表示空列表）
            active_index: 当前激活的选项卡索引
            on_change: 选项卡切换时的回调，接收当前索引
            color: 主题色（指示条颜色）
            tab_height: 选项卡高度
            font_size: 标题字体大小
            indicator_height: 底部指示条高度
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        self._on_change = on_change
        self._active_index = 0
        self._items = items or []
        self._color = color
        self._tab_height = tab_height
        self._font_size = font_size
        self._indicator_height = indicator_height
        self._tab_titles: List[_TabTitle] = []

        super().__init__(**kwargs)

        self._rebuild_tab_titles()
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
        self._rebuild_tab_titles()
        if self._on_change:
            self._on_change(idx)
        self.request_layout()

    def _rebuild_tab_titles(self):
        """重建 tab 标题子组件"""
        # 移除旧的 tab titles
        for title in self._tab_titles:
            if title in self._children:
                self._children.remove(title)
        self._tab_titles.clear()

        # 创建新的 tab titles
        for i, item in enumerate(self._items):
            is_active = i == self._active_index
            title = _TabTitle(
                label=item.label,
                idx=i,
                tabs_ref=self,
                disabled=item.disabled,
                is_active=is_active,
                font_size=self._font_size,
            )
            self._tab_titles.append(title)
            self._children.append(title)
            title.parent = self

    def _update_child_visibility(self):
        for i, item in enumerate(self._items):
            if item.child:
                item.child.visible = i == self._active_index

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, self._tab_height + 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else max(constraints.min_width, 300)

        # 布局内容区域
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
        if constraints.max_height != float("inf"):
            self.height = min(self.height, constraints.max_height)
        if constraints.min_height > self.height:
            self.height = constraints.min_height

        # 布局 tab 标题（等宽排列）
        n = len(self._items)
        if n > 0:
            tab_width = self.width / n
            for i, title in enumerate(self._tab_titles):
                title_constraints = BoxConstraints.tight(tab_width, self._tab_height)
                title.layout(title_constraints)
                title.set_bounds_internal(i * tab_width, 0, tab_width, self._tab_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return

        tab_width = self.width / n

        # 渲染 tab 标题
        for title in self._tab_titles:
            title.render(context)

        # 渲染底部横线
        border_rgb = Color.from_hex(DesignTokens.colors.border_lighter).to_rgb()
        context.draw_line(
            self.x,
            self.y + self._tab_height,
            self.x + self.width,
            self.y + self._tab_height,
            Color.from_tuple(border_rgb),
            1,
        )

        # 渲染指示条
        indicator_x = self.x + self._active_index * tab_width
        indicator_y = self.y + self._tab_height - self._indicator_height
        indicator_rgb = Color.from_hex(self._color).to_rgb()
        context.draw_rectangle(
            Rect(indicator_x, indicator_y, tab_width, self._indicator_height),
            fill_color=Color.from_tuple(indicator_rgb),
        )

        # 渲染内容区域
        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child and active_child.visible:
                active_child.render(context)

    def find_component_at(self, x, y):
        """tab bar 区域查找 _TabTitle，内容区域查找 active child

        使用绝对坐标进行计算，避免滚动偏移导致的坐标错误。
        """
        # 先检查是否在组件内
        if not self.contains_point(x, y):
            return None

        # 计算点击位置的绝对坐标
        abs_x = self.x + x
        abs_y = self.y + y

        # tab bar 区域：检查绝对坐标是否在 tab bar 的绝对范围内
        if self.y <= abs_y < self.y + self._tab_height:
            n = len(self._items)
            if n > 0:
                tab_width = self.width / n
                # 计算点击位置在 Tabs 宽度内的相对位置
                rel_x = abs_x - self.x
                idx = int(rel_x / tab_width)
                if 0 <= idx < len(self._tab_titles):
                    title = self._tab_titles[idx]
                    return title
            return self

        # 内容区域
        if self._items and 0 <= self._active_index < len(self._items):
            active_child = self._items[self._active_index].child
            if active_child and active_child.visible:
                child_x = abs_x - active_child.x
                child_y = abs_y - active_child.y
                result = active_child.find_component_at(child_x, child_y)
                if result:
                    return result

        return self
