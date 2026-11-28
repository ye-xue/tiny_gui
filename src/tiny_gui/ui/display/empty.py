"""空状态组件：图标 + 标题 + 描述 + 操作。"""

from typing import List, Optional, Union

from ...theme import theme_manager
from .._metrics import empty_metrics
from ..core import Component
from ..layouts import Column
from .icon import Icon
from .text import Text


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
        image: Optional[Union[str, Component]] = "📭",
        children: Optional[List[Component]] = None,
        key=None,
        **kwargs,
    ):
        t = theme_manager.current_theme
        self._image: Optional[Union[str, Component]] = image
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
            padding=t.spacing_md,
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
        if self._image is value:
            return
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
        if self._image is None:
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
        self.padding = t.spacing_md
        if isinstance(self._image_widget, Icon):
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
