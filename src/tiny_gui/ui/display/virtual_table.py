"""
VirtualTable 虚拟滚动数据表格组件
仅渲染可见行，适用于大数据量场景

设计参考: https://visactor.com/vtable

支持特性:
- 表格配置: records, columns, row_height, default_column_width, tooltip(超长省略提示),
            列宽手动调整(拖动标题分割线), empty_tip(空数据提示), row_key(行唯一键)
- 列配置: width(auto/fixed/min/max), sort(三态切换), cell_type(text/link/progress/
          checkbox/radio/sequence/image), custom_style, custom_render, field_format
- 对外接口: set_records, records, clear, append_records, insert_record,
            delete_records, update_record, get_select_records, get_select_keys,
            get_record_by_key
"""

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
from ..layouts._virtual_scroll_container import _VirtualScrollContainer
from ..layouts.scrollbar import Scrollbar
from .table import TableColumn

logger = logging.getLogger('tiny_gui')


from .virtual_table_data_mixin import VirtualTableDataMixin
from .virtual_table_sort_mixin import VirtualTableSortMixin
from .virtual_table_filter_mixin import VirtualTableFilterMixin
from .virtual_table_pagination_mixin import VirtualTablePaginationMixin
from .virtual_table_selection_mixin import VirtualTableSelectionMixin
from .virtual_table_edit_mixin import VirtualTableEditMixin
from .virtual_table_clipboard_mixin import VirtualTableClipboardMixin
from .virtual_table_events_mixin import VirtualTableEventsMixin
from .virtual_table_render_mixin import VirtualTableRenderMixin
from .virtual_table_cells_mixin import VirtualTableCellsMixin
class VirtualTable(
    VirtualTableDataMixin,
    VirtualTableSortMixin,
    VirtualTableFilterMixin,
    VirtualTablePaginationMixin,
    VirtualTableSelectionMixin,
    VirtualTableEditMixin,
    VirtualTableClipboardMixin,
    VirtualTableEventsMixin,
    VirtualTableRenderMixin,
    VirtualTableCellsMixin,
    _VirtualScrollContainer,
):
    """虚拟滚动数据表格组件 - VTable 风格"""

    # ===== 类级常量：字符宽度估算表（FONT_SIZE_BASE=14 时）=====
    _ASCII_CHAR_W = 7.0   # 等宽字体下 ASCII 平均宽度
    _CJK_CHAR_W = 14.0    # CJK 全角字符宽度
    _DIGIT_CHAR_W = 8.0
    # 单元格水平内边距（与渲染层 padding=12 对齐）
    _CELL_PADDING = 12.0
    # 省略号额外内边距（左右各 12px）
    _ELLIPSIS_PADDING = 24.0
    # ===== 布局常量（可被子类覆盖）=====
    _CHECKBOX_SIZE = 16          # checkbox 边长
    _MENU_ITEM_HEIGHT = 28       # 右键菜单项高度
    _MENU_WIDTH = 160            # 右键菜单宽度
    _WHEEL_STEP = 40             # 滚轮步长
    _RESIZE_HIT_RADIUS = 4       # 列宽拖拽热区半径

    def __init__(
        self,
        columns: List[TableColumn] = None,
        records: List[Dict] = None,
        data: List[Dict] = None,
        row_count: int = None,
        row_builder: Callable[[int], Dict] = None,
        stripe: bool = True,
        border: bool = True,
        row_height: float = 40,
        header_height: float = 44,
        default_column_width: float = 120,
        row_key: str = '',
        empty_tip: Union[str, Dict] = None,
        tooltip_enabled: bool = True,
        on_row_click: Callable[[int, Dict], None] = None,
        on_sort: Callable[[str, str], None] = None,
        on_select: Callable[[Any], None] = None,
        on_cell_click: Callable[[int, int, Any], None] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        frozen_col_count: int = 0,
        frozen_row_count: int = 0,
        width_mode: Union[TableWidthMode, str] = TableWidthMode.FIXED,
        select_mode: Union[TableSelectMode, str] = TableSelectMode.NONE,
        multiple_sort: bool = False,
        pagination: Dict = None,
        summary: Dict = None,
        row_height_func: Callable[[Dict, int], float] = None,
        header_groups: List[Dict] = None,
        ellipsis: bool = True,
        **kwargs
    ):
        """Initialize VirtualTable.

        Args:
            columns: 列定义列表（TableColumn 列表）
            records: 数据行列表（字典列表），VTable 风格参数
            data: 数据行列表，兼容旧版（与 records 等效，records 优先）
            row_count: 数据行总数，与 records/data 二选一（延迟构建模式）
            row_builder: 行数据构建器，接收索引返回字典
            stripe: 是否显示斑马纹
            border: 是否显示边框
            row_height: 行高
            header_height: 表头高度
            default_column_width: 默认列宽（列未指定 width 时使用）
            row_key: 行唯一键字段名，为空则使用索引作为 key
            empty_tip: 空数据提示，可为字符串或 {'text': str, 'icon': str}
            tooltip_enabled: 是否启用单元格超长省略提示
            on_row_click: 行点击回调 (row_idx, row_data)
            on_sort: 排序回调 (field, order)
            on_select: 选择变更回调 (selected_info)
            on_cell_click: 单元格点击回调 (row_idx, col_idx, cell_value)
            scrollbar_mode: 滚动条模式
            frozen_col_count: 冻结列数（左侧固定列数）
            frozen_row_count: 冻结行数（顶部固定数据行数，不含表头）
            width_mode: 容器级列宽模式 fixed/adaptive/auto
            select_mode: 选择模式 none/cell/row/multi_row
            multiple_sort: 是否支持多列排序
            pagination: 分页配置 {'per_page_count': int, 'current_page': int, 'total_count': int|None}
            summary: 表尾汇总配置 {'height': float, 'cells': {col_key: {'text': str, 'align': str, 'bg': str, 'color': str}}}
                     或 {'height': float, 'auto_sum': True} 自动求和数值列
            row_height_func: 动态行高计算函数 (row_data, row_idx) -> height，为 None 则使用固定行高
            header_groups: 列分组表头配置
            ellipsis: 内容超出宽度时显示省略号，鼠标悬停显示 tooltip
        """
        self._hovered_row = -1
        self._hovered_col = -1
        self._sort_states = []  # [(key, 'asc'|'desc'), ...]
        self._selected_keys: Set[Any] = set()
        self._selected_cells: Set[Tuple[Any, int]] = set()
        self._col_widths_cache = None
        self._frozen_col_count = frozen_col_count
        if frozen_row_count > 0:
            logger.warning("frozen_row_count 暂未实现，已自动置为 0")
        self._frozen_row_count = 0  # 强制为 0（暂未实现）
        self._width_mode = self.convert_enum(width_mode, TableWidthMode)
        self._select_mode = self.convert_enum(select_mode, TableSelectMode)
        self._multiple_sort = multiple_sort
        self._pagination = None
        self._sorted_indices = None  # 排序后的行索引映射
        self._summary_config = summary  # 表尾汇总配置
        self._summary_height = (summary or {}).get('height', row_height) if summary else 0
        self._row_height_func = row_height_func  # 动态行高函数
        self._row_heights_cache: Optional[List[float]] = None  # 行高缓存
        self._row_offsets_cache: Optional[List[float]] = None  # 行偏移量缓存
        self._header_groups = header_groups  # 列分组表头配置
        self._header_levels = self._calc_header_levels(header_groups) if header_groups else 1
        self._ellipsis = ellipsis  # 内容超长显示省略号

        # 水平虚拟滚动状态
        self._h_scroll_offset: float = 0  # 水平滚动偏移量
        self._h_max_scroll: float = 0  # 水平最大滚动距离
        self._h_scrollbar = None  # 水平滚动条
        self._enable_h_scroll: bool = True  # 是否启用水平虚拟滚动

        # 渲染缓存
        self._coord_cache_sig = None  # 坐标缓存签名
        self._col_abs_x_cache: List[float] = []  # 列绝对 x 缓存
        self._row_abs_y_cache: List[float] = []  # 行绝对 y 缓存
        self._body_font_cache = None  # 正文字体缓存
        self._col_widths_dirty: bool = True  # 列宽缓存是否脏
        self._col_widths_input_w: float = 0  # 列宽计算时的容器宽度
        self._col_content_sig = None  # 内容宽度缓存签名
        self._col_content_width_cache: Dict[str, float] = {}  # 列内容宽度缓存

        # VTable 新增属性
        self._default_column_width = default_column_width
        self._row_key = row_key or ''
        self._empty_tip = empty_tip
        self._tooltip_enabled = tooltip_enabled
        self._manual_widths: Dict[str, float] = {}  # 手动调整后的列宽 {col_key: width}
        self._resize_col_idx: Optional[int] = None  # 正在拖拽调整的列索引
        self._resize_start_x: float = 0
        self._resize_start_width: float = 0
        self._hovered_divider: Optional[int] = None  # 悬停的分割线对应的列索引

        # Tooltip
        self._cell_tooltip = None
        self._tooltip_hovered_cell: Optional[Tuple[int, int]] = None

        # 单元格编辑状态
        self._editing_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._editing_value: str = ''
        self._editor_component = None  # 编辑器组件实例（Input/Select）
        self._edit_history: List[Dict] = []  # 撤销栈 [{'row_key', 'col_key', 'old_value', 'new_value'}]
        self._redo_history: List[Dict] = []  # 重做栈
        self._on_cell_edit: Callable = kwargs.pop('on_cell_edit', None)
        self._edit_error: Optional[str] = None  # 当前编辑校验错误信息

        # 键盘导航状态
        self._focused_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._keyboard_navigation_enabled: bool = True

        # Key 索引缓存
        self._key_index_cache: Dict[Any, int] = {}  # row_key -> data_index

        # Checkbox 状态缓存（用于增量更新优化）
        self._checkbox_counts_cache: Dict = {'checked': 0, 'unchecked': 0, 'indeterminate': False}
        self._checkbox_cache_signature = None

        # 列拖拽排序状态
        self._dragging_col_idx: Optional[int] = None
        self._drag_over_col_idx: Optional[int] = None

        # 筛选状态
        self._filter_states: Dict[str, Any] = {}  # {col_key: filter_value}
        self._filtered_indices: Optional[List[int]] = None  # 筛选后的行索引映射
        self._filter_panel_open: Optional[int] = None  # 打开筛选面板的列索引

        # 右键菜单状态
        self._context_menu: Optional[Dict] = None  # {'x', 'y', 'row_idx', 'col_idx'}

        # 复制粘贴状态
        self._clipboard: Optional[str] = None

        # 从 kwargs 中提取 overscan_count，父类使用默认值 5，我们优先使用自己的默认值
        user_overscan = kwargs.pop('overscan_count', None)
        super().__init__(
            scrollbar_mode=scrollbar_mode,
            scroll_direction='vertical',
            **kwargs
        )
        if user_overscan is not None:
            self._overscan_count = user_overscan
        else:
            self._overscan_count = 2

        # 创建水平滚动条
        if self._enable_h_scroll and self._scrollbar_mode != ScrollbarMode.NEVER:
            self._h_scrollbar = Scrollbar(
                orientation='horizontal',
                mode=self._scrollbar_mode,
                on_scroll=self._on_h_scrollbar_scroll
            )
            self.add_child(self._h_scrollbar)

        self.columns = columns or []

        # 数据初始化: records 优先, 其次 data, 其次 row_count + row_builder
        actual_data = records if records is not None else data
        if actual_data is not None:
            self._data = actual_data
            self._row_count = len(actual_data)
            self._row_builder = None
        elif row_count is not None:
            self._data = []
            self._row_count = row_count
            self._row_builder = row_builder
        else:
            self._data = []
            self._row_count = 0
            self._row_builder = None

        self.stripe = stripe
        self.border = border
        self.row_height = row_height
        self.header_height = header_height
        self._on_row_click = on_row_click
        self._on_sort = on_sort
        self._on_select = on_select
        self._on_cell_click = on_cell_click

        if pagination is not None:
            self.pagination = pagination

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_UP, self._handle_mouse_up)
        self.on(EventType.MOUSE_DOUBLE_CLICK, self._handle_double_click)
        self.on(EventType.CONTEXT_MENU, self._handle_right_click)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    # ===== VTable 风格公开接口 =====


