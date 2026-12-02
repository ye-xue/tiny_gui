"""空状态组件：图标 + 标题 + 描述 + 操作。"""

from typing import List, Optional, Tuple, Union

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._empty_state import EMPTY_IMAGE
from .._metrics import empty_metrics
from ..core import BoxConstraints, Component
from ..layouts import Column
from .icon import Icon
from .text import Text

# 构造器默认图形哨兵：仅未显式传 image 时用矢量插画替换历史 Emoji（F-DA-27）；
# 显式传入的字符串（含 create_empty_view 传入的 EMPTY_IMAGE）仍按文本图标绘制。
_DEFAULT_IMAGE_ARG = object()

# 默认空态图形：主题 token 绘制的简化「空盒子」矢量插画（F-DA-27）。
# 站点/尺寸全部在 layout / render 时动态读取主题与 empty_metrics，跨平台一致，
# 颜色可随主题染色（不再用 Emoji 兜底）。
_BOX_RATIO_X = 0.14
_BOX_RATIO_Y = 0.22
_BOX_RATIO_W = 0.72
_BOX_RATIO_H = 0.56


class _EmptyGraphic(Component):
    """Empty 默认图形（矢量插画，可主题染色）。

    ``size=None`` 时随 ``empty_metrics()["icon_size"]`` 动态取值（紧凑 / 组件覆盖生效）。
    """

    _size: Optional[float]

    def __init__(self, size: Optional[float] = None, **kwargs):
        super().__init__(**kwargs)
        self._size = float(size) if size is not None else None

    @property
    def size(self) -> float:
        if self._size is not None:
            return self._size
        return float(empty_metrics()["icon_size"])

    @size.setter
    def size(self, value: Optional[float]):
        new_value = None if value is None else float(value)
        if self._size == new_value:
            return
        self._size = new_value
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        side = self.size
        return (side, side)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        side = self.size
        self.width = max(constraints.min_width, min(side, constraints.max_width))
        self.height = max(constraints.min_height, min(side, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        t = theme_manager.current_theme
        side = min(self.width, self.height)
        if side <= 0:
            return
        # 盒体：主题填充 + 次级边框（信息层级：图形弱于标题 / 说明）
        context.draw_rectangle(
            Rect(side * _BOX_RATIO_X, side * _BOX_RATIO_Y, side * _BOX_RATIO_W, side * _BOX_RATIO_H),
            fill_color=t.fill_quaternary,
            border_color=t.border_secondary,
            border_width=1,
            radius=t.border_radius_sm,
        )
        # 盒口横线（text_quaternary 描边语义）
        line_h = max(1.0, side * 0.05)
        context.draw_rectangle(
            Rect(side * 0.24, side * 0.56, side * 0.52, line_h),
            fill_color=t.text_quaternary,
            border_color=None,
            radius=line_h / 2,
        )
        # 顶部小圆点（装饰，可主题染色）
        dot = max(2.0, side * 0.10)
        context.draw_ellipse(
            Rect((side - dot) / 2, side * 0.10, dot, dot),
            fill_color=t.text_quaternary,
        )


class Empty(Column):
    """居中的空状态提示，可放在 ListView / Tree / Container 中。

    用法::

        Empty()
        Empty(description="没有匹配结果", details="试试调整筛选条件")
        Empty(description="暂无数据", children=[Button(text="新建", type="primary")])
    """

    def __init__(
        self,
        description: str = "暂无数据",
        details: Optional[str] = None,
        image: Optional[Union[str, Component]] = _DEFAULT_IMAGE_ARG,  # type: ignore[assignment]
        children: Optional[List[Component]] = None,
        key=None,
        **kwargs,
    ):
        t = theme_manager.current_theme
        # 未显式传 image：对外属性保持历史默认值 "📭"，内部标记使用矢量插画
        if image is _DEFAULT_IMAGE_ARG:
            self._image_is_default = True
            self._image: Optional[Union[str, Component]] = EMPTY_IMAGE
        else:
            self._image_is_default = False
            self._image = image
        self._image_widget: Optional[Component] = None
        self._details = details
        self._description_widget = Text(
            text=description,
            font_size=t.font_size_lg,
            color=t.text_secondary,
            selectable=False,
        )
        self._details_widget: Optional[Text] = None

        parts: List[Component] = []
        self._rebuild_image_widget()
        image_widget: Optional[Component] = self._image_widget
        if image_widget is not None:
            parts.append(image_widget)
        parts.append(self._description_widget)
        if details:
            self._details_widget = Text(
                text=details,
                font_size=t.font_size_sm,
                color=t.text_tertiary,
                selectable=False,
            )
            parts.append(self._details_widget)
        if children:
            parts.extend(children)

        super().__init__(
            children=parts,
            spacing=t.spacing_xs,
            padding=empty_metrics()["padding"],
            main_axis_align="center",
            main_axis_size="max",
            cross_axis_align="center",
            key=key,
            **kwargs,
        )

    # ==================== 内容属性 ====================

    @property
    def description(self) -> str:
        return str(self._description_widget.text)

    @description.setter
    def description(self, value: str):
        self._description_widget.text = value
        self.request_layout()

    @property
    def details(self) -> Optional[str]:
        """次级说明（原生扩展，非 AntD 参数）。"""
        return self._details

    @details.setter
    def details(self, value: Optional[str]):
        if self._details == value:
            return
        self._details = value
        t = theme_manager.current_theme
        if value:
            if self._details_widget is None:
                self._details_widget = Text(
                    text=value,
                    font_size=t.font_size_sm,
                    color=t.text_tertiary,
                    selectable=False,
                )
                index = self._children.index(self._description_widget) + 1
                self.insert_child(index, self._details_widget)
            else:
                self._details_widget.text = value
        elif self._details_widget is not None:
            self.remove_child(self._details_widget)
            self._details_widget = None
        self.request_layout()

    @property
    def image(self) -> Optional[Union[str, Component]]:
        return self._image

    @image.setter
    def image(self, value: Optional[Union[str, Component]]):
        if not self._image_is_default and self._image is value:
            return
        self._image_is_default = False
        self._image = value
        old = self._image_widget
        self._rebuild_image_widget()
        if old is not None:
            self.remove_child(old)
        if self._image_widget is not None:
            self.insert_child(0, self._image_widget)
        self.request_layout()

    def _rebuild_image_widget(self) -> None:
        t = theme_manager.current_theme
        if self._image_is_default:
            # 默认图形：主题 token 绘制的矢量插画（不再用 Emoji，F-DA-27）
            self._image_widget = _EmptyGraphic()
        elif self._image is None:
            self._image_widget = None
        elif isinstance(self._image, Component):
            self._image_widget = self._image
        else:
            self._image_widget = Icon(
                text=str(self._image), size=int(empty_metrics()["icon_size"]), color=t.text_quaternary
            )

    # ==================== 主题 ====================

    def _apply_theme(self):
        t = theme_manager.current_theme
        self.spacing = t.spacing_xs
        # 容器内边距走 empty_metrics（compact 主题 16 → 12；组件覆盖同样生效）
        self.padding = empty_metrics()["padding"]
        if isinstance(self._image_widget, _EmptyGraphic):
            # 默认矢量图形：尺寸走 empty_metrics（切主题 / components 覆盖时重读）
            self._image_widget.size = float(empty_metrics()["icon_size"])
        elif isinstance(self._image_widget, Icon):
            # 图标尺寸来自 empty metrics（B3-11）：切主题 / components 覆盖时必须重读
            self._image_widget.size = float(empty_metrics()["icon_size"])
            self._image_widget.color = t.text_quaternary
        self._description_widget.font_size = t.font_size_lg
        self._description_widget.color = t.text_secondary
        if self._details_widget is not None:
            self._details_widget.font_size = t.font_size_sm
            self._details_widget.color = t.text_tertiary
        self.request_layout()
        self.request_repaint()

    def _on_theme_changed(self, theme_name: str):
        self._apply_theme()

    def on_mount(self):
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()


__all__ = ["Empty"]
