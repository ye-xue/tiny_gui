"""VirtualTable 分页 + loading Mixin

分页不修改原始数据顺序，而是在「筛选 + 排序」之后再做一层显示切片：

    display row → _page_indices → _filtered_indices / _sorted_indices → data

``_get_total_row_count`` / ``_resolve_row_index`` 统一消费 ``_page_indices``，
因此渲染、命中、选择、焦点与虚拟滚动无需各自感知分页。

loading 使用独立 ``SimpleLoading`` 子组件（animation_manager 驱动）叠加
半透明遮罩；分页栏保持可交互。
"""

from math import ceil
from typing import Any, Dict, List, Optional, Union

from .....theme import theme_manager

__all__ = ["VirtualTablePaginationMixin"]


class VirtualTablePaginationMixin:
    """分页 + loading Mixin for VirtualTable"""

    _PAGINATION_HEIGHT = 44

    # ==================== 初始化 ====================

    def _init_pagination_state(self) -> None:
        """在数据初始化之前调用（``_apply_filter`` 会重建分页切片）。"""
        self._pagination_enabled = False
        self._page_current = 1
        self._page_size = 10
        self._page_total_override: Optional[int] = None
        self._page_indices: Optional[List[int]] = None
        self._pagination_widget = None
        self._loading = False
        self._loading_view = None

    # ==================== 公开配置 ====================

    @property
    def pagination(self: Any) -> Optional[Dict[str, int]]:
        """分页配置（未启用返回 None）：``{current, page_size, total, total_pages}``。"""
        if not self._pagination_enabled:
            return None
        total = self._page_total()
        return {
            "current": self._page_current,
            "page_size": self._page_size,
            "total": total,
            "total_pages": self._page_count(total),
        }

    @pagination.setter
    def pagination(self: Any, value: Optional[Union[bool, Dict[str, Any]]]):
        if value is None or value is False:
            self._disable_pagination()
            return

        config: Dict[str, Any] = {}
        if value is True:
            pass
        elif isinstance(value, dict):
            unknown = set(value) - {"current", "page_size", "pageSize", "total"}
            if unknown:
                raise ValueError(f"pagination 不支持键: {sorted(unknown)}")
            config = dict(value)
        else:
            raise TypeError(f"pagination 必须是 None / bool / 配置字典，收到 {type(value).__name__}")

        page_size = config.get("page_size", config.get("pageSize", self._page_size))
        self._page_size = max(1, int(page_size))
        self._page_current = max(1, int(config.get("current", self._page_current)))
        total_override = config.get("total", self._page_total_override)
        self._page_total_override = None if total_override is None else max(0, int(total_override))
        self._pagination_enabled = True
        self._ensure_pagination_widget()
        self._rebuild_page_indices(reset_scroll=True)
        self.request_layout()
        self.request_repaint()

    @property
    def current_page(self: Any) -> Optional[int]:
        return self._page_current if self._pagination_enabled else None

    @current_page.setter
    def current_page(self: Any, value: int):
        self.set_page(value)

    @property
    def page_size(self: Any) -> Optional[int]:
        return self._page_size if self._pagination_enabled else None

    @page_size.setter
    def page_size(self: Any, value: int):
        size = max(1, int(value))
        if not self._pagination_enabled or size == self._page_size:
            return
        self._page_size = size
        self._page_current = 1
        self._rebuild_page_indices(reset_scroll=True)
        self.request_layout()
        self.request_repaint()

    @property
    def loading(self: Any) -> bool:
        """loading 遮罩态（半透明遮罩 + 呼吸指示器，分页栏保持可交互）。"""
        return bool(self._loading)

    @loading.setter
    def loading(self: Any, value: bool):
        value = bool(value)
        if self._loading == value:
            return
        self._loading = value
        view = self._ensure_loading_view()
        view.spinning = value
        self.request_layout()
        self.request_repaint()

    # ==================== 页码控制 ====================

    def set_page(self: Any, page: int) -> None:
        """程序化切换页码（1 起）；越界钳制到有效范围。"""
        if not self._pagination_enabled:
            return
        page = max(1, min(int(page), self._page_count(self._page_total())))
        if page == self._page_current:
            return
        self._page_current = page
        self._rebuild_page_indices(reset_scroll=True)
        self.request_layout()
        self.request_repaint()

    def _page_total(self: Any) -> int:
        """分页总数：显式 total 覆盖 > 筛选后行数 > 原始行数。"""
        if self._page_total_override is not None:
            return int(self._page_total_override)
        if self._filtered_indices is not None:
            return int(len(self._filtered_indices))
        return int(self._row_count)

    def _page_count(self: Any, total: int) -> int:
        size = max(1, int(self._page_size))
        return max(1, ceil(total / size))

    def _rebuild_page_indices(self: Any, reset_scroll: bool = False) -> None:
        """重建当前页切片（调用方：_apply_filter / 页码或配置变化）。"""
        if not self._pagination_enabled:
            self._page_indices = None
            self._sync_pagination_widget()
            return

        if self._filtered_indices is not None:
            base = len(self._filtered_indices)
        else:
            base = self._row_count

        total = self._page_total()
        pages = self._page_count(total)
        self._page_current = max(1, min(self._page_current, pages))
        start = (self._page_current - 1) * self._page_size
        end = min(start + self._page_size, base)
        self._page_indices = list(range(start, max(start, end)))
        if reset_scroll:
            self.scroll_offset = 0.0
        self._sync_pagination_widget()

    # ==================== 分页栏组件 ====================

    def _ensure_pagination_widget(self: Any):
        if self._pagination_widget is not None:
            return self._pagination_widget
        from ....navigation.pagination import Pagination

        widget = Pagination(
            total=max(0, self._page_total()),
            page_size=self._page_size,
            current=self._page_current,
            on_change=self._on_pager_change,
            size="small",
        )
        self._pagination_widget = widget
        self.add_child(widget)
        return widget

    def _sync_pagination_widget(self: Any) -> None:
        if self._pagination_widget is None:
            return
        widget = self._pagination_widget
        widget.page_size = self._page_size
        widget.total = max(0, self._page_total())
        widget.current = self._page_current

    def _on_pager_change(self: Any, page: int, page_size: int) -> None:
        if page_size != self._page_size:
            self._page_size = max(1, int(page_size))
            self._page_current = 1
        else:
            self._page_current = max(1, int(page))
        self._rebuild_page_indices(reset_scroll=True)
        self.request_layout()
        self.request_repaint()
        self._emit_table_change("paginate")

    def _disable_pagination(self: Any) -> None:
        if not self._pagination_enabled and self._page_indices is None:
            return
        self._pagination_enabled = False
        self._page_indices = None
        widget = self._pagination_widget
        self._pagination_widget = None
        if widget is not None:
            if widget.parent is not None:
                widget.parent.remove_child(widget)
        self.request_layout()
        self.request_repaint()

    @property
    def _pagination_height(self: Any) -> float:
        return float(self._PAGINATION_HEIGHT) if self._pagination_widget is not None else 0.0

    def _layout_pagination(self: Any) -> None:
        widget = self._pagination_widget
        if widget is None:
            return
        height = self._pagination_height
        bounds = widget.layout(self._box_constraints_loose(self.width, height))
        w, h = bounds
        x = max(0.0, (self.width - w) / 2)
        y = self.height - height + max(0.0, (height - h) / 2)
        widget.set_bounds_internal(x, y, w, h)

    def _paint_pagination(self: Any, context: Any) -> None:
        widget = self._pagination_widget
        if widget is not None and widget.visible:
            widget.paint(context)

    # ==================== loading ====================

    def _ensure_loading_view(self: Any):
        if self._loading_view is not None:
            return self._loading_view
        from ....feedback.simple_loading import SimpleLoading

        view = SimpleLoading(size=24)
        self._loading_view = view
        self.add_child(view)
        return view

    def _mask_height(self: Any) -> float:
        return float(max(0.0, self.height - self._pagination_height))

    def _layout_loading_view(self: Any) -> None:
        view = self._loading_view
        if view is None:
            return
        mask_h = self._mask_height()
        w, h = view.layout(self._box_constraints_tight(24.0, 24.0))
        view.set_bounds_internal((self.width - w) / 2, (mask_h - h) / 2, w, h)

    def _render_loading_overlay(self: Any, context: Any) -> None:
        if not self._loading:
            return
        from .....core import Rect

        mask_h = self._mask_height()
        context.draw_rectangle(
            Rect(0, 0, self.width, mask_h),
            fill_color=theme_manager.current_theme.bg_container.with_alpha(200),
        )
        view = self._loading_view
        if view is not None:
            view.paint(context)

    @staticmethod
    def _box_constraints_loose(width: float, height: float):
        from ....core import BoxConstraints

        return BoxConstraints.loose(width, height)

    @staticmethod
    def _box_constraints_tight(width: float, height: float):
        from ....core import BoxConstraints

        return BoxConstraints.tight(width, height)
