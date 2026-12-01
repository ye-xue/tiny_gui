"""
Breadcrumb 面包屑导航组件
显示当前页面的路径层级（组合式架构）
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from ...core import Rect
from ...core.events import EventType
from ...platform.window import CursorType
from ...theme import theme_manager
from .._focus_ring import FocusableMixin, dispatch_click
from .._hit_area import contains_hit, expand_hit_rect
from ..core import BoxConstraints, Component
from ..display import Text
from ..layouts import Container, Row


@dataclass
class BreadcrumbItem:
    """面包屑项（``title`` 为显示文本，``path`` 为应用路由标识）。"""

    title: str
    path: Optional[str] = None


class _BreadcrumbLink(FocusableMixin, Container):
    """可点击面包屑链接项（F-NAV-12）。

    - 悬停：文字切到主题 ``primary`` + 手型光标（antd Breadcrumb hover 语义）；
    - 键盘：可聚焦（FocusManager），Enter / Space 与鼠标点击等价（原生 MOUSE_CLICK
      复用既有点击回调链）；
    - 焦点像素：统一 focus-visible 焦点环（绘制期属性，不改布局）；
    - 命中：视觉矩形外扩到 ≥24 高（AGENTS §18，视觉不变、不挤压布局）。
    """

    def __init__(self, title: str, on_click: Callable, **kwargs):
        theme = theme_manager.current_theme
        self._hovered = False
        self._label = Text(
            text=title,
            font_size=theme.font_size_base,
            color=theme.text_secondary,
        )
        super().__init__(child=self._label, on_click=on_click, **kwargs)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        # FocusableMixin 的焦点监听注册在捕获阶段（FocusManager 以 AT_TARGET 派发时
        # 不会触发），这里用目标阶段监听保证焦点环失效（F-NAV-12）。
        self.on(EventType.FOCUS_IN, self._on_focus_repaint)
        self.on(EventType.FOCUS_OUT, self._on_focus_repaint)
        self._init_focusable()

    def _on_focus_repaint(self, event=None) -> None:
        self.request_repaint()

    def _handle_mouse_enter(self, event=None):
        if self._hovered:
            return
        self._hovered = True
        self._label.color = theme_manager.current_theme.primary
        self.set_cursor(CursorType.HAND)
        self.request_repaint()

    def _handle_mouse_leave(self, event=None):
        if not self._hovered:
            return
        self._hovered = False
        self._label.color = theme_manager.current_theme.text_secondary
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_key_down(self, event) -> None:
        """键盘激活：Enter / Space 与鼠标点击等价。"""
        if event.target is not self or not self.is_focused():
            return
        key = getattr(event, "key", None)
        if key is None:
            return
        if key.key_name in ("Enter", "Space"):
            dispatch_click(self)
            event.stop_propagation()

    def render(self, context):
        super().render(context)
        self.paint_focus_ring(
            context,
            Rect(0, 0, self.width, self.height),
            radius=theme_manager.current_theme.border_radius_sm,
        )

    def find_component_at(self, x: float, y: float):
        """命中矩形外扩到 ≥24（垂直方向），负局部坐标不做 int 截断。"""
        if not self.visible:
            return None
        hit = expand_hit_rect(0, 0, self.width, self.height)
        if not contains_hit(hit, x, y):
            return None
        return self


class Breadcrumb(Component):
    """
    面包屑导航组件

    组合式架构：
    Breadcrumb
    └── _root (Row)
        ├── Container(Text("首页", clickable))
        ├── Text(" / ")  ← 分隔符
        ├── Container(Text("产品", clickable))
        ├── Text(" / ")
        └── Text("详情")  ← 最后一项不可点击

    特性：
    - 支持自定义分隔符
    - 支持点击导航
    - 支持自定义项目

    用法：
        Breadcrumb(items=[
            BreadcrumbItem("首页", "/home"),
            BreadcrumbItem("用户管理", "/users"),
            BreadcrumbItem("用户详情"),
        ])

    """

    @property
    def items(self) -> List["BreadcrumbItem"]:
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self._rebuild()

    @property
    def on_click(self):
        """点击可导航项回调（接收 item 与原生 Event）。"""
        return self._on_item_click

    @on_click.setter
    def on_click(self, value):
        self._on_item_click = value

    @property
    def separator(self) -> str:
        return self._separator

    @separator.setter
    def separator(self, value: str):
        self._separator = value
        self._rebuild()

    def __init__(
        self,
        items: Optional[List[BreadcrumbItem]] = None,
        separator: str = "/",
        on_click: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            items: 面包屑项列表（None 表示空列表）
            separator: 分隔符字符串
            on_click: 点击可导航项回调，接收 (item, event)
            **kwargs: 基类 Component 参数
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）；_items/_separator/_root 为手写 property 的存储字段，
        # super 后、_rebuild（同时依赖三者）使用前初始化
        self._items = items or []
        self._separator = separator
        self._root: Optional[Row] = None
        #: 可点击链接项（焦点注册 / 扩展命中按该列表判定）
        self._links: List[_BreadcrumbLink] = []
        self._on_item_click = on_click
        # Breadcrumb 的 on_click 是条目回调，不参与基类便捷事件转发
        self._event_callbacks.pop(EventType.MOUSE_CLICK, None)

        # 初次重建（_items/_separator/_root 已就绪）
        self._rebuild()

    def _rebuild(self):
        row_children: List[Component] = []
        links: List[_BreadcrumbLink] = []

        for i, item in enumerate(self._items):
            is_last = i == len(self._items) - 1

            if is_last or not item.path:
                item_text = Text(text=item.title, font_size=theme_manager.current_theme.font_size_base)
                row_children.append(item_text)
            else:
                link = _BreadcrumbLink(
                    item.title,
                    on_click=lambda event, it=item: self._handle_item_click(it, event),
                )
                row_children.append(link)
                links.append(link)

            if not is_last:
                sep_text = Text(text=f" {self._separator} ", font_size=theme_manager.current_theme.font_size_base, color=theme_manager.current_theme.text_placeholder)
                row_children.append(sep_text)

        old_root = self._root
        new_root = Row(children=row_children, spacing=0, padding=0)
        self._links = links
        if old_root is not None and old_root in self._children:
            # 运行期重建：旧 root 走卸载（on_unmount / 绑定清理），新 root 立即挂载
            self.replace_child(old_root, new_root)
        else:
            self.add_child(new_root)
        self._root = new_root

        if self.is_mounted:
            self.request_layout()

    def _handle_item_click(self, item: BreadcrumbItem, event):
        if self._on_item_click is not None:
            self._on_item_click(item, event)
        event.stop_propagation()

    def on_mount(self):
        """挂载时注册主题监听：子 Text 的颜色是构建时快照。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        self._rebuild()

    def get_preferred_size(self) -> Tuple[float, float]:
        line_h = float(theme_manager.current_theme.font_size_base + 4)
        if self._root is None:
            return (0.0, line_h)
        # 宽度按内容测量而不是固定 300：窄约束下容器按固定值预留会压邻组件
        width, height = self._root.get_preferred_size()
        return (float(width), max(float(height), line_h))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._root:
            self.width = 0
            self.height = 0
            return (0, 0)

        w, h = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, w, h)
        self.width = w
        self.height = h
        return (w, h)

    def render(self, context):
        if not self._root:
            return
        self._root.paint(context)

    def find_component_at(self, x, y):
        if not self.visible or not self._root:
            return None
        if 0 <= x <= self.width and 0 <= y <= self.height:
            result = self._root.find_component_at(x, y)
            if result is not None:
                return result
        # 链接命中区 ≥24 高（AGENTS §18）：越过布局矩形 / Row 的 contains 守卫，
        # 按链接项的视觉矩形外扩后判定；只扩大命中，不改变视觉与布局。
        for link in self._links:
            if not link.visible:
                continue
            hit = expand_hit_rect(link.offset_x, link.offset_y, link.width, link.height)
            if contains_hit(hit, x, y):
                return link
        return None

    @property
    def is_mounted(self) -> bool:
        """只读转发基类挂载标志（不可写：挂载状态只应由生命周期系统管理）"""
        return getattr(self, "_is_mounted", False)
