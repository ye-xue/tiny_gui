"""空状态组件：图标 + 标题 + 描述 + 操作。"""

from typing import List, Optional, Union

from ...theme import theme_manager
from ..core import Component
from ..layouts import Column
from .icon import Icon
from .text import Text

_ICON_SIZE = 48


class EmptyState(Column):
    """居中的空状态提示，可放在 ListView / Tree / Container 中。

    用法::

        EmptyState()
        EmptyState(text="没有匹配结果", description="试试调整筛选条件")
        EmptyState(text="暂无数据", action=Button(text="新建", type="primary"))
    """

    def __init__(
        self,
        text: str = "暂无数据",
        description: Optional[str] = None,
        icon: Optional[Union[str, Component]] = "📭",
        action: Optional[Component] = None,
        children: Optional[List[Component]] = None,
        key=None,
        **kwargs,
    ):
        t = theme_manager.current_theme
        self._icon_widget: Optional[Icon] = None
        self._text_widget = Text(
            text=text,
            font_size=t.font_size_lg,
            color=t.text_secondary,
            selectable=False,
        )
        self._desc_widget: Optional[Text] = None

        parts: List[Component] = []
        if icon is not None:
            if isinstance(icon, Component):
                parts.append(icon)
            else:
                self._icon_widget = Icon(text=str(icon), size=_ICON_SIZE, color=t.text_quaternary)
                parts.append(self._icon_widget)
        parts.append(self._text_widget)
        if description:
            self._desc_widget = Text(
                text=description,
                font_size=t.font_size_sm,
                color=t.text_tertiary,
                selectable=False,
            )
            parts.append(self._desc_widget)
        if action is not None:
            parts.append(action)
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

    def _apply_theme(self):
        t = theme_manager.current_theme
        self.spacing = t.spacing_xs
        self.padding = t.spacing_md
        if self._icon_widget is not None:
            self._icon_widget.color = t.text_quaternary
        self._text_widget.font_size = t.font_size_lg
        self._text_widget.color = t.text_secondary
        if self._desc_widget is not None:
            self._desc_widget.font_size = t.font_size_sm
            self._desc_widget.color = t.text_tertiary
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


__all__ = ["EmptyState"]
