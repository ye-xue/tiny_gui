"""事件处理 mixin for VirtualTable"""

from typing import TYPE_CHECKING, Any, Callable, List, Optional, Tuple

from .....platform.window import CursorType
from ....command import Command, CommandSet
from ....enums import TableCellType, TableSelectMode

if TYPE_CHECKING:
    from ....navigation.menu import MenuItem
    from ....overlay import OverlayHandle
    from .._typing import VirtualTableHost
    from ..filter_dropdown import FilterDropdown


class VirtualTableEventsMixin:
    """事件处理 mixin for VirtualTable"""

    # 宿主属性类型声明：可空状态由运行时赋值决定
    _context_menu: Optional["OverlayHandle"]
    _filter_dropdown: Optional["FilterDropdown"]
    _filter_panel_open: Optional[int]
    _drag_pending_col: Optional[int]
    _dragging_col_idx: Optional[int]
    _focused_cell: Optional[Tuple[int, int]]
    _hovered_divider: Optional[int]
    _resize_col_idx: Optional[int]
    _tooltip_hovered_cell: Optional[Tuple[int, int]]
    scroll_offset: float

    @property
    def on_row_click(self: "VirtualTableHost") -> Optional[Callable]:
        return self._on_row_click

    @property
    def on_cell_click(self: "VirtualTableHost") -> Optional[Callable]:
        return self._on_cell_click

    def _handle_mouse_move(self: Any, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        # 处理列宽拖拽调整
        if self._resize_col_idx is not None:
            delta = local_x - self._resize_start_x
            new_width = max(40, self._resize_start_width + delta)
            col_key = self._columns[self._resize_col_idx].key
            self._manual_widths[col_key] = new_width
            self._invalidate_col_widths()
            self.request_layout()
            self.request_repaint()
            return

        # 处理列拖拽排序：拖动中实时将列移动到光标命中的位置
        if self._dragging_col_idx is not None:
            target = self._get_col_at(local_x)
            if 0 <= target < len(self._columns) and target != self._dragging_col_idx:
                self.move_column(self._dragging_col_idx, target)
                self._dragging_col_idx = target
            return

        # 按下未确认：位移超过阈值则进入拖拽模式，并立即执行首次重排
        if self._drag_pending_col is not None:
            if (
                abs(local_x - self._drag_start_x) > self._DRAG_THRESHOLD
                or abs(local_y - self._drag_start_y) > self._DRAG_THRESHOLD
            ):
                self._dragging_col_idx = self._drag_pending_col
                self._drag_pending_col = None
                self.set_cursor(CursorType.MOVE)
                target = self._get_col_at(local_x)
                if 0 <= target < len(self._columns) and target != self._dragging_col_idx:
                    self.move_column(self._dragging_col_idx, target)
                    self._dragging_col_idx = target
                self.request_repaint()
                return

        old_hovered_row = self._hovered_row
        old_hovered_col = self._hovered_col
        old_divider = self._hovered_divider

        if local_y < self._header_height:
            self._hovered_row = -1
            # 检查表头列悬停和分割线悬停
            # 列坐标统一走 _col_x_starts（VT5）：冻结列固定、非冻结列随水平滚动；
            # hover 命中直接复用 _get_col_at，保证与点击 / tooltip / 编辑一致。
            col_widths = self._get_col_widths(self.width - self._v_scrollbar_width)
            starts = self._col_x_starts(col_widths)
            self._hovered_col = self._get_col_at(local_x)
            self._hovered_divider = None

            # 优先检查分割线（宽度 6 像素的检测区域）
            for i, w in enumerate(col_widths):
                divider_x = starts[i] + w
                if abs(local_x - divider_x) <= self._RESIZE_HIT_RADIUS and i < len(self._columns):
                    col = self._columns[i]
                    if col.resizable:
                        self._hovered_divider = i
                        break

            # 设置光标
            if self._hovered_divider is not None:
                self.set_cursor(CursorType.SIZE_WE)
            elif self._hovered_col >= 0:
                self.set_cursor(CursorType.HAND)
            else:
                self.set_cursor(CursorType.ARROW)

            # 表头 tooltip：检查标题省略号 tooltip（由 _check_header_tooltip_needed 管理显示/隐藏生命周期）
            self._tooltip_hovered_cell = None  # 进入表头区域，清除数据单元格 tooltip 缓存
            self._check_header_tooltip_needed(local_x)
        else:
            self._hovered_col = -1
            self._hovered_divider = None
            row_idx = self._get_row_idx_at_y(local_y)
            total = self._get_total_row_count()
            if 0 <= row_idx < total:
                self._hovered_row = row_idx
                # 检查是否需要显示 tooltip
                self._check_tooltip_needed(row_idx, local_x, local_y)
            else:
                self._hovered_row = -1
                self._hide_tooltip()
            self.set_cursor(CursorType.ARROW)

        if (
            self._hovered_row != old_hovered_row
            or self._hovered_col != old_hovered_col
            or self._hovered_divider != old_divider
        ):
            self.request_repaint()

    def _handle_mouse_leave(self: Any, event):
        # 未确认的拖拽在移出组件时取消（拖拽中的状态由鼠标捕获继续驱动）
        if self._drag_pending_col is not None:
            self._drag_pending_col = None
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
        if self._hovered_row != -1 or self._hovered_col != -1 or self._hovered_divider is not None:
            self._hovered_row = -1
            self._hovered_col = -1
            self._hovered_divider = None
            self.set_cursor(CursorType.ARROW)
            self._hide_tooltip()
            self._hide_header_tooltip()
            self.request_repaint()

    def _handle_mouse_down(self: Any, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        # loading 遮罩期间数据区交互（选择 / 排序 / 拖拽 / 编辑）全部挂起
        if self._loading:
            return

        # 编辑模式下：点击编辑器区域由 Input 自身处理；点击别处先提交再走选择 /
        # 表头排序 / 列宽拖拽，避免编辑态悬挂（VT11）。
        if self._editing_cell is not None:
            if getattr(event, "target", None) is self._editor_component:
                return
            self._commit_edit()

        local_x, local_y = event.local_x, event.local_y

        # 检查是否点击在分割线上（开始拖拽调整列宽）
        if local_y < self._header_height and self._hovered_divider is not None:
            col_idx = self._hovered_divider
            col_widths = self._get_col_widths(self.width - self._v_scrollbar_width)
            self._resize_col_idx = col_idx
            self._resize_start_x = local_x
            self._resize_start_width = col_widths[col_idx]
            # 捕获鼠标，确保拖拽过程中（即使移出组件边界）仍能接收事件
            window = self.get_root_window()
            if window:
                window.focus_manager.request_mouse_capture(self)
            return

        col_widths = self._get_col_widths(self.width - self._v_scrollbar_width)
        clicked_col = self._get_col_at(local_x)

        if local_y < self._header_height:
            # 表头点击 - 筛选图标优先于排序 / 拖拽 / 全选
            filter_col = self._hit_filter_icon(local_x, local_y, col_widths)
            if filter_col >= 0:
                self._open_filter_dropdown(filter_col)
                event.stop_propagation()
                return
            # 表头点击 - 排序 / 全选复选框 / 列拖拽
            if clicked_col >= 0 and clicked_col < len(self._columns):
                col = self._columns[clicked_col]
                if col.cell_type == TableCellType.CHECKBOX:
                    self._toggle_checkbox_all(col)
                    return
                if col.draggable:
                    # 拖拽与排序延迟判定：按下仅记录起点并捕获鼠标，
                    # 移动超过阈值进入拖拽，否则 mouse up 时视为点击触发排序
                    self._drag_pending_col = clicked_col
                    self._drag_start_x = local_x
                    self._drag_start_y = local_y
                    window = self.get_root_window()
                    if window:
                        window.focus_manager.request_mouse_capture(self)
                    return
                if col.sorter:
                    self._toggle_sort(col.key)
            return

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        clicked_row_data = self._get_row_data(row_idx)
        if clicked_row_data is None:
            return

        # 展开行：首列左侧三角热区（x < 14）切换展开
        if getattr(self, "_expandable", False) and getattr(self, "_expand_on_row_click", True) and local_x < 14:
            self.toggle_row_expand_at(row_idx)
            event.stop_propagation()
            return

        # on_row 行事件（AntD 风格：返回 {"on_click": fn, ...}）
        row_handlers = self._row_event_handlers(clicked_row_data, row_idx)
        if "on_click" in row_handlers:
            try:
                row_handlers["on_click"](event)
            except Exception:
                pass

        # 设置焦点单元格
        if clicked_col >= 0:
            self._focused_cell = (row_idx, clicked_col)

        # 选择处理
        if self._select_mode != TableSelectMode.NONE:
            self._handle_selection(row_idx, clicked_col)

        # 单元格点击回调
        if clicked_col >= 0 and self._on_cell_click:
            cell_value = self.get_cell_value(clicked_col, row_idx)
            self._on_cell_click(row_idx, clicked_col, cell_value)

        # 行点击回调
        row_data = self._get_row_data(row_idx)
        if row_data is not None and self._on_row_click:
            self._on_row_click(row_idx, row_data)

        # checkbox/radio 点击切换
        if clicked_col >= 0:
            col = self._columns[clicked_col]
            cell_type = col.cell_type
            if cell_type == TableCellType.CHECKBOX:
                row_data = self._get_row_data(row_idx)
                if row_data is not None:
                    current = row_data.get(col.data_index, False)
                    new_val = not current if isinstance(current, bool) else True
                    self.set_cell_value(clicked_col, row_idx, new_val)
                    # 添加编辑历史（用于撤销/重做），并清空 redo 栈
                    data_idx = self._resolve_row_index(row_idx)
                    self._edit_history.append(
                        {
                            "row_key": self._get_row_key(data_idx),
                            "col_key": col.key,
                            "old_value": current,
                            "new_value": new_val,
                        }
                    )
                    self._redo_history.clear()
                    self.request_repaint()
            elif cell_type == TableCellType.RADIO:
                row_data = self._get_row_data(row_idx)
                if row_data is not None:
                    # 同一列的 radio 互斥：清除同列其他行的选中（作为单个原子编辑动作记录）
                    batch_entries = []
                    for i in range(self._get_total_row_count()):
                        if i == row_idx:
                            continue
                        rd = self._get_row_data(i)
                        if rd is not None and rd.get(col.data_index):
                            old_val = rd[col.data_index]
                            self.set_cell_value(clicked_col, i, False, _suppress_repaint=True)
                            cleared_data_idx = self._resolve_row_index(i)
                            batch_entries.append(
                                {
                                    "row_key": self._get_row_key(cleared_data_idx),
                                    "col_key": col.key,
                                    "old_value": old_val,
                                    "new_value": False,
                                }
                            )
                    self.set_cell_value(clicked_col, row_idx, True, _suppress_repaint=True)
                    data_idx = self._resolve_row_index(row_idx)
                    batch_entries.append(
                        {
                            "row_key": self._get_row_key(data_idx),
                            "col_key": col.key,
                            "old_value": False,
                            "new_value": True,
                        }
                    )
                    if batch_entries:
                        self._edit_history.append({"batch": batch_entries})
                        self._redo_history.clear()
                    self.request_repaint()

    def _handle_mouse_up(self: Any, event):
        if self._resize_col_idx is not None:
            self._resize_col_idx = None
            self.set_cursor(CursorType.ARROW)
            # 释放鼠标捕获
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
            self.request_repaint()

        # 列拖拽结束（拖拽过程中已实时重排）
        if self._dragging_col_idx is not None:
            self._dragging_col_idx = None
            self.set_cursor(CursorType.ARROW)
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
            self.request_repaint()
            return

        # 按下后未发生拖拽 → 普通点击，触发列排序
        if self._drag_pending_col is not None:
            pending = self._drag_pending_col
            self._drag_pending_col = None
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)
            col = self._columns[pending]
            if col.sorter:
                self._toggle_sort(col.key)
            return

    def _handle_double_click(self: Any, event):
        """双击进入编辑模式"""
        if self._loading:
            return
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        if local_y < self._header_height:
            return

        # 使用统一的列命中方法（考虑水平滚动偏移，相对坐标基准）
        clicked_col = self._get_col_at(local_x)

        if clicked_col < 0 or clicked_col >= len(self._columns):
            return

        col = self._columns[clicked_col]
        if not col.editable:
            return

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        row_data = self._get_row_data(row_idx)
        if row_data is not None:
            handlers = self._row_event_handlers(row_data, row_idx)
            if "on_double_click" in handlers:
                try:
                    handlers["on_double_click"](event)
                except Exception:
                    pass

        self._start_editing(row_idx, clicked_col)

    def _handle_key_down(self: Any, event):
        """键盘事件处理：编辑、导航、复制粘贴、撤销重做"""
        if self._loading:
            return
        if not hasattr(event, "key") or not event.key:
            return

        key = event.key.key_name.lower()
        ctrl = event.key.ctrl

        # Enter 由子编辑器（Input.on_submit → _commit_edit）触发时，同一 KEY_DOWN
        # 会继续冒泡到表格。此刻 _editing_cell 已被清空，导航分支的「Enter 进入编辑」
        # 会把编辑器立刻重开（可无限循环），故来自子组件的 Enter 直接消费掉。
        # Escape / F2 / 方向键等仍按原路径处理；外部直接调用（事件无 target）不受影响。
        if key == "enter" and getattr(event, "target", self) is not self:
            return

        # 编辑模式下的键盘处理
        if self._editing_cell is not None:
            self._handle_edit_key(event, key, ctrl)
            return

        # 全局快捷键
        if ctrl and key == "z" and not event.key.shift:
            self.undo_edit()
            return
        if ctrl and key in ("y", "z") and event.key.shift:
            self.redo_edit()
            return
        if ctrl and key == "c":
            self._copy_selection()
            return
        if ctrl and key == "v":
            self._paste_clipboard()
            return

        # 键盘导航
        if self._keyboard_navigation_enabled and self._focused_cell is not None:
            self._handle_navigation_key(event, key)

    def _handle_edit_key(self: "VirtualTableHost", event, key: str, ctrl: bool):
        """编辑模式下的键盘处理 - 编辑器通过焦点自然接收事件"""
        if key == "escape":
            self._cancel_edit()
        elif key == "enter":
            # 回车提交（Input 的 on_submit 已触发 _commit_edit，此处防御）
            self._commit_edit()
        # 其他键由焦点 Input 自然接收，无需手动转发

    def _handle_navigation_key(self: "VirtualTableHost", event, key: str):
        """键盘导航：方向键移动焦点"""
        if self._focused_cell is None:  # 防御：调用方已判空，此处保证类型收窄
            return
        row, col = self._focused_cell
        total_rows = self._get_total_row_count()
        total_cols = len(self._columns)
        if total_rows == 0 or total_cols == 0:
            # 空表 / 无列时不产生负行索引（VT12）
            self._focused_cell = None
            return

        if key in ("arrowup", "up"):
            row = max(0, row - 1)
        elif key in ("arrowdown", "down"):
            row = min(total_rows - 1, row + 1)
        elif key in ("arrowleft", "left"):
            col = self._next_visible_col(col, -1)
        elif key in ("arrowright", "right"):
            col = self._next_visible_col(col, 1)
        elif key == "enter":
            # Enter 进入编辑
            if col < total_cols and self._columns[col].editable:
                self._start_editing(row, col)
                return
        elif key == " " or key == "space":
            # Space 切换选择
            if self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW):
                self._handle_selection(row, col)
            return
        elif key == "f2":
            # F2 进入编辑
            if col < total_cols and self._columns[col].editable:
                self._start_editing(row, col)
            return
        else:
            return

        self._focused_cell = (row, col)

        # 滚动到焦点单元格
        self.scroll_to_row(row)

        # 更新选择
        if self._select_mode == TableSelectMode.ROW:
            self._selected_keys.clear()
            data_idx = self._resolve_row_index(row)
            key_val = self._get_row_key(data_idx)
            if key_val is not None:
                self._selected_keys.add(key_val)
            self._fire_select_event()

        self.request_repaint()

    def _next_visible_col(self: "VirtualTableHost", col: int, direction: int) -> int:
        """从当前列沿 direction 方向查找下一个可见列（跳过隐藏列）"""
        total = len(self._columns)
        c = col + direction
        while 0 <= c < total:
            if self._columns[c].visible:
                return c
            c += direction
        return col  # 未找到可见列，保持原位

    # ===== 右键菜单 =====

    def _build_context_menu_commands(self: "VirtualTableHost") -> CommandSet:
        """右键菜单命令集（状态在菜单打开时快照）。"""
        return CommandSet(
            [
                Command("copy", "复制", self._copy_selection, shortcut="Ctrl+C"),
                Command("paste", "粘贴", self._paste_clipboard, shortcut="Ctrl+V"),
                Command(
                    "edit",
                    "编辑",
                    self._edit_focused_cell,
                    shortcut="F2",
                    enabled=self._can_edit_focused,
                ),
                Command("undo", "撤销", self.undo_edit, shortcut="Ctrl+Z"),
                Command("redo", "重做", self.redo_edit, shortcut="Ctrl+Y"),
                Command("export", "导出 CSV", self.export_csv),
            ]
        )

    def _can_edit_focused(self: "VirtualTableHost") -> bool:
        if self._focused_cell is None:
            return False
        _, col = self._focused_cell
        return 0 <= col < len(self._columns) and self._columns[col].editable

    def _edit_focused_cell(self: "VirtualTableHost"):
        if self._focused_cell is None or not self._can_edit_focused():
            return
        row, col = self._focused_cell
        self._start_editing(row, col)

    def _build_context_menu_items(self: "VirtualTableHost") -> List["MenuItem"]:
        """右键菜单项（统一 ContextMenu 数据模型）。"""
        from ....navigation.menu import MenuItem

        return [MenuItem.from_command(command) for command in self._build_context_menu_commands()]

    def _handle_right_click(self: Any, event):
        """右键点击显示上下文菜单（window.context_menu 统一入口）"""
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self._editing_cell is not None:
            # 菜单的 paste/undo/redo/edit 会直接改数据与历史栈，绕过尚未提交的
            # _editing_value（VT18）：先提交；校验未通过则不放行菜单。
            self._commit_edit()
            if self._editing_cell is not None:
                return
        local_x, local_y = event.local_x, event.local_y

        if local_y < self._header_height:
            return

        # 使用统一的列命中方法（考虑水平滚动偏移，相对坐标基准）
        clicked_col = self._get_col_at(local_x)

        row_idx = self._get_row_idx_at_y(local_y)
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        window = self.get_root_window()
        if window is None:
            # 未挂载（测试 / 预挂载）：没有浮层宿主，无法打开菜单
            return

        self._focused_cell = (row_idx, max(0, clicked_col))
        self.request_repaint()
        from ....navigation.menu import MenuItem

        commands = self._build_context_menu_commands()

        def _on_select(key: str) -> None:
            commands.execute(key)

        self._context_menu = window.context_menu.show(
            [MenuItem.from_command(command) for command in commands],
            x=float(event.mouse.x),
            y=float(event.mouse.y),
            on_select=_on_select,
            on_close=self._on_context_menu_closed,
            owner=self,
        )

    def _on_context_menu_closed(self: "VirtualTableHost"):
        self._context_menu = None

    def close_context_menu(self: "VirtualTableHost"):
        """关闭右键菜单（外点 / 滚动 / 数据变化 / 卸载时调用）"""
        handle = self._context_menu
        if handle is None:
            return
        self._context_menu = None
        handle.close()

    # ===== 列筛选面板 =====

    def _filter_header_row(self: "VirtualTableHost") -> Tuple[float, float]:
        """叶子表头行相对表头顶部的 (y, height)。"""
        levels = max(1, self._header_levels)
        leaf_height = self._header_height / levels
        return (self._header_height - leaf_height, leaf_height)

    def _hit_filter_icon(
        self: "VirtualTableHost", local_x: float, local_y: float, col_widths: List[float]
    ) -> int:
        """命中表头筛选图标，返回列索引（未命中 -1）。"""
        leaf_y, leaf_height = self._filter_header_row()
        if not (leaf_y <= local_y < leaf_y + leaf_height):
            return -1
        for col_idx, col in enumerate(self._columns):
            if not col.visible or not col.filterable or col_idx >= len(col_widths):
                continue
            cx = self._col_x_start(col_idx, col_widths)
            rect = self._filter_icon_rect(col, cx, col_widths[col_idx], 0.0, leaf_height)
            if rect is None:
                continue
            x, y, width, height = rect
            y += leaf_y
            if x <= local_x < x + width and y <= local_y < y + height:
                return col_idx
        return -1

    def _filter_anchor_rect(
        self: "VirtualTableHost", col_idx: int
    ) -> Optional[Tuple[float, float, float, float]]:
        """筛选面板锚点：表头叶子行中该列的矩形（窗口坐标）。"""
        col_widths = self._get_col_widths(self.width - self._v_scrollbar_width)
        if not (0 <= col_idx < len(col_widths)):
            return None
        col = self._columns[col_idx]
        if not col.visible:
            return None
        start = self._col_x_start(col_idx, col_widths)
        abs_x, abs_y = self.get_absolute_position()
        leaf_y, leaf_height = self._filter_header_row()
        return (abs_x + start, abs_y + leaf_y, col_widths[col_idx], leaf_height)

    def _open_filter_dropdown(self: "VirtualTableHost", col_idx: int):
        """打开/切换列筛选面板。"""
        if self._filter_panel_open == col_idx:
            self.close_filter_dropdown()
            return
        self.close_filter_dropdown()
        if self.get_root_window() is None:
            return
        from ..filter_dropdown import FilterDropdown

        col = self._columns[col_idx]
        dropdown = FilterDropdown(
            self,
            col,
            lambda: self._filter_anchor_rect(col_idx),
            on_close=self._on_filter_closed,
        )
        self._filter_dropdown = dropdown
        self._filter_panel_open = col_idx
        dropdown.open_panel()

    def _on_filter_closed(self: "VirtualTableHost"):
        self._filter_panel_open = None
        dropdown = self._filter_dropdown
        self._filter_dropdown = None
        if dropdown is None:
            return
        window = self.get_root_window()
        if window is not None:
            from ....overlay.component import schedule_overlay_destroy

            schedule_overlay_destroy(window, dropdown)

    def close_filter_dropdown(self: "VirtualTableHost"):
        """关闭筛选面板（外点 / 滚动 / 数据变化 / 卸载时调用）。"""
        dropdown = self._filter_dropdown
        if dropdown is None:
            return
        dropdown.hide()
        if self._filter_dropdown is dropdown:
            # hide() 未触发 on_close（已隐藏）时兜底清理
            self._filter_dropdown = None
            self._filter_panel_open = None
            window = self.get_root_window()
            if window is not None:
                from ....overlay.component import schedule_overlay_destroy

                schedule_overlay_destroy(window, dropdown)

    def _on_viewport_changed(self: "VirtualTableHost"):
        """视口 / 数据变化统一清理交互锚点（VT15）。

        滚轮、滚动条拖动、筛选排序、数据替换、列拖拽都会让「记住的坐标」
        指向别的行/列：hover、tooltip 锚点、右键菜单必须一起失效，否则
        菜单 action 会作用于滚动前的旧行，tooltip 锚点也停在旧单元格。
        """
        self._hovered_row = -1
        self._hovered_col = -1
        self._hovered_divider = None
        self._tooltip_hovered_cell = None
        self._header_tooltip_col = -1
        self._hide_tooltip()
        self._hide_header_tooltip()
        self.close_context_menu()
        self.close_filter_dropdown()
        # VT16：有 custom_render 列时，视口变化需要重跑 layout 阶段以重布局可见组件
        if any(getattr(col, "custom_render", None) is not None for col in self._columns):
            self.request_layout()
        self.request_repaint()

    # ===== 复制粘贴 =====

    def _handle_mouse_wheel(self: Any, event):
        if hasattr(event, "mouse") and event.mouse:
            delta = getattr(event.mouse, "wheel_delta", 0)
            h_delta = getattr(event.mouse, "wheel_delta_horizontal", 0)
            shift_pressed = event.mouse.shift

            if delta != 0 or h_delta != 0:
                changed = False

                # 1. 垂直滚轮（或 Shift+垂直 → 水平滚动）
                if delta != 0:
                    scroll_distance = int(delta / 120 * self._WHEEL_STEP)
                    if shift_pressed and self._h_max_scroll > 0:
                        new_offset = max(0, min(self._h_scroll_offset - scroll_distance, self._h_max_scroll))
                        if new_offset != self._h_scroll_offset:
                            self._h_scroll_offset = new_offset
                            changed = True
                    else:
                        new_offset = max(0, min(self.scroll_offset - scroll_distance, self.max_scroll))
                        if new_offset != self.scroll_offset:
                            self.scroll_offset = new_offset
                            changed = True

                # 2. 水平滚轮（或 Shift+水平 → 垂直滚动）
                if h_delta != 0:
                    h_scroll_distance = int(h_delta / 120 * self._WHEEL_STEP)
                    if shift_pressed and self.max_scroll > 0:
                        # Shift+水平滚轮 → 垂直滚动
                        new_offset = max(0, min(self.scroll_offset + h_scroll_distance, self.max_scroll))
                        if new_offset != self.scroll_offset:
                            self.scroll_offset = new_offset
                            changed = True
                    elif self._h_max_scroll > 0:
                        # 纯水平滚动（tilt wheel / 触控板水平手势）
                        new_offset = max(0, min(self._h_scroll_offset + h_scroll_distance, self._h_max_scroll))
                        if new_offset != self._h_scroll_offset:
                            self._h_scroll_offset = new_offset
                            changed = True

                if changed:
                    self._update_scroll_thumbs()
                    self._on_viewport_changed()  # VT15：hover / tooltip / 右键菜单失效
                    event.stop_propagation()
                    return True
        return False

    def _update_scroll_thumbs(self: "VirtualTableHost"):
        """轻量级更新滚动条滑块位置（避免 request_layout 的开销）"""
        if self.scrollbar and self.max_scroll > 0:
            viewport_body_height = (
                self.height
                - self._header_height
                - self._h_scrollbar_height
                - self._summary_height
                - self._pagination_height
            )
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_body_height, self._content_size
            )
        if self._h_scrollbar and self._h_max_scroll > 0:
            viewport_width = self.width - self._v_scrollbar_width
            col_widths = self._get_col_widths(viewport_width)
            total_cols_width = sum(col_widths)
            self._h_scrollbar.update_scroll_state(
                self._h_scroll_offset,
                self._h_max_scroll,
                viewport_width,
                total_cols_width,
            )

    def _on_scrollbar_scroll(self: "VirtualTableHost", offset: int):
        self.scroll_offset = offset
        if self.scrollbar:
            self.scrollbar.notify_scroll_active()
        self._update_scroll_thumbs()
        self._on_viewport_changed()  # VT15

    def _on_h_scrollbar_scroll(self: Any, offset: int):
        """水平滚动条回调"""
        self._h_scroll_offset = offset
        if self._h_scrollbar:
            self._h_scrollbar.notify_scroll_active()
        self._update_scroll_thumbs()
        self._on_viewport_changed()  # VT15

    # ===== 布局 =====

    def find_component_at(self: "VirtualTableHost", x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        # 分页栏是独立交互组件（页码 hover / 点击由 Pagination 自身处理）
        pagination = getattr(self, "_pagination_widget", None)
        if pagination is not None and pagination.visible:
            px = x - pagination.offset_x
            py = y - pagination.offset_y
            if pagination.contains_point(px, py):
                return pagination

        if self.scrollbar and self.scrollbar.visible and self.max_scroll > 0:
            child_x = x - self.scrollbar.offset_x
            child_y = y - self.scrollbar.offset_y
            result = self.scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        # 水平滚动条
        if self._h_scrollbar and self._h_scrollbar.visible and self._h_max_scroll > 0:
            child_x = x - self._h_scrollbar.offset_x
            child_y = y - self._h_scrollbar.offset_y
            result = self._h_scrollbar.find_component_at(child_x, child_y)
            if result:
                return result

        # 编辑模式下，编辑器组件的点击事件由 Input 自身处理（光标定位等）
        if self._editing_cell is not None and self._editor_component is not None:
            # contains_point 使用局部坐标：转换到编辑器组件的局部坐标系
            editor_x = x - self._editor_component.offset_x
            editor_y = y - self._editor_component.offset_y
            if self._editor_component.contains_point(editor_x, editor_y):
                return self._editor_component

        return self

