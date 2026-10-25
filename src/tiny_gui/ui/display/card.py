"""
Card 卡片组件
将信息聚合在卡片容器中展示（组合式架构）
"""

from typing import List, Optional, Tuple

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ...theme import Theme, theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..layouts import Column, Container
from .divider import Divider
from .text import Text


class Card(Component):
    """
    卡片组件

    组合式架构：
    Card
    └── _root (Container, 白色背景 + 圆角 + 边框)
        └── Column
            ├── Container (header: 标题 + 副标题)
            ├── Divider (header 存在时)
            └── Container (child 内容)

    特性：
    - 支持标题和副标题
    - 支持卡片头部和内容区域
    - 支持阴影效果
    - 支持自定义内边距
    - 支持圆角

    用法：
        Card(
            header="卡片标题",
            child=Text(text="卡片内容")
        )

        Card(
            header="用户信息",
            sub_header="基本信息",
            children=[Text(text="姓名：张三"), Text(text="年龄：25")]
        )
    """

    # ── 声明式属性（reactive_attr）──
    shadow = reactive_attr(default=True, invalidates="repaint")

    # header/sub_header/padding/header_padding/border_radius 保留手写 property：setter 触发 _rebuild()

    @property
    def header(self) -> str:
        return self._header

    @header.setter
    def header(self, value: str):
        self._header = value
        self._rebuild()

    @property
    def sub_header(self) -> str:
        return self._sub_header

    @sub_header.setter
    def sub_header(self, value: str):
        self._sub_header = value
        self._rebuild()

    @property
    def padding(self) -> int:
        return self._padding

    @padding.setter
    def padding(self, value: int):
        self._padding = value
        self._rebuild()

    @property
    def header_padding(self) -> int:
        return self._header_padding

    @header_padding.setter
    def header_padding(self, value: int):
        self._header_padding = value
        self._rebuild()

    _border_radius: Optional[int]

    @property
    def border_radius(self) -> Optional[int]:
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: Optional[int]):
        if self._border_radius == value:
            return
        self._border_radius = value
        self._rebuild()

    @property
    def effective_border_radius(self) -> int:
        """最终生效的圆角（用户值优先于主题 border_radius）。"""
        if self._border_radius is not None:
            return self._border_radius
        return theme_manager.current_theme.border_radius

    def __init__(
        self,
        header: str = "",
        sub_header: str = "",
        child: Optional[Component] = None,
        shadow: bool = True,
        padding: int = 16,
        header_padding: int = 16,
        border_radius: Optional[int] = None,
        **kwargs,
    ):
        """
        Args:
            header: 卡片标题
            sub_header: 卡片副标题
            child: 卡片内容子组件
            shadow: 是否显示阴影
            padding: 内容区域内边距
            header_padding: 标题区域内边距
            border_radius: 边框圆角半径（None 时使用主题 border_radius）
        """
        super().__init__(**kwargs)

        # 例外：header/sub_header/padding/header_padding/border_radius 的 setter
        # 均触发 _rebuild() → _build()，而 _build 依赖所有字段已初始化。
        # init 阶段直接赋私有字段，末尾统一调用一次 _build()，避免重复重建及字段未初始化报错。
        self._root: Optional[Container] = None
        self._header = header
        self._sub_header = sub_header
        self.shadow = shadow
        self._padding = padding
        self._header_padding = header_padding
        self._border_radius = border_radius
        self._child = child
        # 当前子树烘焙时的主题实例（切主题后需重建，见 on_mount/_on_theme_changed）
        self._built_theme: Optional[Theme] = None

        self._build()

    def on_mount(self):
        """挂载时注册主题监听，并补建主题快照（构造后/卸载期间切主题也能生效）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)
        if self._built_theme is not theme_manager.current_theme:
            self._build()
            self.request_layout()

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _build(self):
        column_children: List[Component] = []

        if self._header or self._sub_header:
            header_texts: List[Component] = []
            if self._header:
                header_text = Text(
                    text=self._header,
                    font_size=theme_manager.current_theme.font_size_lg,
                    bold=True,
                    type="default",
                )
                header_texts.append(header_text)
            if self._sub_header:
                sub_text = Text(
                    text=self._sub_header,
                    font_size=theme_manager.current_theme.font_size_sm,
                    type="default",
                )
                header_texts.append(sub_text)

            header_container = Container(
                child=Column(
                    children=header_texts,
                    spacing=4,
                    padding=0,
                ),
                padding=self._header_padding,
            )
            column_children.append(header_container)
            column_children.append(Divider())

        if self._child:
            content_container = Container(
                child=self._child,
                padding=self._padding,
            )
            column_children.append(content_container)

        old_root = self._root
        new_root = Container(
            child=Column(children=column_children, spacing=0, padding=0),
            color=theme_manager.current_theme.bg_container,
            border_radius=self.effective_border_radius,
            border_color=theme_manager.current_theme.border_secondary,
            border_width=1,
        )
        if old_root is not None and old_root in self._children:
            # 运行期重建：卸载旧 root（含 on_unmount 与绑定清理），新 root
            # 随父组件立即挂载；复用子组件在新树中重新挂载并重建绑定
            self.replace_child(old_root, new_root)
        else:
            self.add_child(new_root)
        self._root = new_root
        self._built_theme = theme_manager.current_theme

    def _rebuild(self):
        self._build()
        if self.is_mounted:
            self.request_layout()

    def _get_header_height(self) -> float:
        if not self._header and not self._sub_header:
            return 0
        h = theme_manager.current_theme.font_size_lg + self._header_padding * 2
        if self._sub_header:
            h += theme_manager.current_theme.font_size_sm + 4
        return h

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, 200)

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

    def render(self, context: IGraphicsContext):
        if not self._root:
            return

        if self.shadow:
            # ✅ 阴影使用主题 shadow_light_color token（antd boxShadowTertiary 语义）
            shadow_color = theme_manager.current_theme.shadow_light_color
            # 局部坐标：阴影偏移 (2, 2)
            shadow_rect = Rect(2, 2, self.width, self.height)
            context.draw_rectangle(
                shadow_rect,
                fill_color=shadow_color,
                border_color=None,
                radius=self.effective_border_radius,
            )

        self._root.paint(context)

    def _on_theme_changed(self, theme_name: str):
        """主题切换：重建内部子树（复用用户 child，不丢用户组件状态）。"""
        self._rebuild()

    def find_component_at(self, x, y):
        if not self._root:
            return None
        return self._root.find_component_at(x, y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height

    @property
    def is_mounted(self) -> bool:
        return getattr(self, "_is_mounted", False)

    @is_mounted.setter
    def is_mounted(self, value: bool):
        self._is_mounted = value
