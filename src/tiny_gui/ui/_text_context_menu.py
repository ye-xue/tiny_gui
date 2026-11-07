"""文本组件共享右键菜单构造器（Text / Input / Console）。

三个组件的选择/剪贴板能力不同，但菜单结构一致：

- 复制 / 全选为公共项；
- 可编辑组件追加剪切 / 粘贴 / 撤销 / 重做；
- 菜单不接管焦点（``take_focus=False``），避免 FOCUS_OUT 清空文本选区。
"""

from dataclasses import dataclass
from typing import Callable, Optional

from .core import Component


@dataclass(frozen=True)
class TextContextMenuActions:
    """文本组件暴露给右键菜单的命令集合。"""

    copy: Callable[[], None]
    has_selection: Callable[[], bool]
    select_all: Callable[[], None]
    cut: Optional[Callable[[], None]] = None
    paste: Optional[Callable[[], None]] = None
    undo: Optional[Callable[[], None]] = None
    redo: Optional[Callable[[], None]] = None
    can_cut: Optional[Callable[[], bool]] = None
    can_paste: Optional[Callable[[], bool]] = None


def show_text_context_menu(
    owner: Component,
    x: float,
    y: float,
    actions: TextContextMenuActions,
) -> None:
    """在窗口坐标 ``(x, y)`` 打开文本编辑右键菜单。"""
    window = owner.get_root_window()
    if window is None:
        return

    from .navigation.menu import MenuItem

    selected = bool(actions.has_selection())
    can_cut = selected and (actions.can_cut is None or bool(actions.can_cut()))
    can_paste = actions.can_paste is None or bool(actions.can_paste())

    items = []
    if actions.cut is not None:
        items.append(MenuItem("cut", "剪切 (Ctrl+X)", disabled=not can_cut))
    items.append(MenuItem("copy", "复制 (Ctrl+C)", disabled=not selected))
    if actions.paste is not None:
        items.append(MenuItem("paste", "粘贴 (Ctrl+V)", disabled=not can_paste))
    items.append(MenuItem("", "", divided=True))
    items.append(MenuItem("select_all", "全选 (Ctrl+A)"))
    if actions.undo is not None or actions.redo is not None:
        items.append(MenuItem("", "", divided=True))
        items.append(MenuItem("undo", "撤销 (Ctrl+Z)", disabled=actions.undo is None))
        items.append(MenuItem("redo", "重做 (Ctrl+Y)", disabled=actions.redo is None))

    def _on_select(key: str) -> None:
        if key == "copy":
            actions.copy()
        elif key == "cut" and actions.cut is not None:
            actions.cut()
        elif key == "paste" and actions.paste is not None:
            actions.paste()
        elif key == "select_all":
            actions.select_all()
        elif key == "undo" and actions.undo is not None:
            actions.undo()
        elif key == "redo" and actions.redo is not None:
            actions.redo()

    window.context_menu.show(
        items,
        x=float(x),
        y=float(y),
        on_select=_on_select,
        owner=owner,
        take_focus=False,
    )


__all__ = ["TextContextMenuActions", "show_text_context_menu"]
