"""VirtualTable 列定义

参考 VTable 列配置，支持列宽模式、排序、单元格类型、格式化、自定义渲染等。

从原 __init__.py 拆分而来，保持 API 完全兼容。
"""

from typing import Any, Callable, Dict, List, Optional, Union, cast

from ...core import Component
from ...enums import (
    TableCellType,
    TableColumnAlign,
    TableColumnWidthMode,
)


class TableColumn:
    """表格列定义

    参考 VTable 列配置，支持：
    - 列宽模式 width_mode: fixed/auto/min/max（结合 width/min_width/max_width）
    - 排序 sortable: True/False（三态切换：asc → desc → 取消）
    - 单元格类型 cell_type: text/link/progress/checkbox/radio/sequence/image
    - 内容格式化 field_format: (value, row_data, row_idx) -> str
    - 自定义样式 custom_style: (value, row_data, row_idx) -> dict（颜色/对齐等）
    - 自定义渲染 custom_render: (value, row_data, row_idx) -> Component|str|dict
    - 列宽手动调整 resizeable: True/False
    - 列可见性 visible: True/False（运行时切换）
    - 单元格编辑 editable: True/False + editor: text/number/select/date + validator
    - 列筛选 filterable: True/False + filter_options + filter_func
    - 列拖拽排序 draggable: True/False
    - 条件格式化 conditional_format: 数据条/色阶/图标集
    """

    # 公开属性声明：避免 mypy 在跨模块（mixin/Protocol）引用时无法推导类型
    editable: bool
    filter_func: Optional[Callable[[Any, Any], bool]]
    sortable: Union[bool, Callable]
    visible: bool

    def __init__(
        self,
        key: str,
        title: str,
        width: Optional[float] = None,
        width_mode: Union[TableColumnWidthMode, str] = TableColumnWidthMode.FIXED,
        min_width: Optional[float] = None,
        max_width: Optional[float] = None,
        align: Union[TableColumnAlign, str] = TableColumnAlign.LEFT,
        sortable: Union[bool, Callable] = False,
        cell_type: Optional[Union["TableCellType", str]] = None,
        cell_format: Optional[Callable[[Any], str]] = None,
        field_format: Optional[Callable[..., str]] = None,
        custom_style: Optional[Callable[[Any, Dict, int], Dict]] = None,
        custom_render: Optional[Callable[[Any, Dict, int], "Component"]] = None,
        resizeable: bool = True,
        visible: bool = True,
        editable: bool = False,
        editor: str = "text",
        validator: Optional[Callable[[Any, Dict, int], Union[bool, str]]] = None,
        filterable: bool = False,
        filter_options: Optional[List] = None,
        filter_func: Optional[Callable[[Any, Any], bool]] = None,
        draggable: bool = False,
        conditional_format: Optional[Dict] = None,
    ) -> None:
        """
        Args:
            key: 字段名
            title: 列标题
            width: 列宽
            width_mode: 列宽模式 fixed/auto/min/max
            min_width: 最小宽度约束
            max_width: 最大宽度约束
            align: 对齐方式 left/center/right
            sortable: 是否可排序
            cell_type: 单元格类型 text/link/progress/checkbox/radio/sequence/image
            cell_format: 单元格内容格式化 (value) -> str
            field_format: 字段格式化 (value, row_data, row_idx) -> str
            custom_style: 自定义样式，返回 dict
            custom_render: 自定义渲染，返回 Component 实例
            resizeable: 是否允许手动调整列宽
            visible: 列是否可见
            editable: 单元格是否可编辑
            editor: 编辑器类型 text/number/select/date
            validator: 校验函数
            filterable: 是否可筛选
            filter_options: 筛选选项列表
            filter_func: 自定义筛选函数
            draggable: 是否允许拖拽列标题
            conditional_format: 条件格式化配置
        """
        self.key = key
        self.title = title
        self.width = width
        self.width_mode = cast(TableColumnWidthMode, width_mode)
        self.min_width = min_width
        self.max_width = max_width
        self.align = cast(TableColumnAlign, align)
        self.sortable = sortable
        self.cell_type = cell_type
        self.cell_format = cell_format
        self.field_format = field_format
        self.custom_style = custom_style
        self.custom_render = custom_render
        self.resizeable = resizeable
        self.visible = visible
        self.editable = editable
        self.editor = editor
        self.validator = validator
        self.filterable = filterable
        self.filter_options = filter_options
        self.filter_func = filter_func
        self.draggable = draggable
        self.conditional_format = conditional_format

    @property
    def align(self) -> TableColumnAlign:
        return self._align

    @align.setter
    def align(self, value: Union[TableColumnAlign, str]):
        self._align = Component.convert_enum(value, TableColumnAlign)

    @property
    def width_mode(self) -> TableColumnWidthMode:
        return self._width_mode

    @width_mode.setter
    def width_mode(self, value: Union[TableColumnWidthMode, str]):
        self._width_mode = Component.convert_enum(value, TableColumnWidthMode)

    @property
    def cell_type(self):
        return self._cell_type

    @cell_type.setter
    def cell_type(self, value):
        if value is None:
            from ...enums import TableCellType

            self._cell_type = TableCellType.TEXT
        else:
            from ...enums import TableCellType

            self._cell_type = Component.convert_enum(value, TableCellType)

    def format_value(self, value: Any, row_data: Dict, row_idx: int) -> str:
        """统一格式化入口：优先 field_format，其次 cell_format，最后 str(value)"""
        if self.field_format is not None:
            try:
                return self.field_format(value, row_data, row_idx)
            except TypeError:
                return self.field_format(value)
        if self.cell_format is not None:
            return self.cell_format(value)
        return "" if value is None else str(value)
