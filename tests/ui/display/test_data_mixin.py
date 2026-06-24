"""数据层 Mixin 独立测试

验证 data/ 目录拆分后的：
1. 导入路径正确（从 data 子包可导入各 Mixin）
2. _sort_key_safe 排序安全包装器
3. _csv_escape CSV 转义
4. Mixin 类定义位置正确

数据 CRUD / 排序 / 筛选的集成行为已由 test_table.py 覆盖，
此处聚焦拆分后的模块独立性与纯函数逻辑。
"""

import pytest

from tiny_gui.ui.display.virtual_table.data import (
    VirtualTableClipboardMixin,
    VirtualTableDataMixin,
    VirtualTableFilterMixin,
    VirtualTableSortMixin,
    _sort_key_safe,
)
from tiny_gui.ui.display.virtual_table.data.clipboard_mixin import (
    VirtualTableClipboardMixin as ClipboardDirect,
)
from tiny_gui.ui.display.virtual_table.data.data_mixin import (
    VirtualTableDataMixin as DataDirect,
)
from tiny_gui.ui.display.virtual_table.data.filter_mixin import (
    VirtualTableFilterMixin as FilterDirect,
)
from tiny_gui.ui.display.virtual_table.data.sort_mixin import (
    VirtualTableSortMixin as SortDirect,
    _sort_key_safe as _sort_key_direct,
)


class TestModuleImport:
    """验证拆分后导入路径兼容"""

    def test_data_mixin_same_class(self):
        assert VirtualTableDataMixin is DataDirect

    def test_sort_mixin_same_class(self):
        assert VirtualTableSortMixin is SortDirect

    def test_filter_mixin_same_class(self):
        assert VirtualTableFilterMixin is FilterDirect

    def test_clipboard_mixin_same_class(self):
        assert VirtualTableClipboardMixin is ClipboardDirect

    def test_sort_key_safe_same_function(self):
        assert _sort_key_safe is _sort_key_direct

    def test_module_paths(self):
        assert VirtualTableDataMixin.__module__ == "tiny_gui.ui.display.virtual_table.data.data_mixin"
        assert VirtualTableSortMixin.__module__ == "tiny_gui.ui.display.virtual_table.data.sort_mixin"
        assert VirtualTableFilterMixin.__module__ == "tiny_gui.ui.display.virtual_table.data.filter_mixin"
        assert (
            VirtualTableClipboardMixin.__module__
            == "tiny_gui.ui.display.virtual_table.data.clipboard_mixin"
        )


class TestSortKeySafe:
    """_sort_key_safe 排序安全包装器"""

    def test_none_sorts_last(self):
        """None 应排到最后（返回最大 unicode 字符）"""
        assert _sort_key_safe(None) == "\uffff"

    def test_string_passthrough(self):
        assert _sort_key_safe("hello") == "hello"

    def test_int_zero_padded(self):
        """整数应零填充到 20 位，保证字符串排序与数值排序一致"""
        result = _sort_key_safe(5)
        assert result == "00000000000000000005"
        assert len(result) == 20

    def test_float_zero_padded(self):
        """浮点数也应零填充，保证字符串排序与数值排序一致"""
        result = _sort_key_safe(3.14)
        # zfill(20) 确保长度至少 20，且以零开头
        assert len(result) >= 20
        assert result.endswith("3.14")
        # 验证浮点数排序正确性
        values = [3.14, 1.5, 2.7]
        sorted_values = sorted(values, key=_sort_key_safe)
        assert sorted_values == [1.5, 2.7, 3.14]

    def test_int_sort_consistency(self):
        """通过 _sort_key_safe 排序后，数值顺序应正确"""
        values = [10, 2, 1, 20, 100]
        sorted_values = sorted(values, key=_sort_key_safe)
        assert sorted_values == [1, 2, 10, 20, 100]

    def test_mixed_none_and_values(self):
        """None 应排在所有值之后"""
        values = [3, None, 1, None, 2]
        sorted_values = sorted(values, key=_sort_key_safe)
        assert sorted_values == [1, 2, 3, None, None]

    def test_negative_int_documented_limitation(self):
        """已知限制：_sort_key_safe 对负数的字符串排序不保证数值顺序

        str(-10).zfill(20) = "-0000000000000000010"
        str(-1).zfill(20)  = "-0000000000000000001"
        字符串比较 "-0000000000000000001" < "-0000000000000000010"，导致 -1 < -10（错误）。
        这是原有代码的已知限制，非拆分引入。此测试仅记录该行为。
        """
        result_neg1 = _sort_key_safe(-1)
        result_neg10 = _sort_key_safe(-10)
        # 记录当前行为：负数字符串排序不等于数值排序
        assert result_neg1 < result_neg10  # 字符串序：-1 排在 -10 前（非数值序）


class TestCsvEscape:
    """_csv_escape CSV 转义静态方法"""

    def test_plain_value_no_escape(self):
        assert VirtualTableClipboardMixin._csv_escape("hello") == "hello"

    def test_comma_escaped(self):
        result = VirtualTableClipboardMixin._csv_escape("a,b")
        assert result == '"a,b"'

    def test_double_quote_escaped(self):
        result = VirtualTableClipboardMixin._csv_escape('say "hi"')
        assert result == '"say ""hi"""'

    def test_newline_escaped(self):
        result = VirtualTableClipboardMixin._csv_escape("line1\nline2")
        assert result == '"line1\nline2"'

    def test_empty_string(self):
        assert VirtualTableClipboardMixin._csv_escape("") == ""

    def test_multiple_special_chars(self):
        result = VirtualTableClipboardMixin._csv_escape('a,"b\nc"')
        assert result == '"a,""b\nc"""'


class TestMixinClassStructure:
    """验证 Mixin 类结构"""

    def test_data_mixin_has_methods(self):
        for method in (
            "records",
            "set_records",
            "clear",
            "append_records",
            "insert_record",
            "delete_records",
            "update_record",
            "get_record_by_key",
            "get_select_records",
            "get_select_keys",
            "_set_data",
            "_get_row_key",
            "_get_data_index_by_key",
            "_rebuild_key_index",
            "_invalidate_key_index",
            "_get_row_data",
            "_resolve_row_index",
            "_get_total_row_count",
        ):
            assert hasattr(VirtualTableDataMixin, method), f"missing: {method}"

    def test_sort_mixin_has_methods(self):
        for method in (
            "sort_state",
            "multiple_sort",
            "_invalidate_sort",
            "_apply_sort",
            "_toggle_sort",
        ):
            assert hasattr(VirtualTableSortMixin, method), f"missing: {method}"

    def test_filter_mixin_has_methods(self):
        for method in (
            "set_filter",
            "clear_filter",
            "_apply_filter",
            "get_filtered_count",
        ):
            assert hasattr(VirtualTableFilterMixin, method), f"missing: {method}"

    def test_clipboard_mixin_has_methods(self):
        for method in (
            "_copy_selection",
            "_paste_clipboard",
            "export_csv",
            "_csv_escape",
        ):
            assert hasattr(VirtualTableClipboardMixin, method), f"missing: {method}"
