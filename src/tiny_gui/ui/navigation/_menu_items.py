"""菜单项数据模型与共享绘制辅助（Menu / ContextMenu）。"""

from typing import TYPE_CHECKING, List, Optional

from ...core import Color, Font, Rect
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component

if TYPE_CHECKING:  # pragma: no cover - 仅类型检查
    from ..command import Command

# 共享布局常量（逻辑像素）
DIVIDER_HEIGHT = 9.0
POPUP_GAP = 2.0
WINDOW_MARGIN = 4.0
ARROW_SIZE = 12.0
ITEM_PAD_X = 12.0


class MenuItem:
    """菜单项（Menu / ContextMenu 共用数据模型）"""

    def __init__(
        self,
        key: str,
        label: str,
        icon: str = "",
        children: Optional[List["MenuItem"]] = None,
        disabled: bool = False,
        divided: bool = False,
        shortcut: str = "",
        checked: Optional[bool] = None,
        **extra,
    ):
        self.key = key
        self.label = label
        self.icon = icon
        self.children = children
        self.disabled = disabled
        self.divided = divided
        self.shortcut = shortcut
        self.checked = checked
        self.expanded = False
        self.extra = extra

    @classmethod
    def from_command(cls, command: "Command") -> "MenuItem":
        """在菜单打开时快照命令的启用态 / 勾选态 / 快捷键。"""
        return cls(
            key=command.key,
            label=command.label,
            icon=command.icon or "",
            disabled=not command.is_enabled(),
            shortcut=command.shortcut,
            checked=command.is_checked(),
        )

    @classmethod
    def from_dict(
        cls,
        data: dict,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> "MenuItem":
        known_fields = {
            key_field,
            label_field,
            icon_field,
            children_field,
            disabled_field,
            divided_field,
            "shortcut",
            "checked",
        }
        extra = {k: v for k, v in data.items() if k not in known_fields}

        children = None
        raw_children = data.get(children_field)
        if raw_children:
            children = [
                cls.from_dict(child, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
                for child in raw_children
            ]

        raw_icon = data.get(icon_field, "")
        if hasattr(raw_icon, "_text") and hasattr(raw_icon, "icon_size"):
            icon = raw_icon
        elif raw_icon:
            icon = str(raw_icon)
        else:
            icon = ""

        return cls(
            key=str(data.get(key_field, "")),
            label=str(data.get(label_field, "")),
            icon=icon,
            children=children,
            disabled=bool(data.get(disabled_field, False)),
            divided=bool(data.get(divided_field, False)),
            shortcut=str(data.get("shortcut", "")),
            checked=data.get("checked"),
            **extra,
        )

    @classmethod
    def from_list(
        cls,
        data_list: list,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> List["MenuItem"]:
        return [
            cls.from_dict(item, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
            for item in data_list
        ]


def is_divider_item(item: MenuItem) -> bool:
    """空标签 + divided 的项表示独立分割线（整行渲染为一根线）。"""
    return item.divided and not item.label and not item.icon and not item.children


def render_menu_icon(
    context: IGraphicsContext,
    icon,
    x: float,
    y: float,
    w: float,
    h: float,
    font: Font,
    color: Color,
    host: Component,
) -> None:
    """把菜单项图标绘制到 ``(x, y, w, h)`` 槽位（字符串 / 组件图标共用）。"""
    if not icon:
        return
    if isinstance(icon, str):
        context.draw_text(icon, Rect(x, y, w, h), font, color)
    elif hasattr(icon, "_text") and icon._text:
        context.draw_text(icon._text, Rect(x, y, w, h), font, color)
    elif hasattr(icon, "paint") and hasattr(icon, "layout"):
        # 组件形态图标（Icon / Svg 组件实例，如 ui.display.icons 库）：
        # 取槽位内最大正方形居中布局后绘制；颜色跟随菜单项状态。
        icon_size = min(w, h)
        if hasattr(icon, "color"):
            icon.color = color
        icon.parent = host
        icon.layout(BoxConstraints.tight(icon_size, icon_size))
        icon.set_bounds_internal(x + (w - icon_size) / 2, y + (h - icon_size) / 2, icon_size, icon_size)
        icon.update_absolute_position()
        icon.paint(context)


__all__ = [
    "ARROW_SIZE",
    "DIVIDER_HEIGHT",
    "ITEM_PAD_X",
    "MenuItem",
    "POPUP_GAP",
    "WINDOW_MARGIN",
    "is_divider_item",
    "render_menu_icon",
]
