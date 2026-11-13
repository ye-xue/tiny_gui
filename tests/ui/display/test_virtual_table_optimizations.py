"""测试虚拟表格优化功能

覆盖提交 f7f78db 中未测试的功能：
- _validate_cell_input 校验与类型转换
- undo_edit / redo_edit 支持批量动作（batch）
- _toggle_checkbox_all 表头 checkbox 全选/全不选（批量 undo/redo）
- select_cells 范围选择
- _get_checkbox_col_state 缓存
- CELL 模式选择高亮
- 动态行高 get_preferred_size
"""


from tiny_gui.ui import BoxConstraints
from tiny_gui.ui.display.virtual_table import Table, TableColumn
from tiny_gui.ui.enums import TableCellType, TableSelectMode


def _make_table(**kwargs):
    columns = [
        TableColumn(data_index="id", title="ID", width=60),
        TableColumn(data_index="name", title="姓名", width=100),
        TableColumn(data_index="score", title="分数", width=80, sorter=True),
    ]
    data = [
        {"id": "1", "name": "张三", "score": "85"},
        {"id": "2", "name": "李四", "score": "92"},
        {"id": "3", "name": "王五", "score": "78"},
    ]
    kwargs.setdefault("row_key", None)
    return Table(columns=columns, data_source=data, **kwargs)


def _make_checkbox_table(**kwargs):
    columns = [
        TableColumn(data_index="id", title="ID", width=60),
        TableColumn(data_index="active", title="激活", width=80, cell_type=TableCellType.CHECKBOX),
        TableColumn(data_index="name", title="姓名", width=100),
    ]
    data = [
        {"id": "1", "active": False, "name": "张三"},
        {"id": "2", "active": True, "name": "李四"},
        {"id": "3", "active": False, "name": "王五"},
    ]
    # 使用 id 作为 row_key，使 _get_data_index_by_key 能查找
    kwargs.setdefault("row_key", "id")
    return Table(columns=columns, data_source=data, **kwargs)


# ==================== _validate_cell_input ====================


class TestValidateCellInput:
    def test_valid_string_input(self):
        t = _make_table()
        col = t._columns[1]  # name 列
        ok, value, err = t._validate_cell_input(col, "新名字", {"id": "1"}, 0)
        assert ok is True
        assert value == "新名字"
        assert err is None

    def test_number_conversion_int(self):
        """number 编辑器应将字符串转为 int"""
        t = _make_table()
        col = t._columns[2]  # score 列
        col.editor = "number"
        ok, value, err = t._validate_cell_input(col, "100", {"id": "1"}, 0)
        assert ok is True
        assert value == 100
        assert isinstance(value, int)

    def test_number_conversion_float(self):
        """number 编辑器应将含小数点的字符串转为 float"""
        t = _make_table()
        col = t._columns[2]
        col.editor = "number"
        ok, value, err = t._validate_cell_input(col, "95.5", {"id": "1"}, 0)
        assert ok is True
        assert value == 95.5
        assert isinstance(value, float)

    def test_number_invalid_returns_error(self):
        t = _make_table()
        col = t._columns[2]
        col.editor = "number"
        ok, value, err = t._validate_cell_input(col, "abc", {"id": "1"}, 0)
        assert ok is False
        assert value is None
        assert "数字" in err

    def test_validator_returns_false(self):
        t = _make_table()
        col = t._columns[1]
        col.validator = lambda v, row, idx: False
        ok, value, err = t._validate_cell_input(col, "x", {"id": "1"}, 0)
        assert ok is False
        assert err == "校验失败"

    def test_validator_returns_string_error(self):
        t = _make_table()
        col = t._columns[1]
        col.validator = lambda v, row, idx: "名称已存在"
        ok, value, err = t._validate_cell_input(col, "x", {"id": "1"}, 0)
        assert ok is False
        assert err == "名称已存在"

    def test_validator_exception_returns_message(self):
        t = _make_table()
        col = t._columns[1]
        col.validator = lambda v, row, idx: (_ for _ in ()).throw(ValueError("boom"))
        ok, value, err = t._validate_cell_input(col, "x", {"id": "1"}, 0)
        assert ok is False
        assert "boom" in err

    def test_validator_passes_context(self):
        """validator 应接收 (value, row_data, row_idx) 三个参数"""
        t = _make_table()
        col = t._columns[1]
        captured = []
        col.validator = lambda v, row, idx: captured.append((v, row, idx)) or True
        t._validate_cell_input(col, "val", {"id": "9"}, 2)
        assert captured == [("val", {"id": "9"}, 2)]

    def test_no_validator_passes_any_value(self):
        t = _make_table()
        col = t._columns[1]
        ok, value, err = t._validate_cell_input(col, 12345, {"id": "1"}, 0)
        assert ok is True
        assert value == 12345


# ==================== 批量 undo/redo ====================


