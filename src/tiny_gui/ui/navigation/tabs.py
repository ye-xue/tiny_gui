"""
Tabs 选项卡组件
支持多个标签页切换
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Union

from ...core import Color, Rect
from ...core.events import EventType
from ...core.text_utils import estimate_text_width
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._metrics import tabs_metrics
from .._semantic_colors import make_variants, resolve_color
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import ComponentSize


@dataclass
class TabItem:
    """选项卡项（``key`` 为显式稳定身份）。"""

    key: str
    label: str
    child: Optional[Component] = None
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
        # 注册点击回调
        super().__init__(on_click=self._handle_click, **kwargs)

        # 纯内部状态（无 property）
        self._label = label
        self._idx = idx
        self._tabs_ref = tabs_ref
        self._disabled = disabled
        self._is_active = is_active
        self._font_size = font_size
        self._tab_width: float = 0
        self._hovered = False

        # 设置光标
        if not disabled:
            self.cursor = "hand"

        # 悬停态跟踪（EP：悬停文字 = 主色）
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)

    def _handle_mouse_enter(self, event):
        if not self._disabled:
            self._hovered = True
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self.request_repaint()

    def _handle_click(self, event=None):
        if not self._disabled:
            self._tabs_ref._on_tab_click(self._idx)

    def get_preferred_size(self) -> Tuple[float, float]:
        # 文字宽度用估算工具（与 Text 非渲染测量口径一致，避免每次构造 Text 组件）
        w = max(self._font_size, estimate_text_width(self._label, self._font_size))
        return (max(w, 40), self._font_size + 6)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else 100
        self.height = constraints.max_height if constraints.max_height != float("inf") else 40
        self._tab_width = self.width
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._tabs_ref.items)
        if n == 0:
            return

        tab_height = self._tabs_ref.effective_tab_height
        indicator_height = self._tabs_ref.effective_indicator_height
        content_height = tab_height - indicator_height

        # ✅ theme_manager.current_theme.X 已是 Color 实例，直接使用
        context.draw_rectangle(
            Rect(0, 0, self.width, tab_height),
            fill_color=theme_manager.current_theme.bg_container,
        )

        # 渲染文字（居中）
        if self._disabled:
            color = theme_manager.current_theme.text_disabled
        elif self._is_active:
            color = self._tabs_ref.effective_color
        elif self._hovered:
            color = self._tabs_ref.effective_hover_color
        else:
            color = theme_manager.current_theme.text

        text_w, text_h = self.get_preferred_size()
        text_x = (self.width - text_w) / 2
        text_y = (content_height - text_h) / 2

        from ...core import Font

        font = Font(size=self._font_size, weight=700 if self._is_active else 400)
        context.draw_text(
            self._label,
            Rect(text_x, text_y, text_w, text_h),
            font,
            color,
        )


class Tabs(Component):
    """
    选项卡组件

    Tabs
    ├── _tab_titles (多个 _TabTitle 子组件，等宽排列)
    └── content children (TabItem.child 子组件)

    """

    # ── 声明式属性（reactive_attr）──
    color: Optional[Color] = reactive_attr(default=None, invalidates="layout")
    tab_height: Optional[int] = reactive_attr(default=None, invalidates="layout")
    indicator_height: Optional[int] = reactive_attr(default=None, invalidates="layout")

    # active_key/items/size/font_size 保留手写 property：
    # setter 含条件校验、子组件重建（_rebuild_tab_titles）
    _active_key: str

    @property
    def active_key(self) -> str:
        """当前激活 key（程序赋值静默；用户切换才触发 on_change）。"""
        return self._active_key

    @active_key.setter
    def active_key(self, key: str):
        if key == self._active_key:
            return
        item = self._item_by_key(key)
        if item is None:
            raise ValueError(f"Tabs.active_key 包含未知 key: {key!r}")
        if item.disabled:
            raise ValueError(f"Tabs 不能选中禁用项: {key!r}")
        self._active_key = key
        self._update_child_visibility()
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def on_change(self) -> Optional[Callable[[str], None]]:
        return self._on_change

    @on_change.setter
    def on_change(self, value: Optional[Callable[[str], None]]):
        self._on_change = value

    def _item_by_key(self, key: str) -> Optional[TabItem]:
        for item in self._items:
            if item.key == key:
                return item
        return None

    def _active_index_of(self) -> int:
        for index, item in enumerate(self._items):
            if item.key == self._active_key:
                return index
        return -1

    @property
    def items(self) -> List[TabItem]:
        return self._items

    @items.setter
    def items(self, value: List[TabItem]):
        seen = set()
        for item in value or []:
            if not item.key:
                raise ValueError("TabItem 必须提供非空 key")
            if item.key in seen:
                raise ValueError(f"TabItem key 重复: {item.key!r}")
            seen.add(item.key)
        self._items = value or []
        if self._active_key not in seen:
            self._active_key = ""
        self._rebuild_tab_titles()
        for item in self._items:
            if item.child and item.child not in self._children:
                self.add_child(item.child)
        if not self._active_key:
            for item in self._items:
                if not item.disabled:
                    self._active_key = item.key
                    break
        self._update_child_visibility()
        self.request_layout()

    @property
    def effective_color(self) -> Color:
        """最终生效的主色（用户值优先于主题 primary）。"""
        return resolve_color(self.color, default_token="primary")

    @property
    def effective_hover_color(self) -> Color:
        """悬停色：自定义主色按 AntD 色板派生，否则 colorPrimaryHover。"""
        theme = theme_manager.current_theme
        if self.color is not None:
            return make_variants(self.color, theme=theme).hover
        return theme.primary_hover

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return tabs_metrics(self._size)["font_size"]

    @property
    def font_size(self) -> Optional[int]:
        return self._font_size

    @font_size.setter
    def font_size(self, value: Optional[int]):
        self._font_size = value
        self._rebuild_tab_titles()
        self.request_layout()

    _size: ComponentSize

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        # tab 标题组件快照了字号，size 变化需重建
        self._rebuild_tab_titles()
        self.request_layout()

    @property
    def effective_tab_height(self) -> int:
        """最终生效的选项卡高度（用户值优先于 size 档位默认值）。"""
        if self.tab_height is not None:
            return int(self.tab_height)
        return tabs_metrics(self._size)["tab_height"]

    @property
    def effective_indicator_height(self) -> int:
        """最终生效的指示条高度（用户值优先于 metrics 默认值）。"""
        if self.indicator_height is not None:
            return int(self.indicator_height)
        return tabs_metrics(self._size)["indicator_height"]

    def __init__(
        self,
        items: Optional[List[TabItem]] = None,
        active_key: Optional[str] = None,
        on_change: Optional[Callable[[str], None]] = None,
        color: Optional[Color] = None,
        size: Union[ComponentSize, str] = ComponentSize.MEDIUM,
        tab_height: Optional[int] = None,
        font_size: Optional[int] = None,
        indicator_height: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            items: 选项卡项列表（每项必须有显式唯一 key）
            active_key: 当前激活 key（None 时选择首个可用项）
            on_change: 用户切换回调，接收激活 key
            color: 主题色（指示条颜色）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定选项卡高度/字号的默认值
            tab_height: 选项卡高度（None 使用 size 档位默认值）
            font_size: 标题字体大小（None 使用 size 档位默认值）
            indicator_height: 底部指示条高度（None 时使用 metrics 默认值）
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._on_change = on_change
        self._active_key = ""
        # size setter 有相等性守卫（守卫会先读字段），super 后、setter 前初始化
        self._size = ComponentSize.MEDIUM
        self._items = items or []
        self._tab_titles: List[_TabTitle] = []

        # property 参数走 setter（color/tab_height/font_size/indicator_height 需在 _rebuild_tab_titles 之前赋值；
        # size setter 会触发 _rebuild_tab_titles，须在其后）
        self.color = color
        self.tab_height = tab_height
        self.font_size = font_size
        self.indicator_height = indicator_height
        self.size = self.convert_enum(size, ComponentSize)

        self.items = items or []

        if active_key is not None:
            self.active_key = active_key

        for item in self._items:
            if item.child:
                self.add_child(item.child)
        self._update_child_visibility()

    def on_mount(self):
        """挂载时注册主题监听：主题切换时重建 tab 标题（标题组件快照了主题字号）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        self._rebuild_tab_titles()
        self.request_layout()

    def _on_tab_click(self, idx: int):
        item = self._items[idx]
        if item.disabled or item.key == self._active_key:
            return
        self._active_key = item.key
        self._update_child_visibility()
        self._rebuild_tab_titles()
        if self._on_change:
            self._on_change(item.key)
        self.request_layout()

    def _rebuild_tab_titles(self):
        """重建 tab 标题子组件"""
        # 移除旧的 tab titles（运行期重建：走卸载语义）
        for title in self._tab_titles:
            if title in self._children:
                self.remove_child(title)
        self._tab_titles.clear()

        # 创建新的 tab titles：插回子组件列表前部（与内容 child 的树序一致）
        for i, item in enumerate(self._items):
            is_active = item.key == self._active_key
            title = _TabTitle(
                label=item.label,
                idx=i,
                tabs_ref=self,
                disabled=item.disabled,
                is_active=is_active,
                font_size=self.effective_font_size,
            )
            self._tab_titles.append(title)
            self.insert_child(i, title)

    def _update_child_visibility(self):
        for i, item in enumerate(self._items):
            if item.child:
                item.child.visible = item.key == self._active_key

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, self.effective_tab_height + 100)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else max(constraints.min_width, 300)

        tab_height = self.effective_tab_height

        # 布局内容区域
        content_height = 0.0
        if self._items and 0 <= self._active_index_of() < len(self._items):
            active_child = self._items[self._active_index_of()].child
            if active_child:
                content_constraints = BoxConstraints(
                    min_width=0,
                    max_width=self.width,
                    min_height=0,
                    max_height=constraints.max_height - tab_height,
                )
                child_w, child_h = active_child.layout(content_constraints)
                active_child.set_bounds_internal(0, tab_height, child_w, child_h)
                content_height = child_h

        self.height = tab_height + max(content_height, 50)
        if constraints.max_height != float("inf"):
            self.height = min(self.height, constraints.max_height)
        if constraints.min_height > self.height:
            self.height = constraints.min_height

        # 布局 tab 标题（等宽排列）
        n = len(self._items)
        if n > 0:
            tab_width = self.width / n
            for i, title in enumerate(self._tab_titles):
                title_constraints = BoxConstraints.tight(tab_width, tab_height)
                title.layout(title_constraints)
                title.set_bounds_internal(i * tab_width, 0, tab_width, tab_height)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        n = len(self._items)
        if n == 0:
            return

        tab_width = self.width / n

        # 渲染 tab 标题
        for title in self._tab_titles:
            title.paint(context)

        # 渲染底部横线（theme_manager.current_theme.border_secondary 已是 Color 实例）
        tab_height = self.effective_tab_height
        indicator_height = self.effective_indicator_height
        context.draw_line(
            0,
            tab_height,
            self.width,
            tab_height,
            theme_manager.current_theme.border_secondary,
            1,
        )

        # 渲染指示条（self.color 已归一化为 Color 实例）
        indicator_x = max(0, self._active_index_of()) * tab_width
        indicator_y = tab_height - indicator_height
        context.draw_rectangle(
            Rect(indicator_x, indicator_y, tab_width, indicator_height),
            fill_color=self.effective_color,
        )

        # 渲染内容区域
        if self._items and 0 <= self._active_index_of() < len(self._items):
            active_child = self._items[self._active_index_of()].child
            if active_child:
                active_child.paint(context)

    def find_component_at(self, x, y):
        """tab bar 区域查找 _TabTitle，内容区域查找 active child

        使用局部坐标：x/y 为相对 Tabs 原点的坐标。
        """
        # 先检查是否在组件内
        if not self.contains_point(x, y):
            return None

        # tab bar 区域：局部 y 在 tab bar 高度内
        if 0 <= y < self.effective_tab_height:
            n = len(self._items)
            if n > 0:
                tab_width = self.width / n
                idx = int(x / tab_width)
                if 0 <= idx < len(self._tab_titles):
                    title = self._tab_titles[idx]
                    return title
            return self

        # 内容区域
        if self._items and 0 <= self._active_index_of() < len(self._items):
            active_child = self._items[self._active_index_of()].child
            if active_child and active_child.visible:
                child_x = x - active_child.offset_x
                child_y = y - active_child.offset_y
                result = active_child.find_component_at(child_x, child_y)
                if result:
                    return result

        return self
