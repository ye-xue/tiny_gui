"""VirtualTable 列筛选下拉面板（FilterDropdown）。

- 独立 ``AnchoredPanel``：锚定表头筛选图标，边缘自动翻转 / 夹取；
- 有 ``filters`` 时显示选项列表（单选，点击即应用）；
- 无选项时显示包含匹配输入框 + 清除 / 应用按钮；
- 外点关闭并消费点击（避免同一次点击继续触发表头排序）。
"""

from typing import Any, Callable, List, Optional, Protocol, Tuple

from ....core.events import EventType
from ....theme import theme_manager
from ..._component_tokens import surface_colors
from ...core import BoxConstraints, Component
from ...form import Input
from ...layouts import Column, Container, ListView, Row, SizedBox
from ...overlay.anchored_panel import AnchoredPanel
from ..button import Button
from ..text import Text
from .column import TableColumn


class _FilterTable(Protocol):
    def set_filter(self, col_key: str, filter_value: Any) -> None: ...

    def clear_filter(self, col_key: Optional[str] = None) -> None: ...

    def get_filter(self, col_key: str) -> Any: ...


class FilterDropdown(AnchoredPanel):
    """单列筛选面板。"""

    WIDTH = 220

    def __init__(
        self,
        table: _FilterTable,
        column: TableColumn,
        anchor_rect_provider: Callable[[], Optional[Tuple[float, float, float, float]]],
        on_close: Optional[Callable[[], None]] = None,
    ):
        self._table = table
        self._column = column
        self._on_close = on_close
        self._closed = False
        self._input: Optional[Input] = None
        self._content = self._build_content()
        super().__init__(
            table,  # type: ignore[arg-type]
            anchor_rect_provider=anchor_rect_provider,
            preferred_side="bottom",
            gap=4.0,
            margin=4.0,
            cross_axis_align="end",
            dismiss_on_outside_click=True,
            consume_outside_press=True,
        )
        self._visible = False
        self.add_child(self._content)
        self.on(EventType.KEY_DOWN, self._handle_key_down, capture=True)

    # ==================== 内容 ====================

    def _build_content(self) -> Container:
        t = theme_manager.current_theme
        current = self._table.get_filter(self._column.key)
        header = Text(text=f"筛选：{self._column.title}", font_size=12, color=theme_manager.current_theme.text_secondary)

        rows: List[Any] = [header, SizedBox(height=2)]
        options = self._column.filters or []
        if options:
            option_rows: List[Component] = [self._option_row(option, current) for option in options]
            list_height = int(min(240.0, max(30.0, len(option_rows) * 30.0 + max(0, len(option_rows) - 1) * 2)))
            rows.append(
                SizedBox(
                    width=self.WIDTH - 24,
                    height=int(list_height),
                    child=ListView(children=option_rows, spacing=2),
                )
            )
            if current not in (None, ""):
                rows.append(
                    Container(
                        height=30,
                        padding=(8, 0, 8, 0),
                        border_radius=t.border_radius_sm,
                        on_click=self._clear,
                        child=Text(text="清除筛选", font_size=12, color=theme_manager.current_theme.text_secondary),
                    )
                )
        else:
            self._input = Input(
                value="" if current is None else str(current),
                placeholder="输入包含的值",
                on_press_enter=self._apply_input,
            )
            rows.extend(
                [
                    SizedBox(width=self.WIDTH - 24, child=self._input),
                    SizedBox(height=4),
                    Row(
                        children=[
                            Button(text="清除", size="small", on_click=self._clear),
                            SizedBox(width=8),
                            Button(text="应用", size="small", type="primary", on_click=self._submit_input),
                        ]
                    ),
                ]
            )

        return Container(
            width=self.WIDTH,
            padding=12,
            color=t.bg_elevated,
            border_color=t.border_secondary,
            border_width=1,
            border_radius=t.border_radius,
            child=Column(spacing=4, children=rows),
        )

    @staticmethod
    def _option_value(option: Any) -> Any:
        if isinstance(option, dict):
            return option.get("value", option.get("label", ""))
        return option

    @classmethod
    def _option_label(cls, option: Any) -> str:
        if isinstance(option, dict):
            return str(option.get("label", option.get("value", "")))
        return str(option)

    def _option_row(self, option: Any, current: Any) -> Container:
        t = theme_manager.current_theme
        value = self._option_value(option)
        selected = current is not None and str(current) == str(value)
        return Container(
            height=30,
            padding=(8, 0, 8, 0),
            border_radius=t.border_radius_sm,
            color=surface_colors(t).bg if selected else None,
            on_click=lambda event, opt=value: self._apply(opt),
            child=Row(
                children=[
                    SizedBox(
                        width=18,
                        child=Text(
                            text="✓" if selected else "",
                            font_size=12,
                            color=t.primary if selected else t.text_secondary,
                        ),
                    ),
                    Text(
                        text=self._option_label(option),
                        font_size=13,
                        color=t.primary if selected else t.text,
                    ),
                ]
            ),
        )

    # ==================== 应用 / 关闭 ====================

    def _apply(self, value: Any) -> None:
        self.hide()
        self._table.set_filter(self._column.key, value)

    def _apply_input(self, event=None) -> None:
        text = self._input.value if self._input is not None else ""
        if text:
            self._apply(text)
        else:
            self._clear()

    def _submit_input(self, event=None) -> None:
        self._apply_input()

    def _clear(self, event=None) -> None:
        self.hide()
        self._table.clear_filter(self._column.key)

    # ==================== 生命周期 ====================

    def _on_show(self):
        self._closed = False
        if self._input is not None:
            self._input.request_focus()

    def _on_hide(self):
        if self._closed:
            return
        self._closed = True
        root = self.get_root_window()
        focus_manager = getattr(root, "focus_manager", None) if root is not None else None
        if focus_manager is not None and self._input is not None and focus_manager.get_focused() is self._input:
            focus_manager.clear_focus()
        if self._on_close is not None:
            self._on_close()

    def _handle_key_down(self, event) -> None:
        key = getattr(event, "key", None)
        if getattr(key, "key_name", "") == "Escape":
            self.hide()
            event.stop_propagation()

    # ==================== 布局 / 渲染 ====================

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        content_w, content_h = self._content.layout(
            BoxConstraints.loose(constraints.max_width, constraints.max_height)
        )
        self.width, self.height = constraints.constrain(content_w, content_h)
        self._content.set_bounds_internal(0, 0, self.width, self.height)
        return (self.width, self.height)

    def render(self, context):
        self._content.paint(context)


__all__ = ["FilterDropdown"]
