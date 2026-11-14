"""Flutter 风格布局原语：``HBox`` / ``VBox``。

公共布局词汇收敛为 Ant Design（``Row`` / ``Col`` 指向 24 栅格，见 ``grid.py``）；
本模块保留约束布局的低层逃生口，不提供 AntD 语义。
"""

from typing import Tuple, Union, cast

from ..enums import CrossAxisAlignment, MainAxisAlignment, MainAxisSize
from ._flex_container import _FlexContainer

__all__ = ["HBox", "VBox"]


def normalize_justify(owner, value: Union[MainAxisAlignment, str]) -> MainAxisAlignment:
    """把 AntD / CSS 风格的 justify 字符串统一为 MainAxisAlignment。"""
    if isinstance(value, str):
        key = value.strip().lower()
        if key in ("flex-start", "normal"):
            value = "start"
        elif key == "flex-end":
            value = "end"
    return cast(MainAxisAlignment, owner.convert_enum(value, MainAxisAlignment))


def normalize_align(owner, value: Union[CrossAxisAlignment, str]) -> CrossAxisAlignment:
    """把 AntD / CSS 风格的 align 字符串统一为 CrossAxisAlignment。"""
    if isinstance(value, str):
        key = value.strip().lower()
        if key in ("flex-start", "normal", "top"):
            value = "start"
        elif key in ("flex-end", "bottom"):
            value = "end"
        elif key == "middle":
            value = "center"
    return cast(CrossAxisAlignment, owner.convert_enum(value, CrossAxisAlignment))


class HBox(_FlexContainer):
    """水平布局原语（原 ``Row``）：子组件从左到右排列。

    保留 Flutter 语义：``spacing`` / ``main_axis_align`` / ``cross_axis_align`` /
    ``main_axis_size``；AntD 布局请使用 ``Row`` / ``Col`` 栅格或 ``Flex``。
    """

    _is_horizontal = True
    _default_main_axis_size = MainAxisSize.MAX
    _default_cross_axis_align = CrossAxisAlignment.CENTER

    def get_preferred_size(self) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)

        total_width = 0.0
        max_height = 0.0

        for child in children:
            w, h = child.get_preferred_size()
            total_width += w + self.spacing
            max_height = max(max_height, h)

        total_width += self.padding * 2 - self.spacing
        return (total_width, max_height + self.padding * 2)


class VBox(_FlexContainer):
    """垂直布局原语（原 ``Column``）：子组件从上到下排列。

    保留 Flutter 语义；AntD 布局请使用 ``Flex(vertical=True)`` 或 ``Space(direction="vertical")``。
    """

    _is_horizontal = False
    _default_main_axis_size = MainAxisSize.MAX
    _default_cross_axis_align = CrossAxisAlignment.CENTER

    def get_preferred_size(self) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)

        max_width = 0.0
        total_height = 0.0

        for child in children:
            w, h = child.get_preferred_size()
            max_width = max(max_width, w)
            total_height += h + self.spacing

        total_height += self.padding * 2 - self.spacing
        return (max_width + self.padding * 2, total_height)
