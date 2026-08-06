"""
Card 卡片组件
将信息聚合在卡片容器中展示（组合式架构）
"""

from typing import Tuple

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens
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
    def shadow(self) -> bool:
        return self._shadow

    @shadow.setter
    def shadow(self, value: bool):
        self._shadow = value
        self.request_repaint()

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

    @property
    def border_radius(self) -> int:
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: int):
        self._border_radius = value
        self._rebuild()

    def __init__(
        self,
        header: str = "",
        sub_header: str = "",
        child: Component = None,
        shadow: bool = True,
        padding: int = DesignTokens.spacing.SPACING_4,
        header_padding: int = DesignTokens.spacing.SPACING_4,
        border_radius: int = DesignTokens.border_radius.RADIUS_MD,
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
            border_radius: 边框圆角半径
        """
        super().__init__(**kwargs)

        # 例外：header/sub_header/padding/header_padding/border_radius 的 setter
        # 均触发 _rebuild() → _build()，而 _build 依赖所有字段已初始化。
        # init 阶段直接赋私有字段，末尾统一调用一次 _build()，避免重复重建及字段未初始化报错。
        self._root = None
        self._header = header
        self._sub_header = sub_header
        self._shadow = shadow
        self._padding = padding
        self._header_padding = header_padding
        self._border_radius = border_radius
        self._child = child

        self._build()

    def _build(self):
        column_children = []

        if self._header or self._sub_header:
            header_texts = []
            if self._header:
                header_text = Text(
                    text=self._header,
                    font_size=DesignTokens.typography.FONT_SIZE_MD,
                    bold=True,
                    type="primary",
                )
                header_texts.append(header_text)
            if self._sub_header:
                sub_text = Text(
                    text=self._sub_header,
                    font_size=DesignTokens.typography.FONT_SIZE_SM,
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

        if self._root and self._root in self._children:
            self._children.remove(self._root)
        self._root = Container(
            child=Column(children=column_children, spacing=0, padding=0),
            color=DesignTokens.colors.bg_white,
            border_radius=self._border_radius,
            border_color=DesignTokens.colors.border_lighter,
            border_width=1,
        )
        self._children.append(self._root)
        self._root.parent = self

    def _rebuild(self):
        self._build()
        if self.is_mounted:
            self.request_layout()

    def _get_header_height(self) -> float:
        if not self._header and not self._sub_header:
            return 0
        h = DesignTokens.typography.FONT_SIZE_MD + self._header_padding * 2
        if self._sub_header:
            h += DesignTokens.typography.FONT_SIZE_SM + 4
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

        # 局部坐标模型：translate 到自身相对父级的位置，所有绘制基于局部 (0,0)
        context.save()
        context.translate(self.offset_x, self.offset_y)

        if self._shadow:
            shadow_color = Color.from_rgba(0, 0, 0, 20)
            # 局部坐标：阴影偏移 (2, 2)
            shadow_rect = Rect(2, 2, self.width, self.height)
            context.draw_rectangle(
                shadow_rect,
                fill_color=shadow_color,
                border_color=None,
                radius=self._border_radius,
            )

        # _root 已通过 set_bounds_internal(0,0,...) 定位，自身会 translate(0,0)
        self._root.render(context)
        context.restore()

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
