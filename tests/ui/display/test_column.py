"""TableColumn 列定义独立测试

验证 column.py 拆分后的：
1. 导入路径正确（从 virtual_table 包和 column 子模块均可导入）
2. format_value 三级回退逻辑（field_format → cell_format → str）
3. 全部枚举类型转换（width_mode / align / cell_type）
4. 默认值与边界情况
"""

import pytest

from tiny_gui.ui.display.virtual_table import TableColumn
from tiny_gui.ui.display.virtual_table.column import TableColumn as TableColumnDirect
from tiny_gui.ui.enums import (
    TableCellType,
    TableColumnAlign,
    TableColumnWidthMode,
)


class TestColumnImport:
    """验证拆分后导入路径兼容"""

    def test_same_class(self):
        # 包级导入和子模块直接导入应是同一个类
        assert TableColumn is TableColumnDirect

    def test_class_location(self):
        assert TableColumn.__module__ == "tiny_gui.ui.display.virtual_table.column"

    def test_class_name(self):
        assert TableColumn.__name__ == "TableColumn"


class TestColumnDefaults:
    """默认值验证"""

    def test_minimal_init(self):
        col = TableColumn(key="name", title="名称")
        assert col.key == "name"
        assert col.title == "名称"
        assert col.width is None
        assert col.sortable is False
        assert col.cell_type == TableCellType.TEXT
        assert col.cell_format is None
        assert col.field_format is None
        assert col.custom_style is None
        assert col.custom_render is None
        assert col.resizeable is True
        assert col.visible is True
        assert col.editable is False
        assert col.editor == "text"
        assert col.validator is None
        assert col.filterable is False
        assert col.filter_options is None
        assert col.filter_func is None
        assert col.draggable is False
        assert col.conditional_format is None

    def test_width_mode_default_is_fixed(self):
        col = TableColumn(key="x", title="X")
        assert col.width_mode == TableColumnWidthMode.FIXED

    def test_align_default_is_left(self):
        col = TableColumn(key="x", title="X")
        assert col.align == TableColumnAlign.LEFT

    def test_cell_type_none_defaults_to_text(self):
        col = TableColumn(key="x", title="X", cell_type=None)
        assert col.cell_type == TableCellType.TEXT


class TestColumnEnumConversion:
    """枚举字符串 → 枚举值转换"""

    @pytest.mark.parametrize(
        "mode_str,expected",
        [
            ("fixed", TableColumnWidthMode.FIXED),
            ("auto", TableColumnWidthMode.AUTO),
            ("min", TableColumnWidthMode.MIN),
            ("max", TableColumnWidthMode.MAX),
        ],
    )
    def test_width_mode_str_conversion(self, mode_str, expected):
        col = TableColumn(key="x", title="X", width_mode=mode_str)
        assert col.width_mode == expected

    @pytest.mark.parametrize(
        "align_str,expected",
        [
            ("left", TableColumnAlign.LEFT),
            ("center", TableColumnAlign.CENTER),
            ("right", TableColumnAlign.RIGHT),
        ],
    )
    def test_align_str_conversion(self, align_str, expected):
        col = TableColumn(key="x", title="X", align=align_str)
        assert col.align == expected

    @pytest.mark.parametrize(
        "cell_type_str,expected",
        [
            ("text", TableCellType.TEXT),
            ("link", TableCellType.LINK),
            ("progress", TableCellType.PROGRESS),
            ("checkbox", TableCellType.CHECKBOX),
            ("radio", TableCellType.RADIO),
            ("sequence", TableCellType.SEQUENCE),
            ("image", TableCellType.IMAGE),
        ],
    )
    def test_cell_type_str_conversion(self, cell_type_str, expected):
        col = TableColumn(key="x", title="X", cell_type=cell_type_str)
        assert col.cell_type == expected

    def test_width_mode_enum_passthrough(self):
        col = TableColumn(key="x", title="X", width_mode=TableColumnWidthMode.AUTO)
        assert col.width_mode == TableColumnWidthMode.AUTO

    def test_align_enum_passthrough(self):
        col = TableColumn(key="x", title="X", align=TableColumnAlign.CENTER)
        assert col.align == TableColumnAlign.CENTER


class TestFormatValue:
    """format_value 三级回退逻辑"""

    def test_field_format_takes_priority(self):
        """field_format 优先级最高"""
        col = TableColumn(
            key="price",
            title="价格",
            field_format=lambda v, row, idx: f"${v:.2f}",
            cell_format=lambda v: f"#{v}",
        )
        result = col.format_value(9.5, {"price": 9.5}, 0)
        assert result == "$9.50"

    def test_cell_format_fallback(self):
        """无 field_format 时用 cell_format"""
        col = TableColumn(
            key="price",
            title="价格",
            cell_format=lambda v: f"#{v}",
        )
        result = col.format_value(100, {"price": 100}, 0)
        assert result == "#100"

    def test_str_fallback(self):
        """无任何格式化函数时用 str(value)"""
        col = TableColumn(key="x", title="X")
        assert col.format_value(42, {"x": 42}, 0) == "42"
        assert col.format_value("hello", {"x": "hello"}, 0) == "hello"

    def test_none_value_returns_empty(self):
        """None 值返回空字符串"""
        col = TableColumn(key="x", title="X")
        assert col.format_value(None, {"x": None}, 0) == ""

    def test_field_format_single_arg_compat(self):
        """field_format 签名不匹配（单参数）时回退到单参数调用"""
        col = TableColumn(
            key="x",
            title="X",
            field_format=lambda v: f"[{v}]",
        )
        # field_format 接收 (value, row_data, row_idx) 会 TypeError，回退到 (value)
        result = col.format_value("test", {"x": "test"}, 0)
        assert result == "[test]"

    def test_field_format_exception_propagates(self):
        """field_format 抛非 TypeError 异常时应传播"""

        def bad_fmt(v, row, idx):
            raise ValueError("bad")

        col = TableColumn(key="x", title="X", field_format=bad_fmt)
        with pytest.raises(ValueError, match="bad"):
            col.format_value("test", {"x": "test"}, 0)


class TestColumnWidthConstraints:
    """列宽约束参数"""

    def test_explicit_width(self):
        col = TableColumn(key="x", title="X", width=200)
        assert col.width == 200

    def test_min_max_width(self):
        col = TableColumn(key="x", title="X", min_width=50, max_width=300)
        assert col.min_width == 50
        assert col.max_width == 300

    def test_sortable_callable(self):
        """sortable 可以是可调用对象（自定义排序）"""

        def cmp(a, b):
            return 0

        col = TableColumn(key="x", title="X", sortable=cmp)
        assert col.sortable is cmp

    def test_all_edit_params(self):
        """编辑相关参数"""

        def validator(v, row, idx):
            return True

        col = TableColumn(
            key="x",
            title="X",
            editable=True,
            editor="number",
            validator=validator,
        )
        assert col.editable is True
        assert col.editor == "number"
        assert col.validator is validator

    def test_filter_params(self):
        """筛选相关参数"""
        opts = [{"label": "A", "value": "a"}]

        def func(val, filter_val):
            return val == filter_val

        col = TableColumn(
            key="x",
            title="X",
            filterable=True,
            filter_options=opts,
            filter_func=func,
        )
        assert col.filterable is True
        assert col.filter_options is opts
        assert col.filter_func is func

    def test_conditional_format(self):
        """条件格式化配置"""
        cfg = {"type": "data_bar", "min": 0, "max": 100}
        col = TableColumn(key="x", title="X", conditional_format=cfg)
        assert col.conditional_format is cfg
