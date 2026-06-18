import logging
from typing import Optional, Callable, List, Tuple, Union, Any, Dict, Set
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import (
    TableColumnAlign, SortOrder, ScrollbarMode,
    TableCellType, TableWidthMode, TableSelectMode, TableColumnWidthMode,
    TooltipPosition,
)
from .table import TableColumn

logger = logging.getLogger('tiny_gui')



class VirtualTableRenderMixin:
    """渲染入口 + 坐标缓存 + 布局 mixin for VirtualTable"""

    @property
    def stripe(self) -> bool:
        return self._stripe


    @stripe.setter
    def stripe(self, value: bool):
        self._stripe = value
        self.request_repaint()


    @property
    def border(self) -> bool:
        return self._border


    @border.setter
    def border(self, value: bool):
        self._border = value
        self.request_repaint()


    @property
    def row_height(self) -> float:
        return self._row_height


    @row_height.setter
    def row_height(self, value: float):
        self._row_height = value
        self.request_layout()


    @property
    def effective_row_height_mode(self) -> str:
        """当前生效的行高策略：'fixed' | 'dynamic'"""
        return 'dynamic' if self._row_height_func is not None else 'fixed'


    def effective_row_height_at(self, row_idx: int) -> float:
        """获取指定行的生效行高（统一出口，封装 _get_row_height_at）

        render / layout 代码应使用此方法，不直接访问 _row_height_func。
        """
        if self._row_height_func is not None:
            return self._get_row_height_at(row_idx)
        return self._row_height


    @property
    def header_height(self) -> float:
        return self._header_height


    @header_height.setter
    def header_height(self, value: float):
        self._header_height = value
        self.request_layout()


    @property
    def default_column_width(self) -> float:
        return self._default_column_width


    @default_column_width.setter
    def default_column_width(self, value: float):
        self._default_column_width = value
        self._invalidate_col_widths()
        self.request_layout()


    @property
    def tooltip_enabled(self) -> bool:
        return self._tooltip_enabled


    @tooltip_enabled.setter
    def tooltip_enabled(self, value: bool):
        self._tooltip_enabled = value


    @property
    def width_mode(self) -> TableWidthMode:
        return self._width_mode


    @width_mode.setter
    def width_mode(self, value: Union[TableWidthMode, str]):
        self._width_mode = self.convert_enum(value, TableWidthMode)
        self._invalidate_col_widths()
        self.request_layout()


    @property
    def summary(self):
        return self._summary_config


    @summary.setter
    def summary(self, value):
        self._summary_config = value
        self._summary_height = (value or {}).get('height', self._row_height) if value else 0
        self.request_layout()


    @property
    def header_groups(self):
        return self._header_groups


    @header_groups.setter
    def header_groups(self, value):
        self._header_groups = value
        self._header_levels = self._calc_header_levels(value) if value else 1
        self.request_layout()


    @property
    def ellipsis(self) -> bool:
        return self._ellipsis


    @ellipsis.setter
    def ellipsis(self, value: bool):
        if self._ellipsis != value:
            self._ellipsis = value
            self.request_repaint()


    def _invalidate_col_widths(self):
        """标记列宽缓存失效（仅在影响宽度的输入变化时调用）

        滚动 / 排序 / 筛选 / 分页 不应调用此方法（它们不影响列宽输入）。
        """
        self._col_widths_dirty = True


    def _get_col_widths(self, available_width: float) -> List[float]:
        # 缓存有效：未脏 + 可用宽度未变
        if (self._col_widths_cache is not None
                and not self._col_widths_dirty
                and self._col_widths_input_w == available_width):
            return self._col_widths_cache

        if self._width_mode == TableWidthMode.ADAPTIVE:
            widths = self._compute_adaptive_widths(available_width)
        elif self._width_mode == TableWidthMode.AUTO:
            widths = self._compute_auto_widths(available_width)
        else:
            widths = self._compute_fixed_widths(available_width)

        # 应用手动调整的列宽
        for i, col in enumerate(self._columns):
            if col.key in self._manual_widths:
                widths[i] = self._manual_widths[col.key]

        self._col_widths_cache = widths
        self._col_widths_dirty = False
        self._col_widths_input_w = available_width
        return widths


    def _compute_fixed_widths(self, available_width: float) -> List[float]:
        """固定模式: 按列的 width_mode 计算, 剩余空间分配给 MIN 模式列"""
        widths = []
        remaining = available_width
        flexible_indices = []  # MIN 模式的列, 吸收剩余空间

        for i, col in enumerate(self._columns):
            mode = col.width_mode
            default_w = self._default_column_width

            if mode == TableColumnWidthMode.MIN:
                min_w = col.width if col.width is not None else default_w
                if col.min_width is not None:
                    min_w = max(min_w, col.min_width)
                widths.append(min_w)
                remaining -= min_w
                flexible_indices.append(i)
            elif mode == TableColumnWidthMode.AUTO:
                w = self._estimate_content_width(col)
                if col.min_width is not None:
                    w = max(w, col.min_width)
                if col.max_width is not None:
                    w = min(w, col.max_width)
                widths.append(w)
                remaining -= w
            elif mode == TableColumnWidthMode.MAX:
                w = self._estimate_content_width(col)
                if col.width is not None:
                    w = min(w, col.width)
                if col.min_width is not None:
                    w = max(w, col.min_width)
                widths.append(w)
                remaining -= w
            else:  # FIXED
                w = col.width if col.width is not None else default_w
                widths.append(w)
                remaining -= w

        # 将剩余空间分配给 MIN 模式列
        if flexible_indices and remaining > 0:
            extra = remaining / len(flexible_indices)
            for i in flexible_indices:
                widths[i] += extra
        elif not flexible_indices:
            # 没有弹性列时, 将剩余空间分配给未指定宽度的 FIXED 列
            unspecified = [i for i, col in enumerate(self._columns)
                           if col.width is None and col.width_mode == TableColumnWidthMode.FIXED]
            if unspecified and remaining > 0:
                avg = remaining / len(unspecified)
                for i in unspecified:
                    widths[i] += avg

        return widths


    def _compute_adaptive_widths(self, available_width: float) -> List[float]:
        """自适应模式: 按比例分配容器宽度"""
        total_weight = 0
        weights = []
        for col in self._columns:
            w = col.width or self._default_column_width
            weights.append(w)
            total_weight += w

        if total_weight == 0:
            n = len(self._columns) or 1
            return [available_width / n] * len(self._columns)

        widths = []
        for w in weights:
            widths.append(available_width * w / total_weight)
        return widths


    def _compute_auto_widths(self, available_width: float) -> List[float]:
        """自动模式: 按内容计算宽度"""
        widths = []
        for col in self._columns:
            if col.width is not None and col.width_mode == TableColumnWidthMode.FIXED:
                widths.append(col.width)
                continue
            w = self._estimate_content_width(col)
            if col.min_width is not None:
                w = max(w, col.min_width)
            if col.max_width is not None:
                w = min(w, col.max_width)
            widths.append(w)
        return widths


    def _measure_text(self, text: str) -> float:
        """估算文本像素宽度（区分 ASCII / CJK / 数字）

        优先使用渲染器 measure_text（若可用），否则按字符类型加权。
        render 阶段有 context，但 layout / event 阶段没有，
        因此这里保留估算，render 阶段可选用 context.measure_text。
        """
        if not text:
            return 0.0
        text = str(text)
        width = 0.0
        for ch in text:
            cp = ord(ch)
            if cp < 0x80:  # ASCII
                width += self._ASCII_CHAR_W
            elif 0x4E00 <= cp <= 0x9FFF:  # CJK 统一汉字
                width += self._CJK_CHAR_W
            elif 0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF:  # 全角标点/符号
                width += self._CJK_CHAR_W
            else:
                # 其他非 ASCII 按 CJK 处理（保守偏大）
                width += self._CJK_CHAR_W
        return width


    def _get_body_font(self) -> Font:
        """获取正文字体（缓存实例，主题变更时通过 _on_theme_change 刷新）"""
        if self._body_font_cache is None:
            self._body_font_cache = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        return self._body_font_cache


    def _align_text_offset(self, align: 'TableColumnAlign',
                           content_w: float, text_w: float) -> float:
        """计算文本在内容区内的 x 偏移量（按对齐方式）

        Args:
            align: 对齐方式
            content_w: 单元格内容区宽度
            text_w: 文本像素宽度

        Returns:
            文本相对内容区左边缘的 x 偏移
        """
        if align == TableColumnAlign.CENTER:
            return max(0, (content_w - text_w) / 2)
        elif align == TableColumnAlign.RIGHT:
            return max(0, content_w - text_w)
        else:
            return 0.0


    def _get_col_at(self, local_x: float) -> int:
        """根据相对坐标定位列索引（考虑水平滚动偏移）

        Args:
            local_x: 相对组件左上角的 x 坐标
        Returns:
            列索引，未命中返回 -1
        """
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        cx = -h_offset
        for i, w in enumerate(col_widths):
            if cx <= local_x < cx + w:
                return i
            cx += w
        return -1


    def _hit_test_col(self, local_x: float) -> int:
        """根据相对坐标定位列索引（_get_col_at 的语义别名，供事件处理使用）

        Args:
            local_x: 相对组件左上角的 x 坐标（event.mouse.x - abs_x）
        Returns:
            列索引，未命中返回 -1
        """
        return self._get_col_at(local_x)


    def _truncate_to_width(self, text: str, max_width: float, ellipsis: str = '…') -> str:
        """截断文本到指定宽度，超出加省略号"""
        if self._measure_text(text) <= max_width:
            return text
        ellipsis_w = self._measure_text(ellipsis)
        avail = max_width - ellipsis_w
        if avail <= 0:
            return ellipsis
        result = ''
        for ch in text:
            if self._measure_text(result + ch) > avail:
                break
            result += ch
        return result + ellipsis


    def _estimate_content_width(self, col: TableColumn) -> float:
        """估算列内容所需宽度（列级缓存 + 分布式采样 + 真实字符宽度）"""
        # 内容签名：行数 + 数据对象 id + 排序/筛选状态
        sig = (self._row_count, id(self._data),
               len(self._filtered_indices) if self._filtered_indices is not None else -1,
               len(self._sorted_indices) if self._sorted_indices is not None else -1,
               self._get_page_offset())
        if self._col_content_sig == sig and col.key in self._col_content_width_cache:
            return self._col_content_width_cache[col.key]

        max_w = self._measure_text(col.title)
        total = self._row_count
        if total > 0:
            # 分布式采样：均匀分布取 min(total, 40) 个样本，覆盖长尾
            sample_count = min(40, total)
            if total <= sample_count:
                indices = range(total)
            else:
                step = total / sample_count
                indices = (int(i * step) for i in range(sample_count))
            for i in indices:
                rd = self._get_row_data(i)
                if rd:
                    val_w = self._measure_text(str(rd.get(col.key, '')))
                    if val_w > max_w:
                        max_w = val_w

        estimated = max_w + self._CELL_PADDING * 2
        result = max(60, min(300, estimated))

        # 整体签名变化时清空全部列缓存
        if self._col_content_sig != sig:
            self._col_content_width_cache.clear()
            self._col_content_sig = sig
        self._col_content_width_cache[col.key] = result
        return result

    # ===== 可见行范围 =====


    def _get_visible_row_range(self) -> Tuple[int, int]:
        total = self._get_total_row_count()
        if total == 0:
            return (0, 0)

        body_height = self.height - self._header_height - self._summary_height
        if body_height <= 0:
            return (0, 0)

        # 动态行高模式
        if self._row_height_func is not None:
            return self._get_visible_row_range_dynamic(total, body_height)

        # 固定行高模式
        start_row = int(self.scroll_offset / self._row_height)
        start_row = max(0, start_row - self._overscan_count)

        visible_count = int(body_height / self._row_height) + self._overscan_count + 1
        end_row = min(total - 1, start_row + visible_count)

        return (start_row, end_row)


    def _get_visible_row_range_dynamic(self, total: int, body_height: float) -> Tuple[int, int]:
        """动态行高模式下计算可见行范围"""
        self._ensure_row_heights_cache(total)

        # 二分查找起始行
        offsets = self._row_offsets_cache
        heights = self._row_heights_cache

        # 找到第一个 offset >= scroll_offset 的行
        scroll = self.scroll_offset
        start_row = 0
        if offsets:
            lo, hi = 0, len(offsets) - 1
            while lo < hi:
                mid = (lo + hi) // 2
                if offsets[mid] < scroll:
                    lo = mid + 1
                else:
                    hi = mid
            start_row = max(0, lo - 1)

        # 添加 overscan 缓冲区
        start_row = max(0, start_row - self._overscan_count)

        # 找到结束行（累加高度直到超过视口）
        end_row = start_row
        cum_height = 0
        viewport_bottom = scroll + body_height
        for i in range(start_row, total):
            if offsets and i < len(offsets) and offsets[i] >= viewport_bottom:
                end_row = i
                break
            cum_height += heights[i] if heights and i < len(heights) else self._row_height
            end_row = i
            if cum_height > body_height + self._row_height * 2:
                break

        end_row = min(total - 1, end_row + self._overscan_count)
        return (start_row, end_row)


    def _ensure_row_heights_cache(self, total: int):
        """确保行高缓存已计算"""
        if (self._row_heights_cache is not None and
            len(self._row_heights_cache) == total):
            return

        heights = []
        offsets = [0.0]
        cum = 0.0
        for i in range(total):
            row_data = self._get_row_data(i)
            if row_data is not None and self._row_height_func is not None:
                try:
                    h = max(self._row_height * 0.5, float(self._row_height_func(row_data, i)))
                except Exception:
                    h = self._row_height
            else:
                h = self._row_height
            heights.append(h)
            cum += h
            offsets.append(cum)

        self._row_heights_cache = heights
        self._row_offsets_cache = offsets


    def _update_single_row_height(self, data_idx: int):
        """增量更新单行行高缓存（避免全量重建）"""
        if self._row_heights_cache is None or self._row_offsets_cache is None:
            return
        if data_idx < 0 or data_idx >= len(self._row_heights_cache):
            return

        row_data = self._get_row_data(data_idx)
        if row_data is not None and self._row_height_func is not None:
            try:
                h = max(self._row_height * 0.5, float(self._row_height_func(row_data, data_idx)))
            except Exception:
                h = self._row_height
        else:
            h = self._row_height

        old_h = self._row_heights_cache[data_idx]
        if old_h == h:
            return  # 高度未变化，无需重建 offset

        self._row_heights_cache[data_idx] = h
        diff = h - old_h
        # 更新该行之后的所有 offset
        for i in range(data_idx + 1, len(self._row_offsets_cache)):
            self._row_offsets_cache[i] += diff


    def _get_row_height_at(self, row_idx: int) -> float:
        """获取指定行的实际高度"""
        if self._row_height_func is None:
            return self._row_height
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if self._row_heights_cache and 0 <= row_idx < len(self._row_heights_cache):
            return self._row_heights_cache[row_idx]
        return self._row_height


    def _get_row_y_position(self, row_idx: int) -> float:
        """获取指定行的 Y 坐标（相对于表格内容顶部）"""
        if self._row_height_func is None:
            return row_idx * self._row_height
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if self._row_offsets_cache and 0 <= row_idx < len(self._row_offsets_cache):
            return self._row_offsets_cache[row_idx]
        return row_idx * self._row_height


    def _invalidate_row_heights(self):
        """使行高缓存失效"""
        self._row_heights_cache = None
        self._row_offsets_cache = None


    def _get_row_idx_at_y(self, local_y: float) -> int:
        """根据 Y 坐标（相对于表格左上角）获取行索引，支持动态行高"""
        if local_y < self._header_height:
            return -1
        content_y = local_y - self._header_height + self.scroll_offset
        if self._row_height_func is None:
            return int(content_y / self._row_height)
        total = self._get_total_row_count()
        self._ensure_row_heights_cache(total)
        if not self._row_offsets_cache:
            return int(content_y / self._row_height)
        # 二分查找
        offsets = self._row_offsets_cache
        lo, hi = 0, len(offsets) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if offsets[mid] <= content_y:
                lo = mid
            else:
                hi = mid - 1
        return lo


    def _get_visible_col_range(self, col_widths: List[float]) -> Tuple[int, int]:
        """获取可见列范围（水平虚拟滚动）

        Returns:
            (start_col, end_col) - 包含 overscan 缓冲区的可见列索引范围
        """
        if not col_widths:
            return (0, 0)

        # 如果没有水平滚动需求，返回全部列
        if self._h_max_scroll <= 0:
            return (0, len(col_widths) - 1)

        h_offset = self._h_scroll_offset
        viewport_width = self.width - (self.scrollbar.fixed_size if self.scrollbar else 0)

        # 找到起始列（累加列宽直到超过滚动偏移量）
        start_col = 0
        cum_width = 0
        for i, w in enumerate(col_widths):
            if cum_width + w >= h_offset:
                start_col = i
                break
            cum_width += w
        else:
            start_col = len(col_widths) - 1

        # 添加 overscan 缓冲区
        start_col = max(0, start_col - self._overscan_count)

        # 找到结束列（累加列宽直到超过视口右边界）
        end_col = start_col
        cum_width = 0
        for i in range(start_col, len(col_widths)):
            cum_width += col_widths[i]
            if cum_width > h_offset + viewport_width:
                end_col = i
                break
        else:
            end_col = len(col_widths) - 1

        # 添加 overscan 缓冲区
        end_col = min(len(col_widths) - 1, end_col + self._overscan_count)

        return (start_col, end_col)


    def _get_h_scroll_offset(self) -> float:
        """获取当前水平滚动偏移量"""
        return self._h_scroll_offset if self._h_max_scroll > 0 else 0

    # ===== 排序 =====


    def _check_tooltip_needed(self, row_idx: int, local_x: float, local_y: float):
        """检查单元格内容是否超长需要显示 tooltip（带 per-cell throttle）"""
        if not self._tooltip_enabled:
            return
        # throttle：同一 cell 内不重复检测
        col_idx = self._get_col_at(local_x)
        if self._tooltip_hovered_cell == (row_idx, col_idx):
            return
        # 鼠标移动到新 cell 才计算
        self._do_check_tooltip(row_idx, local_x, local_y, col_idx)


    def _do_check_tooltip(self, row_idx: int, local_x: float, local_y: float,
                          col_idx: Optional[int] = None):
        """实际执行 tooltip 检测"""
        if col_idx is None:
            col_idx = self._get_col_at(local_x)
        if col_idx < 0 or col_idx >= len(self._columns):
            self._hide_tooltip()
            return

        col = self._columns[col_idx]
        row_data = self._get_row_data(row_idx)
        if not row_data:
            self._hide_tooltip()
            return

        value = row_data.get(col.key, '')
        text = col.format_value(value, row_data, row_idx)

        # 使用缓存的字体实例 + 真实字符宽度估算
        text_width = self._measure_text(text)
        col_width = self._get_col_widths(self.width)[col_idx]

        if text_width > col_width - 16:
            self._show_tooltip(text, local_x, local_y)
            self._tooltip_hovered_cell = (row_idx, col_idx)
        else:
            self._hide_tooltip()


    def _show_tooltip(self, text: str, local_x: float, local_y: float):
        """显示 Tooltip"""
        if self._cell_tooltip is None:
            try:
                from ..feedback.tooltip import Tooltip
                self._cell_tooltip = Tooltip(content=text, position=TooltipPosition.TOP)
                if hasattr(self, 'add_child'):
                    self.add_child(self._cell_tooltip)
            except Exception as e:
                logger.debug(f"Tooltip 创建失败: {e}")
                return
        else:
            self._cell_tooltip.content = text

        # 定位 tooltip
        if hasattr(self._cell_tooltip, 'x'):
            self._cell_tooltip.x = local_x - 50
            self._cell_tooltip.y = local_y - 40
        self._cell_tooltip.visible = True
        self.request_repaint()


    def _hide_tooltip(self):
        """隐藏 Tooltip"""
        if self._cell_tooltip is not None:
            self._cell_tooltip.visible = False
            self._tooltip_hovered_cell = None
            self.request_repaint()


    def _render_context_menu(self, context: IGraphicsContext):
        """渲染右键菜单"""
        if self._context_menu is None:
            return

        menu_x = self._context_menu['x']
        menu_y = self._context_menu['y']
        menu_width = self._MENU_WIDTH
        menu_height = 180

        # 菜单背景
        bg_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        border_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter))
        context.draw_rectangle(
            Rect(menu_x, menu_y, menu_width, menu_height),
            fill_color=bg_color, border_color=border_color, border_width=1, radius=4
        )

        # 菜单项
        font = Font(size=12)
        text_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        items = [
            ('复制 (Ctrl+C)', 'copy'),
            ('粘贴 (Ctrl+V)', 'paste'),
            ('编辑 (F2)', 'edit'),
            ('撤销 (Ctrl+Z)', 'undo'),
            ('重做 (Ctrl+Y)', 'redo'),
            ('导出 CSV', 'export'),
        ]
        item_height = self._MENU_ITEM_HEIGHT
        for i, (label, action) in enumerate(items):
            item_y = menu_y + i * item_height
            context.draw_text(label, Rect(menu_x + 12, item_y + 6, menu_width - 24, 16), font, text_color)


    def set_column_visible(self, col_key: str, visible: bool):
        """设置列可见性"""
        for col in self._columns:
            if col.key == col_key:
                col.visible = visible
                self._invalidate_col_widths()
                self.request_layout()
                self.request_repaint()
                return


    def set_density(self, density: str):
        """切换表格密度

        Args:
            density: 'compact' | 'comfortable' | 'spacious'
                - compact: 行高 28, 表头高 32
                - comfortable: 行高 40, 表头高 44（默认）
                - spacious: 行高 56, 表头高 60
        """
        presets = {
            'compact': (28, 32),
            'comfortable': (40, 44),
            'spacious': (56, 60),
        }
        if density not in presets:
            return
        row_h, header_h = presets[density]
        self._row_height = row_h
        self._header_height = header_h
        self._invalidate_row_heights()
        self.request_layout()
        self.request_repaint()

    # ===== 列宽持久化 =====


    def get_column_widths(self) -> Dict[str, float]:
        """获取当前所有列的宽度（用于持久化存储）

        Returns:
            Dict[col_key, width] 包含手动调整后的列宽
        """
        # 始终通过 _get_col_widths 获取（内部处理 dirty 检查）
        widths = self._get_col_widths(self.width)
        result = {}
        for i, col in enumerate(self._columns):
            if i < len(widths):
                result[col.key] = widths[i]
        return result


    def set_column_widths(self, widths: Dict[str, float]):
        """恢复列宽（从持久化存储加载）

        Args:
            widths: Dict[col_key, width]
        """
        self._manual_widths.update(widths)
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()


    def reset_column_widths(self):
        """重置所有手动调整的列宽"""
        self._manual_widths.clear()
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()


    def get_column_order(self) -> List[str]:
        """获取当前列顺序（用于持久化存储）

        Returns:
            List[col_key] 按当前显示顺序的列 key 列表
        """
        return [col.key for col in self._columns]


    def set_column_order(self, order: List[str]):
        """恢复列顺序（从持久化存储加载）

        Args:
            order: List[col_key] 按期望顺序的列 key 列表
        """
        col_map = {col.key: col for col in self._columns}
        new_columns = []
        for key in order:
            if key in col_map:
                new_columns.append(col_map.pop(key))
        # 添加未在 order 中的列
        new_columns.extend(col_map.values())
        self._columns = new_columns
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()

    # ===== 列拖拽排序 =====


    def move_column(self, from_idx: int, to_idx: int):
        """移动列到新位置"""
        if (from_idx < 0 or from_idx >= len(self._columns) or
                to_idx < 0 or to_idx >= len(self._columns) or
                from_idx == to_idx):
            return
        col = self._columns.pop(from_idx)
        self._columns.insert(to_idx, col)
        self._invalidate_col_widths()
        self.request_layout()
        self.request_repaint()

    # ===== 列筛选 =====


    def get_preferred_size(self) -> Tuple[float, float]:
        total = self._get_total_row_count()
        h = self._header_height + total * self._row_height
        w = sum(c.width or self._default_column_width for c in self._columns)
        # ADAPTIVE 模式：希望占满父容器宽度，返回 inf 由约束截断
        if self._width_mode == TableWidthMode.ADAPTIVE:
            return (float('inf'), h)
        return (max(w, 200), h)


    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()

        scrollbar_width = 0
        if self.scrollbar:
            scrollbar_width = self.scrollbar.fixed_size

        scrollbar_height = 0
        if self._h_scrollbar:
            scrollbar_height = self._h_scrollbar.fixed_size

        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))

        # 注意：不再无条件清空列宽缓存。
        # 宽度变化由 _get_col_widths 内部的 input_w 比对处理。

        total = self._get_total_row_count()
        # 动态行高模式
        if self._row_height_func is not None:
            self._ensure_row_heights_cache(total)
            body_height = sum(self._row_heights_cache) if self._row_heights_cache else total * self._row_height
        else:
            body_height = total * self._row_height
        self._content_size = body_height
        viewport_body_height = self.height - self._header_height - scrollbar_height - self._summary_height
        self.max_scroll = max(0, body_height - viewport_body_height)
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll))

        # 水平滚动计算
        col_widths = self._get_col_widths(self.width)
        total_cols_width = sum(col_widths)
        viewport_width = self.width - scrollbar_width
        # 仅当内容宽度超过视口宽度时启用水平滚动
        self._h_max_scroll = max(0, total_cols_width - viewport_width)
        self._h_scroll_offset = max(0, min(self._h_scroll_offset, self._h_max_scroll))

        if self.scrollbar:
            self.scrollbar.update_scroll_state(
                self.scroll_offset, self.max_scroll, viewport_body_height, body_height)
            self.scrollbar.set_bounds_internal(
                self.width - scrollbar_width, self._header_height, scrollbar_width, viewport_body_height)

        if self._h_scrollbar:
            self._h_scrollbar.update_scroll_state(
                self._h_scroll_offset, self._h_max_scroll, viewport_width, total_cols_width)
            self._h_scrollbar.set_bounds_internal(
                0, self.height - scrollbar_height, viewport_width, scrollbar_height)

        # 预计算渲染坐标缓存（render 阶段查表，避免每帧累加）
        self._update_render_coord_cache()

        return (self.width, self.height)


    def _update_render_coord_cache(self):
        """预计算渲染坐标缓存（每帧 layout 后调用一次）

        - `_col_abs_x_cache[i]`：第 i 列的绝对 x（已减水平滚动偏移）
        - `_row_abs_y_cache[i]`：第 i 行数据区的绝对 y（已减垂直滚动偏移）
        """
        sig = (self.width, self.height, self.scroll_offset, self._h_scroll_offset,
               self._get_total_row_count(), len(self._columns),
               id(self._data))
        if self._coord_cache_sig == sig:
            return
        self._coord_cache_sig = sig

        # 列 x 缓存
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        self._col_abs_x_cache = []
        cx = self.x - h_offset
        for w in col_widths:
            self._col_abs_x_cache.append(cx)
            cx += w

        # 行 y 缓存
        total = self._get_total_row_count()
        self._row_abs_y_cache = []
        if self._row_height_func is not None:
            self._ensure_row_heights_cache(total)
        ry = self.y + self._header_height - self.scroll_offset
        for i in range(total):
            self._row_abs_y_cache.append(ry)
            ry += self.effective_row_height_at(i)

    # ===== 渲染 =====


    def render(self, context: IGraphicsContext):
        col_widths = self._get_col_widths(self.width)
        h_offset = self._get_h_scroll_offset()
        # 水平虚拟化：仅渲染可见列范围（含 overscan 缓冲）
        vis_start, vis_end = self._get_visible_col_range(col_widths)

        # 1. 渲染冻结列区域（如果有）
        if self._frozen_col_count > 0:
            self._render_frozen_cols(context, col_widths)
        else:
            # 普通表头（应用水平偏移 + 可见列范围）
            context.save_clip()
            context.clip_rect(
                self.x,
                self.y,
                self.width - (self.scrollbar.fixed_size if self.scrollbar else 0),
                self._header_height
            )
            self._render_header(context, col_widths, start_col=vis_start,
                                end_col=vis_end + 1, offset_x=-h_offset)
            context.restore_clip()

            # 普通数据行（应用水平偏移 + 可见列范围）
            context.save_clip()
            context.clip_rect(
                self.x,
                self.y + self._header_height,
                self.width - (self.scrollbar.fixed_size if self.scrollbar else 0),
                self.height - self._header_height - (self._h_scrollbar.fixed_size if self._h_scrollbar else 0)
            )
            self._render_rows(context, col_widths, start_col=vis_start,
                              end_col=vis_end + 1, offset_x=-h_offset)
            # 渲染焦点单元格边框
            self._render_focus_cell(context, col_widths, offset_x=-h_offset)
            # 渲染编辑器
            self._render_editor_overlay(context, col_widths, offset_x=-h_offset)
            context.restore_clip()

        # 2. 空数据提示（仅当无数据时显示）
        if self._get_total_row_count() == 0:
            self._render_empty_tip(context)

        # 3. 表尾汇总行
        if self._summary_config:
            self._render_summary(context, col_widths, offset_x=-h_offset)

        # 4. 边框
        if self._border:
            self._render_borders(context, col_widths)

        # 5. 垂直滚动条
        if self.scrollbar and self.scrollbar.visible:
            self.scrollbar.render(context)

        # 6. 水平滚动条
        if self._h_scrollbar and self._h_scrollbar.visible and self._h_max_scroll > 0:
            self._h_scrollbar.render(context)

        # 7. 右键菜单（最上层）
        self._render_context_menu(context)


    def _render_summary(self, context: IGraphicsContext, col_widths: List[float],
                        offset_x: float = 0):
        """渲染表尾汇总行"""
        if not self._summary_config:
            return

        summary_y = self.y + self.height - self._summary_height - (self._h_scrollbar.fixed_size if self._h_scrollbar and self._h_max_scroll > 0 else 0)
        self._render_summary_background(context, summary_y)

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)
        cells_config = self._summary_config.get('cells', {})
        auto_sum = self._summary_config.get('auto_sum', False)

        cx = self.x + offset_x
        for i, col in enumerate(self._columns):
            if i >= len(col_widths):
                break
            if not col.visible:
                continue

            cell_config = cells_config.get(col.key, {})
            cell_text = self._get_summary_cell_text(col, cell_config, auto_sum)

            self._render_summary_cell(context, cell_text, cell_config, col.align,
                                      cx, summary_y, col_widths[i], font, text_color, border_color, i)
            cx += col_widths[i]


    def _render_summary_background(self, context: IGraphicsContext, summary_y: float):
        """绘制汇总行背景和顶部边框"""
        summary_rect = Rect(self.x, summary_y, self.width, self._summary_height)
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        context.draw_rectangle(summary_rect, fill_color=Color.from_tuple(bg_rgb))

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        context.draw_line(self.x, summary_y, self.x + self.width, summary_y,
                          Color.from_tuple(border_rgb), 1)


    def _get_summary_cell_text(self, col: TableColumn, cell_config: Dict,
                               auto_sum: bool) -> str:
        """获取汇总单元格文本（含自动求和）"""
        text = cell_config.get('text', '')
        if auto_sum and not text:
            try:
                values = []
                for row_data in self._data:
                    v = row_data.get(col.key)
                    if v is not None:
                        values.append(float(v))
                if values:
                    total = sum(values)
                    text = str(int(total)) if total == int(total) else f"{total:.2f}"
            except (ValueError, TypeError):
                pass
        return text


    def _render_summary_cell(self, context: IGraphicsContext, text: str,
                             cell_config: Dict, col_align: 'TableColumnAlign',
                             cx: float, summary_y: float, col_width: float,
                             font: Font, text_color: Color, border_color: Color,
                             col_idx: int):
        """渲染单个汇总单元格"""
        padding = 12
        align = cell_config.get('align', col_align)
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(text)
        text_offset = self._align_text_offset(align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        cell_rect = Rect(
            text_x,
            summary_y + (self._summary_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )

        actual_text_color = text_color
        if 'color' in cell_config:
            c = cell_config['color']
            actual_text_color = Color.from_hex(c) if isinstance(c, str) else Color.from_tuple(c)

        context.draw_text(str(text), cell_rect, font, actual_text_color)

        if col_idx > 0 and self._border:
            context.draw_line(cx, summary_y, cx, summary_y + self._summary_height,
                              border_color, 1)


    def _render_focus_cell(self, context: IGraphicsContext, col_widths: List[float],
                           offset_x: float = 0):
        """渲染焦点单元格边框"""
        if self._focused_cell is None or self._editing_cell is not None:
            return
        row_idx, col_idx = self._focused_cell
        if col_idx < 0 or col_idx >= len(col_widths):
            return
        total = self._get_total_row_count()
        if row_idx < 0 or row_idx >= total:
            return

        cx = self.x + offset_x
        for i in range(col_idx):
            cx += col_widths[i]
        row_y = self.y + self._header_height + self._get_row_y_position(row_idx) - self.scroll_offset

        primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        focus_color = Color(primary_rgb[0], primary_rgb[1], primary_rgb[2], 180)
        context.draw_rectangle(
            Rect(cx, row_y, col_widths[col_idx], self._row_height),
            fill_color=None, border_color=focus_color, border_width=2
        )


    def _render_frozen_cols(self, context: IGraphicsContext, col_widths: List[float]):
        """渲染带冻结列的表格"""
        frozen_width = sum(col_widths[i] for i in range(min(self._frozen_col_count, len(col_widths))))

        # --- 非冻结区域（可滚动） ---
        context.save_clip()
        context.clip_rect(
            self.x + frozen_width,
            self.y,
            self.width - frozen_width,
            self.height
        )
        # 非冻结表头（offset_x=0，非冻结列从冻结宽度之后开始渲染）
        self._render_header(context, col_widths, start_col=self._frozen_col_count)
        # 非冻结数据行
        context.save_clip()
        context.clip_rect(
            self.x + frozen_width,
            self.y + self._header_height,
            self.width - frozen_width,
            self.height - self._header_height
        )
        self._render_rows(context, col_widths, start_col=self._frozen_col_count)
        context.restore_clip()
        context.restore_clip()

        # --- 冻结区域（不随水平滚动） ---
        context.save_clip()
        context.clip_rect(self.x, self.y, frozen_width, self.height)
        # 冻结列表头
        self._render_header(context, col_widths, end_col=self._frozen_col_count)
        # 冻结列数据行
        context.save_clip()
        context.clip_rect(self.x, self.y + self._header_height, frozen_width, self.height - self._header_height)
        self._render_rows(context, col_widths, end_col=self._frozen_col_count)
        context.restore_clip()
        context.restore_clip()

        # 冻结列右侧分割线
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)
        context.draw_line(
            self.x + frozen_width, self.y,
            self.x + frozen_width, self.y + self.height,
            border_color, 2
        )


    def _calc_header_levels(self, groups: List[Dict]) -> int:
        """计算表头层级数"""
        if not groups:
            return 1
        max_level = 1
        for g in groups:
            if 'groups' in g:
                level = 1 + self._calc_header_levels(g['groups'])
            else:
                level = 1
            max_level = max(max_level, level)
        return max_level


    def _render_header(self, context: IGraphicsContext, col_widths: List[float],
                       start_col: int = 0, end_col: int = None, offset_x: float = 0):
        """渲染表头（支持多级分组和省略号）

        当 self._header_groups 有值时，渲染两级表头：
        - 上层：分组标题
        - 下层：各列标题
        """
        header_bg = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        header_rect = Rect(self.x + offset_x, self.y, self.width, self._header_height)
        context.draw_rectangle(header_rect, fill_color=Color.from_tuple(header_bg))

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=700)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
        text_color = Color.from_tuple(text_rgb)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        if end_col is None:
            end_col = len(self._columns)

        use_groups = bool(self._header_groups)
        if use_groups:
            # 两级表头：分组行 + 列标题行
            level_height = self._header_height / 2
            group_row_y = self.y
            title_row_y = self.y + level_height
            # 构建列 key -> 索引映射
            col_key_to_idx = {col.key: i for i, col in enumerate(self._columns)}

            # 先绘制分组行背景（覆盖整个分组行区域，避免列标题渲染时溢出遮挡）
            context.draw_rectangle(
                Rect(self.x + offset_x, self.y, self.width, level_height),
                fill_color=Color.from_tuple(header_bg), border_width=0
            )

            # 绘制分组标题（仅一次）
            cx = self.x + offset_x
            for group in self._header_groups:
                cols = group.get('cols', [])
                title = group.get('title', '')
                col_indices = [col_key_to_idx.get(k, -1) for k in cols]
                col_indices = [idx for idx in col_indices if idx >= 0]
                if not col_indices:
                    continue
                min_idx = min(col_indices)
                max_idx = max(col_indices)
                span_width = sum(col_widths[i] for i in range(min_idx, max_idx + 1) if i < len(col_widths))
                # 绘制分组标题（居中）
                cell_rect = Rect(
                    cx + 12,
                    group_row_y + (level_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                    span_width - 24,
                    DesignTokens.typography.FONT_SIZE_BASE
                )
                context.draw_text(title, cell_rect, font, text_color)
                # 分组底部边框
                context.draw_line(cx, group_row_y + level_height,
                                  cx + span_width, group_row_y + level_height, border_color, 1)
                # 分组右侧分割线
                if self._border:
                    context.draw_line(cx + span_width, group_row_y,
                                      cx + span_width, group_row_y + level_height, border_color, 1)
                cx += span_width

            # 下层：各列标题（在分组行之下，不会遮挡分组标题）
            self._render_column_titles(context, col_widths, title_row_y, level_height, offset_x,
                                       font, text_color, border_color, start_col, end_col)
        else:
            # 单层表头
            self._render_column_titles(context, col_widths, self.y, self._header_height, offset_x,
                                       font, text_color, border_color, start_col, end_col)

        # 表头底部横线
        header_bottom = self.y + self._header_height
        context.draw_line(self.x + offset_x, header_bottom,
                          self.x + offset_x + self.width, header_bottom, border_color, 1)


    def _render_column_titles(self, context: IGraphicsContext, col_widths: List[float],
                              header_y: float, row_height: float, offset_x: float, font: Font,
                              text_color: Color, border_color: Color,
                              start_col: int = 0, end_col: int = None):
        """渲染各列标题（支持省略号）"""
        if end_col is None:
            end_col = len(self._columns)
        header_bottom = header_y + row_height

        cx = self.x + offset_x
        for i in range(len(col_widths)):
            if i < start_col:
                cx += col_widths[i]
                continue
            if i >= end_col:
                break

            col = self._columns[i]
            if not col.visible:
                continue

            self._render_single_col_title(context, col, cx, header_y, col_widths[i], row_height,
                                          font, text_color)

            # 列间垂直分割线
            if i > start_col and self._border:
                context.draw_line(cx, header_y, cx, header_bottom, border_color, 1)

            # 排序指示器
            self._render_sort_indicator(context, col, cx, col_widths[i], header_y, row_height)

            cx += col_widths[i]

        # 最右侧分割线
        if self._border and end_col == len(self._columns):
            context.draw_line(cx, header_y, cx, header_bottom, border_color, 1)


    def _get_title_text(self, col: TableColumn, col_width: float) -> str:
        """获取标题文本（如需省略号截断）"""
        title = col.title
        if self._ellipsis:
            max_chars = max(1, int((col_width - self._ELLIPSIS_PADDING) / 8))
            if len(title) > max_chars:
                title = title[:max(1, max_chars - 2)] + '..'
        return title


    def _render_single_col_title(self, context: IGraphicsContext, col: TableColumn,
                                 cx: float, header_y: float, col_width: float, row_height: float,
                                 font: Font, text_color: Color):
        """渲染单个列标题"""
        if col.cell_type == TableCellType.CHECKBOX:
            self._render_header_checkbox(context, col, cx, header_y, col_width, row_height)
            return

        title_text = self._get_title_text(col, col_width)
        cell_rect = Rect(
            cx + 12,
            header_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            col_width - self._ELLIPSIS_PADDING,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(title_text, cell_rect, font, text_color)


    def _render_sort_indicator(self, context: IGraphicsContext, col: TableColumn,
                               cx: float, col_width: float, header_y: float, row_height: float):
        """渲染列排序指示箭头"""
        sort_info = None
        for si, (sk, so) in enumerate(self._sort_states):
            if sk == col.key:
                sort_info = (si, so)
                break

        if not col.sortable:
            return

        arrow_x = cx + col_width - 18
        arrow_y = header_y + row_height / 2
        s = 3

        if sort_info is not None:
            arrow_color = Color.from_tuple(
                DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary))
            _, order = sort_info
            if order == 'asc':
                context.draw_line(arrow_x - s, arrow_y + s, arrow_x, arrow_y - s, arrow_color, 1.5)
                context.draw_line(arrow_x, arrow_y - s, arrow_x + s, arrow_y + s, arrow_color, 1.5)
            else:
                context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.5)
                context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.5)

            if self._multiple_sort and len(self._sort_states) > 1:
                num_font = Font(size=10, weight=700)
                context.draw_text(
                    str(sort_info[0] + 1),
                    Rect(arrow_x - 8, arrow_y - 10, 10, 10),
                    num_font, arrow_color
                )
        else:
            arrow_color = Color.from_tuple(
                DesignTokens.colors.to_rgb(DesignTokens.colors.text_disabled))
            context.draw_line(arrow_x - s, arrow_y + s, arrow_x, arrow_y - s, arrow_color, 1.0)
            context.draw_line(arrow_x, arrow_y - s, arrow_x + s, arrow_y + s, arrow_color, 1.0)
            context.draw_line(arrow_x - s, arrow_y - s, arrow_x, arrow_y + s, arrow_color, 1.0)
            context.draw_line(arrow_x, arrow_y + s, arrow_x + s, arrow_y - s, arrow_color, 1.0)


    def _render_rows(self, context: IGraphicsContext, col_widths: List[float],
                     start_col: int = 0, end_col: int = None, offset_x: float = 0):
        """渲染数据行"""
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text_color = Color.from_tuple(text_rgb)

        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()

        if end_col is None:
            end_col = len(self._columns)

        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            row_data = self._get_row_data(row_idx)
            if row_data is None:
                continue

            row_y = self.y + self._header_height + self._get_row_y_position(row_idx) - self.scroll_offset
            row_h = self._get_row_height_at(row_idx)
            # 行背景宽度覆盖全部列宽（水平滚动时背景应填充所有列）
            total_content_w = sum(col_widths)
            row_rect = Rect(self.x + offset_x, row_y, max(self.width, total_content_w), row_h)

            # 行背景
            self._render_row_background(context, row_idx, row_rect)

            # 渲染每个单元格
            cx = self.x + offset_x
            for i in range(len(col_widths)):
                if i < start_col:
                    cx += col_widths[i]
                    continue
                if i >= end_col:
                    break

                col = self._columns[i]
                if not col.visible:
                    continue

                cell_value = row_data.get(col.key, '')
                cell_width = col_widths[i]
                cell_height = row_h

                # 选中高亮
                is_selected = self._is_cell_selected(row_idx, i)
                if is_selected:
                    sel_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
                    sel_color = Color(sel_rgb[0], sel_rgb[1], sel_rgb[2], 30)
                    cell_rect = Rect(cx, row_y, cell_width, cell_height)
                    context.draw_rectangle(cell_rect, fill_color=sel_color)

                self._render_cell(context, col, cell_value, cx, row_y, cell_width,
                                  font, text_color, row_data, row_idx, cell_height)

                cx += col_widths[i]


    def _render_row_background(self, context: IGraphicsContext, row_idx: int, row_rect: Rect):
        """渲染行背景（悬停、斑马纹、选中）"""
        data_idx = self._resolve_row_index(row_idx)
        key = self._get_row_key(data_idx)

        if row_idx == self._hovered_row:
            hover_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            hover_color = Color(hover_rgb[0], hover_rgb[1], hover_rgb[2], 15)
            context.draw_rectangle(row_rect, fill_color=hover_color)
        elif (self._select_mode in (TableSelectMode.ROW, TableSelectMode.MULTI_ROW)
              and key in self._selected_keys):
            sel_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            sel_color = Color(sel_rgb[0], sel_rgb[1], sel_rgb[2], 20)
            context.draw_rectangle(row_rect, fill_color=sel_color)
        elif self._stripe and row_idx % 2 == 1:
            stripe_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            context.draw_rectangle(row_rect, fill_color=Color.from_tuple(stripe_rgb))


    def _render_empty_tip(self, context: IGraphicsContext):
        """渲染空数据提示"""
        if self._empty_tip is None:
            return

        # 解析 empty_tip 配置
        if isinstance(self._empty_tip, str):
            text = self._empty_tip
            icon = None
        elif isinstance(self._empty_tip, dict):
            text = self._empty_tip.get('text', '暂无数据')
            icon = self._empty_tip.get('icon', None)
        else:
            text = '暂无数据'
            icon = None

        center_x = self.x + self.width / 2
        center_y = self.y + self.height / 2

        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
        text_color = Color.from_tuple(text_rgb)

        # 渲染图标和文本（整体垂直居中）
        if icon:
            # 图标(24) + 间距(6) + 文本(20) = 50, 各半 25
            icon_font = Font(size=24)
            icon_rect = Rect(center_x - 12, center_y - 25, 24, 24)
            context.draw_text(icon, icon_rect, icon_font, text_color)
            text_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
            text_rect = Rect(center_x - 100, center_y + 5, 200, 20)
            context.draw_text(text, text_rect, text_font, text_color)
        else:
            text_font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
            text_rect = Rect(center_x - 100, center_y - 10, 200, 20)
            context.draw_text(text, text_rect, text_font, text_color)


    def _render_borders(self, context: IGraphicsContext, col_widths: List[float]):
        """渲染边框"""
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        # 外边框
        context.draw_rectangle(
            Rect(self.x, self.y, self.width, self.height),
            fill_color=None,
            border_color=border_color,
            border_width=1,
        )

        # 表头分隔线
        context.draw_line(
            self.x, self.y + self._header_height,
            self.x + self.width, self.y + self._header_height,
            border_color, 1,
        )

        body_top = self.y + self._header_height
        body_bottom = self.y + self.height

        # 数据为空时不绘制列分割线和行分割线
        if self._get_total_row_count() == 0:
            return

        # 列分隔线（应用水平偏移，与表头/行对齐）
        h_offset = self._get_h_scroll_offset()
        cx = self.x - h_offset
        for i in range(len(col_widths) - 1):
            cx += col_widths[i]
            if self._frozen_col_count > 0 and i == self._frozen_col_count - 1:
                continue
            # 裁剪到可视区域
            line_x = cx
            if line_x < self.x:
                continue
            if line_x > self.x + self.width:
                break
            context.draw_line(line_x, body_top, line_x, body_bottom, border_color, 1)

        # 行分隔线（动态行高模式下使用实际行偏移量）
        start_row, end_row = self._get_visible_row_range()
        total = self._get_total_row_count()
        for row_idx in range(start_row, end_row + 1):
            if row_idx >= total:
                break
            next_row_y = body_top + self._get_row_y_position(row_idx + 1) - self.scroll_offset
            if next_row_y <= body_top:
                continue
            if next_row_y > body_bottom:
                break
            context.draw_line(self.x, next_row_y, self.x + self.width, next_row_y, border_color, 1)