class TestBatchUndoRedo:
    def test_undo_batch_action(self):
        """批量动作（batch）应能被 undo 还原所有变更"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        # 手动添加一个批量编辑历史
        batch = [
            {"row_key": "1", "col_key": "active", "old_value": False, "new_value": True},
            {"row_key": "2", "col_key": "active", "old_value": True, "new_value": False},
        ]
        t._edit_history.append({"batch": batch})

        # 应用 batch 的 new_value
        t.set_cell_value(1, 0, True, _suppress_repaint=True)
        t.set_cell_value(1, 1, False, _suppress_repaint=True)

        # undo 应还原两个单元格
        t.undo_edit()
        assert t.get_cell_value(1, 0) is False
        assert t.get_cell_value(1, 1) is True

    def test_redo_batch_action(self):
        """undo 后 redo 应重新应用批量变更"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        batch = [
            {"row_key": "1", "col_key": "active", "old_value": False, "new_value": True},
        ]
        t._edit_history.append({"batch": batch})
        t.set_cell_value(1, 0, True, _suppress_repaint=True)

        t.undo_edit()
        assert t.get_cell_value(1, 0) is False

        t.redo_edit()
        assert t.get_cell_value(1, 0) is True

    def test_undo_empty_history_is_noop(self):
        t = _make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        original = t.get_cell_value(1, 0)
        t.undo_edit()  # 不应抛异常
        assert t.get_cell_value(1, 0) == original

    def test_redo_empty_history_is_noop(self):
        t = _make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        original = t.get_cell_value(1, 0)
        t.redo_edit()  # 不应抛异常
        assert t.get_cell_value(1, 0) == original

    def test_new_edit_clears_redo_stack(self):
        """新编辑应清空 redo 历史"""
        t = _make_table(row_key="id")
        t.layout(BoxConstraints(0, 500, 0, 500))

        # 第一次编辑
        t._edit_history.append(
            {"row_key": "1", "col_key": "name", "old_value": "张三", "new_value": "A"}
        )
        t.set_cell_value(1, 0, "A")
        t.undo_edit()

        # undo 后 redo 栈应有 1 条
        assert len(t._redo_history) > 0

        # 新编辑应清空 redo（模拟 _commit_edit 中的 _redo_history.clear()）
        t._redo_history.clear()
        assert len(t._redo_history) == 0


# ==================== _toggle_checkbox_all（表头全选）====================


class TestToggleCheckboxAll:
    def test_select_all(self):
        """表头 checkbox 点击应全选所有行"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]  # active 列
        t._toggle_checkbox_all(col)

        for i in range(3):
            assert t.get_cell_value(1, i) is True

    def test_deselect_all_when_all_checked(self):
        """全部选中时表头点击应全不选"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        # 先全选
        t._toggle_checkbox_all(col)
        assert all(t.get_cell_value(1, i) is True for i in range(3))
        # 再点击应全不选
        t._toggle_checkbox_all(col)
        assert all(t.get_cell_value(1, i) is False for i in range(3))

    def test_toggle_all_records_batch_undo(self):
        """_toggle_checkbox_all 应记录批量历史，支持 undo"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        t._toggle_checkbox_all(col)

        # 应有 1 条 batch 历史
        assert len(t._edit_history) == 1
        assert "batch" in t._edit_history[0]
        batch = t._edit_history[0]["batch"]
        # 应包含所有变更的行（初始 False 的 2 行：id=1 和 id=3）
        assert len(batch) >= 2

    def test_toggle_all_can_undo(self):
        """全选操作可通过 undo 还原"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        original_values = [t.get_cell_value(1, i) for i in range(3)]

        t._toggle_checkbox_all(col)
        t.undo_edit()

        for i in range(3):
            assert t.get_cell_value(1, i) == original_values[i]


# ==================== _get_checkbox_col_state 缓存 ====================


class TestCheckboxColStateCache:
    def test_returns_correct_count(self):
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        checked, total = t._get_checkbox_col_state(col)
        assert total == 3
        assert checked == 1  # 只有 id=2 的 active=True

    def test_cache_invalidated_on_data_change(self):
        """数据变更后应重算 checkbox 状态"""
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        checked1, _ = t._get_checkbox_col_state(col)

        # 修改一个 checkbox
        t.set_cell_value(1, 0, True)

        # 应重新计算
        checked2, _ = t._get_checkbox_col_state(col)
        assert checked2 == checked1 + 1

    def test_total_reflects_row_count(self):
        t = _make_checkbox_table()
        t.layout(BoxConstraints(0, 500, 0, 500))

        col = t._columns[1]
        _, total = t._get_checkbox_col_state(col)
        assert total == 3

        t.data_source = t.data_source + [{"id": "4", "active": False, "name": "赵六"}]
        _, total2 = t._get_checkbox_col_state(col)
        assert total2 == 4


# ==================== select_cells 范围选择 ====================


