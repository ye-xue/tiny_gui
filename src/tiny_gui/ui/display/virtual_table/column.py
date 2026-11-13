"""Table 列定义

``data_index`` 是数据字段（当前仅支持平面字符串字段）；``key`` 是列身份，
省略时使用 ``data_index``。排序/筛选/列宽等状态按列身份 key 记录。
"""

from typing import Any, Callable, Dict, List, Optional, Union, cast

from ...core import Component
from ...enums import (
    TableCellType,
    TableColumnAlign,
    TableColumnWidthMode,
)


class TableColumn:
    """表格列定义。"""

    editable: bool
    on_filter: Optional[Callable[[Any, Dict], bool]]
    sorter: Union[bool, Callable[[Dict, Dict], int]]
    visible: bool

    def __init__(
        self,
        data_index: str,
        title: str,
        key: Optional[str] = None,
        width: Optional[float] = None,
        width_mode: Union[TableColumnWidthMode, str] = TableColumnWidthMode.FIXED,
        min_width: Optional[float] = None,
        max_width: Optional[float] = None,
        align: Union[TableColumnAlign, str] = TableColumnAlign.LEFT,
        sorter: Union[bool, Callable[[Dict, Dict], int]] = False,
        cell_type: Optional[Union["TableCellType", str]] = None,
        render: Optional[Callable[[Any, Dict, int], Any]] = None,
        cell_style: Optional[Callable[[Any, Dict, int], Dict]] = None,
        resizable: bool = True,
        visible: bool = True,
        editable: bool = False,
        editor: str = "text",
        validator: Optional[Callable[[Any, Dict, int], Union[bool, str]]] = None,
        filterable: bool = False,
        filters: Optional[List] = None,
        on_filter: Optional[Callable[[Any, Dict], bool]] = None,
        draggable: bool = False,
        conditional_format: Optional[Dict] = None,
    ) -> None:
        """
        Args:
            data_index: 数据字段名（当前仅支持平面字符串字段）
            title: 列标题
            key: 列身份（省略时使用 data_index）
            width: 列宽
            width_mode: 列宽模式 fixed/auto/min/max
            min_width: 最小宽度约束
            max_width: 最大宽度约束
            align: 对齐方式 left/center/right
            sorter: True 使用内置排序；callable 为 (record_a, record_b) -> int 比较器
            cell_type: 单元格类型 text/link/progress/checkbox/radio/sequence/image
            render: 单元格渲染 (value, record, index) -> str/Component/样式字典
            cell_style: 原生样式字典回调 (value, record, index) -> dict
            resizable: 是否允许手动调整列宽
            visible: 列是否可见
            editable: 单元格是否可编辑
            editor: 编辑器类型 text/number/select/date
            validator: 校验函数
            filterable: 是否可筛选（原生开关）
            filters: 单值筛选选项
            on_filter: 自定义筛选 (filter_value, record) -> bool
            draggable: 是否允许拖拽列标题
            conditional_format: 条件格式化配置
        """
        self.data_index = data_index
        self.key = key or data_index
        self.title = title
        self.width = width
        self.width_mode = cast(TableColumnWidthMode, width_mode)
        self.min_width = min_width
        self.max_width = max_width
        self.align = cast(TableColumnAlign, align)
        self.sorter = sorter
        self.cell_type = cell_type
        self.render = render
        self.cell_style = cell_style
        self.resizable = resizable
        self.visible = visible
        self.editable = editable
        self.editor = editor
        self.validator = validator
        self.filterable = filterable
        self.filters = filters
        self.on_filter = on_filter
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
        from ...enums import TableCellType

        self._cell_type = TableCellType.TEXT if value is None else Component.convert_enum(value, TableCellType)

    def format_value(self, value: Any, row_data: Dict, row_idx: int) -> str:
        """文本格式化入口：``render`` 返回字符串时使用，其余结果由渲染层消费。"""
        if self.render is not None:
            result = self.render(value, row_data, row_idx)
            return result if isinstance(result, str) else ""
        return "" if value is None else str(value)
