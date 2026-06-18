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



class VirtualTableCellsMixin:
    """单元格类型渲染 mixin for VirtualTable"""

    def _render_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                     cx: float, row_y: float, col_width: float, font: Font, text_color: Color,
                     row_data: Dict = None, row_idx: int = 0, cell_height: float = None):
        """按列类型渲染单元格

        Args:
            cell_height: 单元格高度（合并单元格时使用，默认为行高）
        """
        if cell_height is None:
            cell_height = self._row_height

        # 条件格式化（在自定义渲染和类型渲染之前绘制背景/数据条）
        if col.conditional_format is not None:
            self._render_conditional_format(context, col, cell_value, cx, row_y,
                                            col_width, cell_height)

        # 优先使用自定义渲染
        if col.custom_render is not None:
            try:
                custom_component = col.custom_render(cell_value, row_data or {}, row_idx)
                if custom_component is not None:
                    # 真正布局并渲染返回的 Component
                    self._render_custom_component(context, custom_component,
                                                  cx, row_y, col_width, cell_height)
                    return
            except Exception as e:
                logger.warning(f"custom_render 失败 (row={row_idx}, col={col.key}): {e}", exc_info=True)
                # 降级显示占位
                error_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.danger))
                context.draw_text("[渲染错误]", Rect(cx + 8, row_y, col_width - 16, cell_height), font, error_color)
                return

        cell_type = col.cell_type

        if cell_type == TableCellType.LINK:
            self._render_link_cell(context, col, cell_value, cx, row_y, col_width, font, text_color)
        elif cell_type == TableCellType.PROGRESS:
            self._render_progress_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.CHECKBOX:
            self._render_checkbox_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.RADIO:
            self._render_radio_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        elif cell_type == TableCellType.SEQUENCE:
            self._render_sequence_cell(context, col, cell_value, cx, row_y,
                                       col_width, font, text_color, row_idx)
        elif cell_type == TableCellType.IMAGE:
            self._render_image_cell(context, col, cell_value, cx, row_y, col_width, cell_height)
        else:
            self._render_text_cell(context, col, cell_value, cx, row_y,
                                   col_width, font, text_color, row_data, row_idx, cell_height)


    def _render_conditional_format(self, context: IGraphicsContext, col: TableColumn,
                                   cell_value: Any, cx: float, row_y: float,
                                   col_width: float, cell_height: float):
        """渲染条件格式化（数据条/色阶/图标集）"""
        cfg = col.conditional_format
        fmt_type = cfg.get('type', '')

        # 尝试转换为数值
        try:
            num_value = float(cell_value)
        except (ValueError, TypeError):
            return

        if fmt_type == 'data_bar':
            self._render_data_bar(context, num_value, cx, row_y, col_width, cell_height, cfg)
        elif fmt_type == 'color_scale':
            self._render_color_scale(context, num_value, cx, row_y, col_width, cell_height, cfg)
        elif fmt_type == 'icon_set':
            self._render_icon_set(context, num_value, cx, row_y, col_width, cell_height, cfg)


    def _render_data_bar(self, context: IGraphicsContext, value: float,
                         cx: float, row_y: float, col_width: float, cell_height: float,
                         cfg: Dict):
        """数据条：在单元格内绘制比例条"""
        min_val = cfg.get('min', 0)
        max_val = cfg.get('max', 100)
        if max_val <= min_val:
            return

        ratio = max(0, min(1, (value - min_val) / (max_val - min_val)))
        bar_color_str = cfg.get('color', '#4CAF50')
        bg_color_str = cfg.get('bg_color', '#E0E0E0')

        bar_color = Color.from_hex(bar_color_str) if isinstance(bar_color_str, str) else Color.from_tuple(bar_color_str)
        bg_color = Color.from_hex(bg_color_str) if isinstance(bg_color_str, str) else Color.from_tuple(bg_color_str)

        padding = 4
        bar_area = Rect(cx + padding, row_y + padding,
                        col_width - padding * 2, cell_height - padding * 2)
        # 背景
        context.draw_rectangle(bar_area, fill_color=bg_color)
        # 数据条
        bar_w = max(2, bar_area.width * ratio)
        bar_rect = Rect(bar_area.x, bar_area.y, bar_w, bar_area.height)
        context.draw_rectangle(bar_rect, fill_color=bar_color)


    def _render_color_scale(self, context: IGraphicsContext, value: float,
                            cx: float, row_y: float, col_width: float, cell_height: float,
                            cfg: Dict):
        """色阶：根据数值在 min_color 和 max_color 之间插值背景色"""
        min_val = cfg.get('min', 0)
        max_val = cfg.get('max', 100)
        if max_val <= min_val:
            return

        ratio = max(0, min(1, (value - min_val) / (max_val - min_val)))
        min_color_str = cfg.get('min_color', '#FF6B6B')
        max_color_str = cfg.get('max_color', '#4CAF50')

        min_color = Color.from_hex(min_color_str) if isinstance(min_color_str, str) else Color.from_tuple(min_color_str)
        max_color = Color.from_hex(max_color_str) if isinstance(max_color_str, str) else Color.from_tuple(max_color_str)

        # 线性插值
        r = int(min_color.r + (max_color.r - min_color.r) * ratio)
        g = int(min_color.g + (max_color.g - min_color.g) * ratio)
        b = int(min_color.b + (max_color.b - min_color.b) * ratio)
        interpolated = Color(r, g, b, 80)  # 半透明背景

        cell_rect = Rect(cx, row_y, col_width, cell_height)
        context.draw_rectangle(cell_rect, fill_color=interpolated)


    def _render_icon_set(self, context: IGraphicsContext, value: float,
                         cx: float, row_y: float, col_width: float, cell_height: float,
                         cfg: Dict):
        """图标集：根据数值显示对应图标"""
        icons = cfg.get('icons', [])
        colors = cfg.get('colors', [])
        if not icons:
            return

        # 找到匹配的图标（阈值升序，找到最后一个 <= value 的）
        matched_icon = icons[0][1] if icons else ''
        matched_color_idx = 0
        for i, (threshold, icon) in enumerate(icons):
            if value >= threshold:
                matched_icon = icon
                matched_color_idx = i
            else:
                break

        # 绘制图标（在单元格左侧）
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        icon_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        if matched_color_idx < len(colors):
            c = colors[matched_color_idx]
            icon_color = Color.from_hex(c) if isinstance(c, str) else Color.from_tuple(c)

        padding = 8
        icon_rect = Rect(cx + padding, row_y + (cell_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
                         20, DesignTokens.typography.FONT_SIZE_BASE)
        context.draw_text(matched_icon, icon_rect, font, icon_color)


    def _render_custom_component(self, context: IGraphicsContext, component,
                                 cx: float, row_y: float, col_width: float, row_height: float):
        """布局并渲染 custom_render 返回的 Component"""
        if isinstance(component, str):
            self._render_custom_str(context, component, cx, row_y, col_width, row_height)
        elif isinstance(component, dict):
            self._render_custom_dict(context, component, cx, row_y, col_width, row_height)
        elif hasattr(component, 'layout') and hasattr(component, 'render'):
            self._render_custom_component_obj(context, component, cx, row_y, col_width, row_height)


    def _render_custom_str(self, context: IGraphicsContext, text: str,
                           cx: float, row_y: float, col_width: float, row_height: float):
        """渲染 custom_render 返回的字符串"""
        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        padding = 12
        text_rect = Rect(
            cx + padding,
            row_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, col_width - padding * 2),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(text, text_rect, font, Color.from_tuple(text_rgb))


    def _render_custom_dict(self, context: IGraphicsContext, config: Dict,
                            cx: float, row_y: float, col_width: float, row_height: float):
        """渲染 custom_render 返回的字典配置"""
        text = str(config.get('text', ''))
        color = config.get('color')
        bg_color = config.get('bg_color')
        align = config.get('align', 'left')
        padding = 12

        # 背景色
        if bg_color:
            bg = Color.from_hex(bg_color) if isinstance(bg_color, str) else Color.from_tuple(bg_color)
            context.draw_rectangle(Rect(cx, row_y, col_width, row_height), fill_color=bg)

        # 文本
        text_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular))
        if color:
            text_color = Color.from_hex(color) if isinstance(color, str) else Color.from_tuple(color)

        font = Font(size=DesignTokens.typography.FONT_SIZE_BASE)
        content_w = col_width - padding * 2
        est_w = self._measure_text(text)
        if align == 'center':
            offset = max(0, (content_w - est_w) / 2)
        elif align == 'right':
            offset = max(0, content_w - est_w)
        else:
            offset = 0
        text_rect = Rect(
            cx + padding + offset,
            row_y + (row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(text, text_rect, font, text_color)


    def _render_custom_component_obj(self, context: IGraphicsContext, component,
                                     cx: float, row_y: float, col_width: float, row_height: float):
        """布局并渲染 custom_render 返回的 Component 实例"""
        # 设置位置并布局
        component.x = cx
        component.y = row_y
        try:
            constraints = BoxConstraints(
                min_width=col_width, max_width=col_width,
                min_height=row_height, max_height=row_height
            )
            component.layout(constraints)
        except Exception as e:
            logger.warning(f"custom_component layout 失败: {e}")
        # 设置裁剪区域防止单元格内容溢出
        context.save_clip()
        context.clip_rect(cx, row_y, col_width, row_height)
        try:
            component.render(context)
        except Exception as e:
            logger.warning(f"custom_component render 失败: {e}")
        context.restore_clip()


    def _render_text_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                          cx: float, row_y: float, col_width: float, font: Font,
                          text_color: Color, row_data: Dict = None, row_idx: int = 0,
                          cell_height: float = None):
        """渲染文本单元格"""
        if cell_height is None:
            cell_height = self._row_height
        # 使用 format_value 统一处理 field_format/cell_format
        display_value = col.format_value(cell_value, row_data or {}, row_idx)

        # 应用自定义样式
        actual_text_color = text_color
        if col.custom_style is not None:
            try:
                style = col.custom_style(cell_value, row_data or {}, row_idx)
                if style and 'color' in style:
                    c = style['color']
                    if isinstance(c, str):
                        actual_text_color = Color.from_hex(c)
                    elif isinstance(c, (tuple, list)):
                        actual_text_color = Color.from_tuple(c)
            except Exception:
                pass

        padding = 12
        content_w = col_width - padding * 2

        # 省略号处理：内容宽度不足时截断
        truncated = False
        if self._ellipsis:
            max_chars = max(1, int(content_w / 8))
            if len(display_value) > max_chars:
                display_value = display_value[:max(1, max_chars - 2)] + '..'
                truncated = True

        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        # clip rect 不超出列右边界
        clip_w = min(content_w, col_width - (text_x - cx) - padding)
        clip_w = max(clip_w, 1)

        cell_rect = Rect(
            text_x,
            row_y + (cell_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            clip_w,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.save_clip()
        context.clip_rect(cx + padding, row_y, col_width - padding * 2, cell_height)
        context.draw_text(display_value, cell_rect, font, actual_text_color)
        context.restore_clip()


    def _render_link_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                          cx: float, row_y: float, col_width: float, font: Font, text_color: Color):
        """渲染链接单元格（蓝色下划线文本）"""
        display_value = str(cell_value) if cell_value is not None else ''
        if col.cell_format:
            display_value = col.cell_format(cell_value)

        link_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
        link_color = Color.from_tuple(link_rgb)

        padding = 12
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        clip_w = min(content_w, col_width - (text_x - cx) - padding)
        clip_w = max(clip_w, 1)

        cell_rect = Rect(
            text_x,
            row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            clip_w,
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(display_value, cell_rect, font, link_color)

        # 下划线
        underline_y = row_y + (self._row_height + DesignTokens.typography.FONT_SIZE_BASE) / 2 + 1
        context.draw_line(text_x, underline_y, text_x + min(est_text_w, clip_w), underline_y, link_color, 1)


    def _render_progress_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染进度条单元格"""
        if cell_height is None:
            cell_height = self._row_height
        # 解析进度值
        try:
            progress = float(cell_value)
            if progress > 1:
                progress = progress / 100.0
            progress = max(0.0, min(1.0, progress))
        except (ValueError, TypeError):
            progress = 0.0

        padding = 12
        bar_height = 8
        bar_y = row_y + (cell_height - bar_height) / 2
        bar_width = col_width - padding * 2

        # 背景条
        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        bg_rect = Rect(cx + padding, bar_y, bar_width, bar_height)
        context.draw_rectangle(bg_rect, fill_color=Color.from_tuple(bg_rgb), radius=4)

        # 进度条
        if progress > 0:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            fill_width = max(4, bar_width * progress)
            fill_rect = Rect(cx + padding, bar_y, fill_width, bar_height)
            context.draw_rectangle(fill_rect, fill_color=Color.from_tuple(primary_rgb), radius=4)

        # 百分比文本
        font = Font(size=10, weight=400)
        text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_regular)
        text_color = Color.from_tuple(text_rgb)
        pct_text = f"{progress * 100:.0f}%"
        text_rect = Rect(
            cx + padding,
            row_y + (cell_height - 10) / 2 - 2,
            bar_width,
            10
        )
        context.draw_text(pct_text, text_rect, font, text_color)


    def _render_checkbox_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染复选框单元格"""
        if cell_height is None:
            cell_height = self._row_height
        checked = bool(cell_value)
        box_size = self._CHECKBOX_SIZE
        box_x = cx + (col_width - box_size) / 2
        box_y = row_y + (cell_height - box_size) / 2

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        if checked:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            fill_color = Color.from_tuple(primary_rgb)
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=fill_color, radius=3
            )
            # 勾选标记（白色：主色背景上的勾选标记）
            white_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
            s = 3
            mid_x = box_x + box_size / 2
            mid_y = box_y + box_size / 2
            context.draw_line(mid_x - s, mid_y, mid_x - 1, mid_y + s, white_color, 2)
            context.draw_line(mid_x - 1, mid_y + s, mid_x + s, mid_y - s + 1, white_color, 2)
        else:
            context.draw_rectangle(
                Rect(box_x, box_y, box_size, box_size),
                fill_color=None, border_color=border_color, border_width=1, radius=3
            )


    def _render_radio_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                           cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染单选框单元格"""
        if cell_height is None:
            cell_height = self._row_height
        checked = bool(cell_value)
        size = 16
        x = cx + (col_width - size) / 2
        y = row_y + (cell_height - size) / 2

        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
        border_color = Color.from_tuple(border_rgb)

        # 外圆
        context.draw_rectangle(
            Rect(x, y, size, size),
            fill_color=None, border_color=border_color, border_width=1, radius=size / 2
        )

        if checked:
            primary_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.primary)
            inner_size = size - 6
            context.draw_rectangle(
                Rect(x + 3, y + 3, inner_size, inner_size),
                fill_color=Color.from_tuple(primary_rgb), radius=inner_size / 2
            )

    # ===== 表头复选框 + 全选/全不选 =====


    def _render_sequence_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                              cx: float, row_y: float, col_width: float,
                              font: Font, text_color: Color, row_idx: int):
        """渲染序号单元格（显示行号 1-based）"""
        seq = row_idx + 1
        display_value = str(seq)

        padding = 12
        content_w = col_width - padding * 2
        est_text_w = self._measure_text(display_value)

        text_offset = self._align_text_offset(col.align, content_w, est_text_w)

        text_x = cx + padding + text_offset
        cell_rect = Rect(
            text_x,
            row_y + (self._row_height - DesignTokens.typography.FONT_SIZE_BASE) / 2,
            max(1, content_w),
            DesignTokens.typography.FONT_SIZE_BASE
        )
        context.draw_text(display_value, cell_rect, font, text_color)


    def _render_image_cell(self, context: IGraphicsContext, col: TableColumn, cell_value: Any,
                           cx: float, row_y: float, col_width: float, cell_height: float = None):
        """渲染图片单元格（显示占位符或图片路径首字符）"""
        if cell_height is None:
            cell_height = self._row_height
        img_size = min(col_width - 16, cell_height - 8, 32)
        if img_size < 8:
            return
        img_x = cx + (col_width - img_size) / 2
        img_y = row_y + (cell_height - img_size) / 2

        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
        border_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)

        # 绘制占位背景
        context.draw_rectangle(
            Rect(img_x, img_y, img_size, img_size),
            fill_color=Color.from_tuple(bg_rgb),
            border_color=Color.from_tuple(border_rgb),
            border_width=1,
            radius=4
        )

        # 如果有值, 显示首字符作为占位
        if cell_value:
            display = str(cell_value)[:2]
            font = Font(size=10, weight=400)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_secondary)
            text_rect = Rect(img_x, img_y + (img_size - 10) / 2, img_size, 10)
            context.draw_text(display, text_rect, font, Color.from_tuple(text_rgb))


