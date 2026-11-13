"""VirtualTable 主类（Mixin 组装 + 状态初始化 + 生命周期）。

数据 / 交互 / 渲染行为分别位于 ``data`` / ``interaction`` / ``render`` 子包；
本模块只保留主类，不承担包级 re-export。

当前不支持的能力（明确标注，本轮不扩范围）：
- 多级分组表头：仅支持 2 级（分组行 + 列标题行），更深嵌套钳制到 2 级。

列筛选：``filterable`` 列在表头显示筛选图标，点击打开 ``FilterDropdown``
（有 ``filters`` 时选项单选，否则包含匹配输入）；也可直接调用
``set_filter`` / ``clear_filter``。
"""

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union, cast

from ....core import Color
from ....core.events import EventType
from ....libs.lru_cache import LruCache
from ....platform.rendering import IGraphicsContext
from ...enums import ScrollbarMode, TableSelectMode, TableWidthMode
from ...layouts._virtual_scroll_container import _VirtualScrollContainer
from ...layouts.scrollbar import Scrollbar
from .column import TableColumn
from .data import (
    VirtualTableClipboardMixin,
    VirtualTableDataMixin,
    VirtualTableFilterMixin,
    VirtualTableSortMixin,
)
from .interaction import (
    VirtualTableEditMixin,
    VirtualTableEventsMixin,
    VirtualTableSelectionMixin,
)
from .render import (
    VirtualTableCellsMixin,
    VirtualTableRenderMixin,
)
from .render.theme_cache import ThemeCacheMixin

# ===== VirtualTable =====