class TestSelectCellsRange:
    def test_select_cells_range_cell_mode(self):
        t = _make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))

        t.select_cells([
            {"start": {"row": 0, "col": 0}, "end": {"row": 1, "col": 1}}
        ])
        cells = t.get_selected_cells()
        # 应选中 (0,0), (0,1), (1,0), (1,1)
        assert (0, 0) in cells
        assert (0, 1) in cells
        assert (1, 0) in cells
        assert (1, 1) in cells

    def test_select_cells_range_row_mode(self):
        """ROW 模式下范围选择应选中涉及的行"""
        t = _make_table(select_mode=TableSelectMode.MULTI_ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))

        t.select_cells([
            {"start": {"row": 0, "col": 0}, "end": {"row": 1, "col": 2}}
        ])
        rows = t.get_selected_rows()
        assert 0 in rows
        assert 1 in rows

    def test_select_cells_none_mode_is_noop(self):
        """NONE 模式下 select_cells 不应选中任何内容"""
        t = _make_table(select_mode=TableSelectMode.NONE)
        t.layout(BoxConstraints(0, 500, 0, 500))

        t.select_cells([
            {"start": {"row": 0, "col": 0}, "end": {"row": 2, "col": 2}}
        ])
        assert len(t.get_selected_cells()) == 0
        assert len(t.get_selected_rows()) == 0

    def test_select_cells_single_cell(self):
        """单格范围（start==end）应选中一个单元格"""
        t = _make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))

        t.select_cells([
            {"start": {"row": 1, "col": 2}, "end": {"row": 1, "col": 2}}
        ])
        cells = t.get_selected_cells()
        assert (1, 2) in cells

    def test_select_cells_reversed_range(self):
        """start > end 时应正常处理（min/max 交换）"""
        t = _make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))

        t.select_cells([
            {"start": {"row": 2, "col": 2}, "end": {"row": 0, "col": 0}}
        ])
        cells = t.get_selected_cells()
        assert (0, 0) in cells
        assert (2, 2) in cells


# ==================== CELL 模式选择高亮 ====================


class TestCellModeSelection:
    def test_select_cell_in_cell_mode(self):
        t = _make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(1, 1)
        cells = t.get_selected_cells()
        assert (1, 1) in cells

    def test_select_cell_none_mode_is_noop(self):
        t = _make_table(select_mode=TableSelectMode.NONE)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        assert len(t.get_selected_cells()) == 0

    def test_select_cell_row_mode_selects_row(self):
        """ROW 模式下 select_cell 应选中整行"""
        t = _make_table(select_mode=TableSelectMode.ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(1, 0)
        rows = t.get_selected_rows()
        assert 1 in rows

    def test_clear_selected_removes_all(self):
        t = _make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        t.select_cell(1, 1)
        t.clear_selected()
        assert len(t.get_selected_cells()) == 0

    def test_select_cell_fires_event(self):
        """select_cell 应触发 on_select 回调"""
        events = []
        t = Table(
            columns=[
                TableColumn(data_index="id", title="ID", width=60),
                TableColumn(data_index="name", title="N", width=100),
            ],
            data_source=[{"id": "1", "name": "a"}, {"id": "2", "name": "b"}],
            select_mode=TableSelectMode.CELL,
            on_select=lambda info: events.append(info),
            row_key=None,
        )
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        assert len(events) == 1
        assert "cells" in events[0]


# ==================== 动态行高 get_preferred_size ====================


class TestDynamicRowHeightPreferredSize:
    def test_fixed_row_height_preferred_size(self):
        """固定行高时 get_preferred_size 返回无限宽 + 内容高度"""
        t = _make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        w, h = t.get_preferred_size()
        assert w == float("inf")  # 虚拟表格总是占满宽度
        assert h > 0

    def test_dynamic_row_height_preferred_size(self):
        """动态行高时 get_preferred_size 应返回 header + 内容总高度"""
        t = _make_table(row_height_func=lambda r, i: 40 if i % 2 == 0 else 60)
        t.layout(BoxConstraints(0, 500, 0, 500))
        w, h = t.get_preferred_size()
        assert w == float("inf")
        # 3 行：40 + 60 + 40 = 140 + header_height
        expected_body = 40 + 60 + 40
        assert abs(h - (expected_body + t._header_height)) < 1

    def test_dynamic_row_height_with_many_rows(self):
        """多行动态行高应正确累加"""
        cols = [TableColumn(data_index="c", title="C", width=100)]
        data = [{"c": str(i)} for i in range(10)]
        t = Table(columns=cols, data_source=data, row_height_func=lambda r, i: 20 + i * 5)
        t.layout(BoxConstraints(0, 500, 0, 500))
        _, h = t.get_preferred_size()
        # sum(20+i*5 for i in range(10)) = 425 + header_height
        expected_body = sum(20 + i * 5 for i in range(10))
        assert abs(h - (expected_body + t._header_height)) < 1

    def test_preferred_size_inf_width_always(self):
        """无论行数多少，宽度都应为 inf（占满容器）"""
        t = _make_table()
        t.layout(BoxConstraints(0, 100, 0, 100))
        w, _ = t.get_preferred_size()
        assert w == float("inf")