class Table(
    ThemeCacheMixin,
    VirtualTableDataMixin,
    VirtualTableSortMixin,
    VirtualTableFilterMixin,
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
    _ASCII_CHAR_W = 7.0  # 等宽字体下 ASCII 平均宽度
    _CJK_CHAR_W = 14.0  # CJK 全角字符宽度
    _DIGIT_CHAR_W = 8.0
    # 单元格水平内边距（与渲染层 padding=12 对齐）
    _CELL_PADDING = 12.0
    # 省略号额外内边距（左右各 16px，右方留空间给排序指示器）
    _ELLIPSIS_PADDING = 32.0
    # ===== 布局常量（可被子类覆盖）=====
    _WHEEL_STEP = 40  # 滚轮步长
    _RESIZE_HIT_RADIUS = 4  # 列宽拖拽热区半径
    _DRAG_THRESHOLD = 4  # 列拖拽触发位移阈值（超过才判定为拖拽，否则视为点击排序）

    def __init__(
        self,
        columns: Optional[List[TableColumn]] = None,
        data_source: Optional[List[Dict]] = None,
        row_count: Optional[int] = None,
        row_builder: Optional[Callable[[int], Dict]] = None,
        stripe: bool = True,
        border: bool = True,
        row_height: float = 40,
        header_height: float = 44,
        default_column_width: float = 120,
        row_key: Optional[str] = "key",
        empty_tip: Optional[Union[str, Dict]] = None,
        tooltip_enabled: bool = True,
        on_row_click: Optional[Callable[[int, Dict], None]] = None,
        on_change: Optional[Callable] = None,
        on_select: Optional[Callable[[Any], None]] = None,
        on_cell_click: Optional[Callable[[int, int, Any], None]] = None,
        scrollbar_mode: Union[ScrollbarMode, str] = ScrollbarMode.THUMB_ONLY,
        frozen_col_count: int = 0,
        width_mode: Union[TableWidthMode, str] = TableWidthMode.FIXED,
        select_mode: Union[TableSelectMode, str] = TableSelectMode.NONE,
        multiple_sort: bool = False,
        summary: Optional[Dict] = None,
        row_height_func: Optional[Callable[[Dict, int], float]] = None,
        header_groups: Optional[List[Dict]] = None,
        ellipsis: bool = True,
        **kwargs,
    ) -> None:
        """Initialize VirtualTable.

        Args:
            columns: 列定义列表（TableColumn 列表）
            data_source: 数据行（普通 dict 列表 / Signal getter）
            row_count: 数据行总数，与 data_source 二选一（延迟构建模式）
            row_builder: 行数据构建器，接收索引返回字典
            stripe: 是否显示斑马纹
            border: 是否显示边框
            row_height: 行高
            header_height: 表头高度
            default_column_width: 默认列宽（列未指定 width 时使用）
            row_key: 行唯一键字段名，默认 "key"；显式 None 才使用索引身份（不稳定）
            empty_tip: 空数据提示，可为字符串或 {'text': str, 'icon': str}
            tooltip_enabled: 是否启用单元格超长省略提示
            on_row_click: 行点击回调 (row_idx, row_data)
            on_change: 用户排序/筛选后统一回调 (pagination, filters, sorter, extra)
            on_select: 选择变更回调 (selected_info)
            on_cell_click: 单元格点击回调 (row_idx, col_idx, cell_value)
            scrollbar_mode: 滚动条模式
            frozen_col_count: 冻结列数（左侧固定列数）
            width_mode: 容器级列宽模式 fixed/adaptive/auto
            select_mode: 选择模式 none/cell/row/multi_row
            multiple_sort: 是否支持多列排序
            summary: 表尾汇总配置 {'height': float, 'cells': {col_key: {'text': str, 'align': str, 'bg': str, 'color': str}}}
                     或 {'height': float, 'auto_sum': True} 自动求和数值列
            row_height_func: 动态行高计算函数 (row_data, row_idx) -> height，为 None 则使用固定行高
            header_groups: 列分组表头配置
            ellipsis: 内容超出宽度时显示省略号，鼠标悬停显示 tooltip
        """
        # 从 kwargs 中提取（必须在 super 前 pop，避免透传给父类）
        cell_edit_cb = kwargs.pop("on_cell_edit", None)
        user_overscan = kwargs.pop("overscan_count", None)
        super().__init__(scrollbar_mode=scrollbar_mode, scroll_direction="vertical", **kwargs)
        if user_overscan is not None:
            self._overscan_count = user_overscan
        else:
            self._overscan_count = 2

        # 纯内部状态（统一在 super 之后初始化）
        self._hovered_row = -1
        self._hovered_col = -1
        self._sort_states: List[Tuple[str, str]] = []  # [(key, 'asc'|'desc'), ...]
        self._selected_keys: Set[Any] = set()
        self._selected_cells: Set[Tuple[Any, int]] = set()
        self._col_widths_cache = None
        self._frozen_col_count = frozen_col_count
        self._width_mode = self.convert_enum(width_mode, TableWidthMode)
        self._select_mode = self.convert_enum(select_mode, TableSelectMode)
        self._multiple_sort = multiple_sort
        self._sorted_indices = None  # 排序后的行索引映射
        self._summary_config = summary  # 表尾汇总配置
        self._summary_height = (summary or {}).get("height", row_height) if summary else 0
        self._row_height_func = row_height_func  # 动态行高函数
        self._row_heights_cache: Optional[List[float]] = None  # 行高缓存
        self._row_offsets_cache: Optional[List[float]] = None  # 行偏移量缓存
        self._header_groups = header_groups  # 列分组表头配置
        # 表头分组仅支持 2 级（VT17）：非嵌套=1，存在嵌套=2，更深层级一律钳制。
        self._header_levels = 2 if any("groups" in g for g in (header_groups or [])) else 1
        self._ellipsis = ellipsis  # 内容超长显示省略号

        # 水平虚拟滚动状态
        self._h_scroll_offset: float = 0  # 水平滚动偏移量
        self._h_max_scroll: float = 0  # 水平最大滚动距离
        self._h_scrollbar = None  # 水平滚动条
        self._enable_h_scroll: bool = True  # 是否启用水平虚拟滚动

        # 渲染缓存
        self._body_font_cache = None  # 正文字体缓存
        self._col_widths_dirty: bool = True  # 列宽缓存是否脏
        self._col_widths_input_w: float = 0  # 列宽计算时的容器宽度
        self._col_content_sig = None  # 内容宽度缓存签名
        self._col_content_width_cache: Dict[str, float] = {}  # 列内容宽度缓存
        self._content_version = 0  # 数据内容版本号（VT9，所有写入路径递增）
        # VT16：custom_render 结果缓存 + 已加入组件树的自定义组件（layout 阶段物化）
        self._custom_render_cache: Dict[Tuple[int, str], Any] = {}
        self._custom_components: Dict[Tuple[int, str], Any] = {}

        # P0 性能优化：主题色预解析缓存 + 精确文本测量缓存
        self._theme_color_cache: Dict[str, Color] = {}  # hex -> Color 缓存
        self._theme_rgb_cache: Dict[str, Tuple[int, int, int]] = {}  # hex -> rgb tuple 缓存
        # 文本测量缓存：LRU 淘汰避免全量清空引起的缓存抖动
        self._text_measure_cache: "LruCache[Tuple[str, int, str, int, bool, float], float]" = LruCache(
            max_size=2000
        )
        self._measure_context: Optional[IGraphicsContext] = None  # 测量用 context（render 阶段注入）
        self._measure_dpi_scale = 1.0  # VT16：DPI 变化时失效文本测量缓存
        # VTable 新增属性
        self._default_column_width = default_column_width
        self._row_key = row_key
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
        self._header_tooltip_col: int = -1  # header tooltip 当前显示的列，-1 表示隐藏

        # 单元格编辑状态
        self._editing_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._editing_value: str = ""
        self._editor_component = None  # 编辑器组件实例（Input/Select）
        self._edit_history: List[Dict] = []  # 撤销栈 [{'row_key', 'col_key', 'old_value', 'new_value'}]
        self._redo_history: List[Dict] = []  # 重做栈
        self._on_cell_edit: Optional[Callable] = cell_edit_cb
        self._edit_error: Optional[str] = None  # 当前编辑校验错误信息

        # 键盘导航状态
        self._focused_cell: Optional[Tuple[int, int]] = None  # (row_idx, col_idx)
        self._keyboard_navigation_enabled: bool = True

        # Key 索引缓存
        self._key_index_cache: Optional[Dict[Any, int]] = None  # row_key -> data_index（懒构建）

        # Checkbox 状态缓存（用于增量更新优化）
        # 结构: Dict[col_key, Tuple[checked_count, total_count]]
        self._checkbox_counts_cache: Dict[str, Tuple[int, int]] = {}
        self._checkbox_cache_signature = None

        # 列拖拽排序状态
        self._dragging_col_idx: Optional[int] = None  # 正在拖拽的列索引
        self._drag_pending_col: Optional[int] = None  # 按下未确认的列索引（移动超过阈值才进入拖拽）
        self._drag_start_x: float = 0  # 拖拽按下起点 x
        self._drag_start_y: float = 0  # 拖拽按下起点 y

        # 筛选状态
        self._filter_states: Dict[str, Any] = {}  # {col_key: filter_value}
        self._filtered_indices: Optional[List[int]] = None  # 筛选后的行索引映射
        self._filter_panel_open: Optional[int] = None  # 当前打开的筛选面板列索引
        self._filter_dropdown = None  # FilterDropdown 实例

        # 右键菜单状态（window.context_menu 返回的浮层句柄）
        self._context_menu = None

        # 复制粘贴状态（VT14：内部 TSV 的空占位坐标，供 CELL 复制粘贴保列号）
        self._clipboard: Optional[str] = None
        self._clipboard_placeholders: Set[Tuple[int, int]] = set()

        # 创建水平滚动条
        if self._enable_h_scroll and self._scrollbar_mode != ScrollbarMode.NEVER:
            self._h_scrollbar = Scrollbar(
                orientation="horizontal",
                mode=self._scrollbar_mode,
                on_scroll=cast(Callable[..., Any], self._on_h_scrollbar_scroll),
            )
            self.add_child(self._h_scrollbar)

        self.columns = columns or []

        # 数据初始化: data_source 优先（支持 Signal getter / 普通 list），
        # 其次 row_count + row_builder 懒构建模式
        self._row_count = 0  # _set_data 依赖，先初始化
        if data_source is not None:
            self.data_source = data_source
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
        self._on_change = on_change
        self._on_select = on_select
        self._on_cell_click = on_cell_click

        # 事件回调的 self 类型为宿主 Protocol；注册时收窄为普通 Callable，
        # 避免 mypy 因 VirtualTable 与 Protocol 的结构性检查产生误报。
        self.on(EventType.MOUSE_MOVE, cast(Callable[..., Any], self._handle_mouse_move))
        self.on(EventType.MOUSE_LEAVE, cast(Callable[..., Any], self._handle_mouse_leave))
        self.on(EventType.MOUSE_DOWN, cast(Callable[..., Any], self._handle_mouse_down))
        self.on(EventType.MOUSE_UP, cast(Callable[..., Any], self._handle_mouse_up))
        self.on(EventType.MOUSE_DOUBLE_CLICK, cast(Callable[..., Any], self._handle_double_click))
        self.on(EventType.CONTEXT_MENU, cast(Callable[..., Any], self._handle_right_click))
        self.on(EventType.KEY_DOWN, cast(Callable[..., Any], self._handle_key_down))
        # 滚轮由 _VirtualScrollContainer 统一注册 _handle_mouse_wheel_event（VT3）：
        # 包装器完成 MouseInputEvent 类型检查 + hit_test 后动态分派到本类覆盖的
        # _handle_mouse_wheel，此处不得重复注册，否则一次滚轮会走两遍（80 而非 40）。

    @property
    def on_change(self):
        """用户排序/筛选后的统一回调（可运行时替换/置 None）。"""
        return self._on_change

    @on_change.setter
    def on_change(self, value):
        self._on_change = value

    def _emit_table_change(self, action: str):
        if self._on_change is None:
            return
        col_map = {col.key: col for col in self._columns}
        filters: Dict[str, List] = {}
        for column_key, filter_value in self._filter_states.items():
            col = col_map.get(column_key)
            field = col.data_index if col is not None else column_key
            filters[field] = [filter_value]
        sorter_items = self.sort_state
        sorter: Any = None if not sorter_items else (sorter_items[0] if len(sorter_items) == 1 else sorter_items)
        self._on_change(None, filters, sorter, {"action": action})

    def _reset_interaction_state(self):
        """卸载 / 重挂载时重置所有瞬时交互状态（VT15）。

        ``unmount`` 只清理订阅并保留属性绑定；编辑态、右键菜单、tooltip、
        拖拽与 hover 若不清掉，重挂载后会作为僵尸状态继续参与命中与渲染。
        """
        if self._editing_cell is not None or self._editor_component is not None:
            self._teardown_editor()
        self.close_context_menu()
        self._hovered_row = -1
        self._hovered_col = -1
        self._hovered_divider = None
        self._tooltip_hovered_cell = None
        self._header_tooltip_col = -1
        self._cell_tooltip = None
        self._resize_col_idx = None
        self._dragging_col_idx = None
        self._drag_pending_col = None
        self._edit_error = None
        self.close_filter_dropdown()
        self._filter_panel_open = None
        self.request_repaint()

    def unmount(self):
        """卸载时清理资源"""
        from ....theme import theme_manager

        theme_manager.remove_listener(self._on_theme_changed)
        self._reset_interaction_state()
        super().unmount()

    def on_mount(self):
        """挂载时注册主题切换监听（缓存失效 + 重布局重绘）"""
        super().on_mount()
        self._reset_interaction_state()
        from ....theme import theme_manager

        theme_manager.add_listener(self._on_theme_changed)

    def _on_theme_changed(self, theme_name: str):
        """主题切换：清空字体/列宽缓存并强制重布局重绘"""
        cast(Callable[[], Any], self._invalidate_theme_cache)()
        cast(Callable[[], Any], self._invalidate_text_measure_cache)()
        # 字体变化会改变 AUTO/MAX 内容宽：走统一内容失效链（VT9）
        self._invalidate_content_cache()
        self.request_layout()
        self.request_repaint()

    # ===== VTable 风格公开接口 =====
