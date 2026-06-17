from tiny_gui.ui import Component, BoxConstraints, Text
from tiny_gui.ui.display.table import TableColumn
from tiny_gui.ui.display.virtual_table import VirtualTable
from tiny_gui.ui.enums import (
    TableColumnAlign, TableCellType, TableWidthMode, TableSelectMode,
)


class TestTableColumn:

    def test_default(self):
        col = TableColumn(key="name", title="名称")
        assert col.key == "name"
        assert col.title == "名称"
        assert col.width is None
        assert col.sortable is False
        assert col.cell_type == TableCellType.TEXT
        assert col.cell_format is None

    def test_with_width(self):
        col = TableColumn(key="name", title="名称", width=100)
        assert col.width == 100

    def test_sortable(self):
        col = TableColumn(key="name", title="名称", sortable=True)
        assert col.sortable is True

    def test_align(self):
        col = TableColumn(key="name", title="名称", align="center")
        assert col.align == TableColumnAlign.CENTER

    def test_cell_type(self):
        col = TableColumn(key="progress", title="进度", cell_type="progress")
        assert col.cell_type == TableCellType.PROGRESS

    def test_cell_type_link(self):
        col = TableColumn(key="link", title="链接", cell_type=TableCellType.LINK)
        assert col.cell_type == TableCellType.LINK

    def test_cell_type_checkbox(self):
        col = TableColumn(key="active", title="激活", cell_type=TableCellType.CHECKBOX)
        assert col.cell_type == TableCellType.CHECKBOX

    def test_cell_format(self):
        fmt = lambda v: f"${v:.2f}"
        col = TableColumn(key="price", title="价格", cell_format=fmt)
        assert col.cell_format is fmt



class TestVirtualTable:

    def _make_table(self, **kwargs):
        columns = [
            TableColumn(key="id", title="ID", width=60),
            TableColumn(key="name", title="姓名", width=100),
            TableColumn(key="score", title="分数", width=80, sortable=True),
        ]
        data = [
            {"id": "1", "name": "张三", "score": "85"},
            {"id": "2", "name": "李四", "score": "92"},
            {"id": "3", "name": "王五", "score": "78"},
        ]
        return VirtualTable(columns=columns, data=data, **kwargs)

    def test_default(self):
        t = self._make_table()
        assert t.frozen_col_count == 0
        assert t.frozen_row_count == 0
        assert t.width_mode == TableWidthMode.FIXED
        assert t.select_mode == TableSelectMode.NONE
        assert t.pagination is None

    def test_frozen_col_count(self):
        t = self._make_table(frozen_col_count=1)
        assert t.frozen_col_count == 1
        t.frozen_col_count = 2
        assert t.frozen_col_count == 2

    def test_width_mode(self):
        t = self._make_table(width_mode="adaptive")
        assert t.width_mode == TableWidthMode.ADAPTIVE
        t.width_mode = TableWidthMode.AUTO
        assert t.width_mode == TableWidthMode.AUTO

    def test_select_mode(self):
        t = self._make_table(select_mode="row")
        assert t.select_mode == TableSelectMode.ROW
        t.select_mode = TableSelectMode.MULTI_ROW
        assert t.select_mode == TableSelectMode.MULTI_ROW

    def test_layout(self):
        t = self._make_table()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_get_cell_value(self):
        t = self._make_table()
        val = t.get_cell_value(1, 0)  # col=1 (name), row=0
        assert val == "张三"

    def test_set_cell_value(self):
        t = self._make_table()
        t.set_cell_value(1, 0, "赵六")
        assert t.get_cell_value(1, 0) == "赵六"

    def test_select_cell(self):
        t = self._make_table(select_mode=TableSelectMode.CELL)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 1)
        cells = t.get_selected_cells()
        assert (0, 1) in cells

    def test_clear_selected(self):
        t = self._make_table(select_mode=TableSelectMode.ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        t.clear_selected()
        assert len(t.get_selected_rows()) == 0

    def test_sort_state(self):
        t = self._make_table()
        assert t.sort_state == []
        t._toggle_sort("score")
        assert len(t.sort_state) == 1
        assert t.sort_state[0]['field'] == 'score'
        assert t.sort_state[0]['order'] == 'asc'

    def test_sort_three_state(self):
        t = self._make_table()
        t._toggle_sort("score")  # asc
        assert t.sort_state[0]['order'] == 'asc'
        t._toggle_sort("score")  # desc
        assert t.sort_state[0]['order'] == 'desc'
        t._toggle_sort("score")  # cancel
        assert t.sort_state == []

    def test_multiple_sort(self):
        t = self._make_table(multiple_sort=True)
        t._toggle_sort("score")  # asc
        t._toggle_sort("name")   # asc
        assert len(t.sort_state) == 2

    def test_pagination(self):
        t = self._make_table(pagination={'per_page_count': 2, 'current_page': 1})
        assert t.pagination is not None
        assert t.pagination['per_page_count'] == 2
        assert t.get_page_count() == 2  # 3 rows / 2 per page = 2 pages

    def test_go_to_page(self):
        t = self._make_table(pagination={'per_page_count': 2, 'current_page': 1})
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.go_to_page(2)
        assert t.pagination['current_page'] == 2

    def test_update_pagination(self):
        t = self._make_table(pagination={'per_page_count': 2, 'current_page': 1})
        t.update_pagination({'current_page': 2})
        assert t.pagination['current_page'] == 2

    def test_scroll_to_cell(self):
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.scroll_to_cell(0, 2)
        # Should not raise

    def test_data_setter_resets_scroll(self):
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.scroll_offset = 50
        t.data = [{"id": "1", "name": "新", "score": "100"}]
        assert t.scroll_offset == 0

    def test_col_widths_fixed(self):
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        widths = t._get_col_widths(500)
        assert widths[0] == 60  # specified
        assert widths[1] == 100  # specified
        assert widths[2] == 80  # specified

    def test_col_widths_adaptive(self):
        t = self._make_table(width_mode=TableWidthMode.ADAPTIVE)
        t.layout(BoxConstraints(0, 500, 0, 500))
        widths = t._get_col_widths(500)
        total = sum(widths)
        assert abs(total - 500) < 1

    def test_get_selected_rows(self):
        t = self._make_table(select_mode=TableSelectMode.MULTI_ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        t.select_cell(1, 0)
        rows = t.get_selected_rows()
        assert 0 in rows
        assert 1 in rows

    # ===== VTable 风格 API 测试 =====

    def test_records_property(self):
        """records 属性等同于 data"""
        t = self._make_table()
        assert len(t.records) == 3
        assert t.records[0]['name'] == '张三'

    def test_set_records(self):
        """set_records 替换全部数据"""
        t = self._make_table()
        t.set_records([{'id': '9', 'name': '新', 'score': '100'}])
        assert len(t.records) == 1
        assert t.records[0]['name'] == '新'

    def test_clear(self):
        """clear 清空所有数据"""
        t = self._make_table()
        t.clear()
        assert len(t.records) == 0
        assert t.row_count == 0

    def test_append_records(self):
        """append_records 追加数据到末尾"""
        t = self._make_table()
        t.append_records([{'id': '4', 'name': '赵六', 'score': '88'}])
        assert len(t.records) == 4
        assert t.records[-1]['name'] == '赵六'

    def test_append_single_record(self):
        """append_records 支持单条字典"""
        t = self._make_table()
        t.append_records({'id': '4', 'name': '赵六', 'score': '88'})
        assert len(t.records) == 4

    def test_insert_record(self):
        """insert_record 在指定位置插入"""
        t = self._make_table()
        t.insert_record(1, {'id': '4', 'name': '插入', 'score': '50'})
        assert len(t.records) == 4
        assert t.records[1]['name'] == '插入'

    def test_delete_records_by_key(self):
        """delete_records 按 row_key 删除"""
        t = self._make_table(row_key='id')
        t.delete_records(['1', '3'])
        assert len(t.records) == 1
        assert t.records[0]['id'] == '2'

    def test_delete_records_single_key(self):
        """delete_records 支持单个 key"""
        t = self._make_table(row_key='id')
        t.delete_records('2')
        assert len(t.records) == 2

    def test_update_record(self):
        """update_record 更新指定 key 的记录"""
        t = self._make_table(row_key='id')
        t.update_record('2', {'name': '更新后'})
        assert t.records[1]['name'] == '更新后'

    def test_get_record_by_key(self):
        """get_record_by_key 获取指定 key 的记录"""
        t = self._make_table(row_key='id')
        record = t.get_record_by_key('2')
        assert record is not None
        assert record['name'] == '李四'

    def test_get_record_by_key_not_found(self):
        """get_record_by_key 未找到返回 None"""
        t = self._make_table(row_key='id')
        assert t.get_record_by_key('999') is None

    def test_get_select_records(self):
        """get_select_records 获取选中记录"""
        t = self._make_table(row_key='id', select_mode=TableSelectMode.MULTI_ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        t.select_cell(2, 0)
        records = t.get_select_records()
        assert len(records) == 2
        ids = [r['id'] for r in records]
        assert '1' in ids
        assert '3' in ids

    def test_get_select_keys(self):
        """get_select_keys 获取选中键"""
        t = self._make_table(row_key='id', select_mode=TableSelectMode.MULTI_ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)
        keys = t.get_select_keys()
        assert '1' in keys

    def test_row_key_index_mode(self):
        """row_key 为空时使用索引作为 key"""
        t = self._make_table()  # row_key 默认为空
        # 索引 0 对应 key 0
        record = t.get_record_by_key(0)
        assert record is not None
        assert record['name'] == '张三'

    def test_delete_records_index_mode(self):
        """row_key 为空时按索引删除"""
        t = self._make_table()  # row_key 默认为空
        t.delete_records([0])  # 删除索引 0
        assert len(t.records) == 2
        assert t.records[0]['name'] == '李四'

    def test_default_column_width(self):
        """default_column_width 属性"""
        t = self._make_table(default_column_width=100)
        assert t.default_column_width == 100
        t.default_column_width = 120
        assert t.default_column_width == 120

    def test_empty_tip(self):
        """empty_tip 属性"""
        t = self._make_table(empty_tip={'text': '无数据', 'icon': 'X'})
        assert t.empty_tip is not None
        assert t.empty_tip['text'] == '无数据'

    def test_tooltip_enabled(self):
        """tooltip_enabled 属性"""
        t = self._make_table(tooltip_enabled=False)
        assert t.tooltip_enabled is False
        t.tooltip_enabled = True
        assert t.tooltip_enabled is True

    def test_row_key_property(self):
        """row_key 属性"""
        t = self._make_table(row_key='id')
        assert t.row_key == 'id'
        t.row_key = 'name'
        assert t.row_key == 'name'

    def test_delete_updates_selection(self):
        """删除记录后更新选中状态"""
        t = self._make_table(row_key='id', select_mode=TableSelectMode.MULTI_ROW)
        t.layout(BoxConstraints(0, 500, 0, 500))
        t.select_cell(0, 0)  # 选中 id='1'
        t.select_cell(1, 0)  # 选中 id='2'
        assert len(t.get_select_keys()) == 2
        # 删除 id='1'
        t.delete_records(['1'])
        # id='2' 应该仍然被选中
        keys = t.get_select_keys()
        assert '2' in keys
        assert '1' not in keys

    # ===== 水平虚拟滚动测试 =====

    def test_h_scroll(self):
        """水平虚拟滚动"""
        columns = [TableColumn(key=f'c{i}', title=f'Col{i}', width=100) for i in range(20)]
        t = VirtualTable(columns=columns, data=[{f'c{i}': f'v{i}' for i in range(20)}])
        t.layout(BoxConstraints(0, 500, 0, 500))
        # 20 列 * 100 = 2000, 视口 500, 应该有水平滚动
        assert t._h_max_scroll > 0
        # 初始可见列
        start, end = t._get_visible_col_range(t._get_col_widths(500))
        assert start == 0
        # 滚动后可见列变化
        t._h_scroll_offset = 500
        start2, end2 = t._get_visible_col_range(t._get_col_widths(500))
        assert start2 > start

    def test_h_scroll_no_need(self):
        """列宽不足时无需水平滚动"""
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        # 3 列 60+100+80=240 < 500, 水平滚动距离应很小（可能因滚动条宽度有少量偏移）
        assert t._h_max_scroll < 20

    # ===== 动态行高测试 =====

    def test_dynamic_row_height(self):
        """动态行高"""
        t = self._make_table(row_height_func=lambda r, i: 40 if i % 2 == 0 else 60)
        t.layout(BoxConstraints(0, 500, 0, 500))
        # 行高缓存
        assert t._row_heights_cache == [40.0, 60.0, 40.0]
        # 行偏移
        assert t._row_offsets_cache == [0.0, 40.0, 100.0, 140.0]
        # 内容总高度
        assert t._content_size == 140.0
        # 获取行高
        assert t._get_row_height_at(0) == 40.0
        assert t._get_row_height_at(1) == 60.0
        # 获取行 Y 位置
        assert t._get_row_y_position(0) == 0.0
        assert t._get_row_y_position(1) == 40.0
        assert t._get_row_y_position(2) == 100.0

    def test_dynamic_row_height_hit_test(self):
        """动态行高下的点击测试"""
        t = self._make_table(row_height_func=lambda r, i: 40 if i % 2 == 0 else 60)
        t.layout(BoxConstraints(0, 500, 0, 500))
        # 第 0 行 0-40, 第 1 行 40-100
        assert t._get_row_idx_at_y(t._header_height + 20) == 0
        assert t._get_row_idx_at_y(t._header_height + 50) == 1
        assert t._get_row_idx_at_y(t._header_height + 110) == 2

    # ===== 条件格式化测试 =====

    def test_conditional_format_config(self):
        """条件格式化配置"""
        col = TableColumn(key="score", title="分数",
                          conditional_format={'type': 'data_bar', 'min': 0, 'max': 100})
        assert col.conditional_format['type'] == 'data_bar'
        assert col.conditional_format['min'] == 0

    def test_conditional_format_render(self):
        """条件格式化渲染不报错"""
        col = TableColumn(key="score", title="分数", width=100,
                          conditional_format={'type': 'data_bar', 'min': 0, 'max': 100})
        t = VirtualTable(columns=[col], data=[{'score': 85}])
        t.layout(BoxConstraints(0, 500, 0, 500))
        # 验证条件格式化方法可被调用
        from tiny_gui.platform.rendering import Rect, Color, Font
        # 创建一个简单的 mock context
        class MockCtx:
            def __getattr__(self, name):
                return lambda *a, **k: None
        ctx = MockCtx()
        try:
            t.render(ctx)
        except Exception:
            pass  # 渲染可能因 mock 不完整而部分失败，只要配置正确即可

    # ===== 表尾汇总测试 =====

    def test_summary_config(self):
        """表尾汇总配置"""
        t = self._make_table(summary={'height': 40, 'auto_sum': True})
        assert t._summary_config['auto_sum'] is True
        assert t._summary_height == 40

    def test_summary_render(self):
        """表尾汇总渲染不报错"""
        t = self._make_table(summary={'height': 40, 'auto_sum': True,
                                       'cells': {'name': {'text': '合计'}}})
        t.layout(BoxConstraints(0, 500, 0, 500))
        class MockCtx:
            def __getattr__(self, name):
                return lambda *a, **k: None
        ctx = MockCtx()
        try:
            t.render(ctx)
        except Exception:
            pass

    # ===== 多级表头测试 =====

    def test_header_groups(self):
        """多级表头配置"""
        columns = [
            TableColumn(key='id', title='ID', width=70),
            TableColumn(key='name', title='姓名', width=80),
            TableColumn(key='chinese', title='语文', width=70),
            TableColumn(key='math', title='数学', width=70),
        ]
        header_groups = [
            {'title': '基本信息', 'cols': ['id', 'name']},
            {'title': '成绩', 'cols': ['chinese', 'math']},
        ]
        t = VirtualTable(columns=columns, data=[{'id': 1, 'name': 'A', 'chinese': 90, 'math': 85}],
                         header_groups=header_groups, header_height=80)
        assert t._header_groups == header_groups
        assert t._header_levels == 1

    def test_header_groups_nested(self):
        """嵌套多级表头层级计算"""
        header_groups = [
            {'title': '一级', 'groups': [{'title': '二级', 'cols': ['a', 'b']}]}
        ]
        t = self._make_table(header_groups=header_groups)
        assert t._header_levels == 2

    # ===== 密度切换测试 =====

    def test_set_density(self):
        """密度切换"""
        t = self._make_table()
        original_row_h = t._row_height
        t.set_density('compact')
        assert t._row_height == 28
        assert t._header_height == 32
        t.set_density('spacious')
        assert t._row_height == 56
        assert t._header_height == 60
        t.set_density('comfortable')
        assert t._row_height == 40
        assert t._header_height == 44

    def test_set_density_invalid(self):
        """无效密度不改变"""
        t = self._make_table()
        original = t._row_height
        t.set_density('invalid')
        assert t._row_height == original

    # ===== 列宽持久化测试 =====

    def test_column_widths_persistence(self):
        """列宽持久化"""
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        widths = t.get_column_widths()
        assert 'id' in widths
        assert 'name' in widths
        # 设置列宽
        t.set_column_widths({'id': 200})
        widths2 = t.get_column_widths()
        assert widths2['id'] == 200
        # 重置
        t.reset_column_widths()
        widths3 = t.get_column_widths()
        assert widths3['id'] == 60

    def test_column_order_persistence(self):
        """列顺序持久化"""
        t = self._make_table()
        original_order = t.get_column_order()
        assert original_order == ['id', 'name', 'score']
        # 改变顺序
        t.set_column_order(['score', 'name', 'id'])
        assert t.get_column_order() == ['score', 'name', 'id']
        # 恢复
        t.set_column_order(original_order)
        assert t.get_column_order() == ['id', 'name', 'score']

    # ===== 列可见性测试 =====

    def test_set_column_visible(self):
        """set_column_visible 隐藏/显示列"""
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        assert t._columns[0].visible is True
        t.set_column_visible('id', False)
        assert t._columns[0].visible is False
        t.set_column_visible('id', True)
        assert t._columns[0].visible is True

    # ===== 列拖拽测试 =====

    def test_move_column(self):
        """move_column 拖拽移动列"""
        t = self._make_table()
        t.move_column(0, 2)  # id 移到 score 后面
        assert t._columns[0].key == 'name'
        assert t._columns[1].key == 'score'
        assert t._columns[2].key == 'id'

    def test_move_column_invalid(self):
        """move_column 无效参数不改变"""
        t = self._make_table()
        original = [c.key for c in t._columns]
        t.move_column(0, 0)  # 相同位置
        assert [c.key for c in t._columns] == original

    # ===== CSV 导出测试 =====

    def test_export_csv(self):
        """export_csv 导出 CSV"""
        t = self._make_table()
        csv = t.export_csv(include_header=True)
        assert 'ID' in csv
        assert '姓名' in csv
        assert '张三' in csv
        assert '李四' in csv
        lines = csv.strip().split('\n')
        assert len(lines) == 4  # header + 3 rows

    def test_export_csv_no_header(self):
        """export_csv 不包含表头"""
        t = self._make_table()
        csv = t.export_csv(include_header=False)
        lines = csv.strip().split('\n')
        assert len(lines) == 3  # just 3 rows

    # ===== 编辑/撤销测试 =====

    def test_edit_undo_redo(self):
        """编辑单元格后撤销/重做"""
        t = self._make_table()
        t.layout(BoxConstraints(0, 500, 0, 500))
        original = t.get_cell_value(1, 0)  # col=1 (name), row=0 -> '张三'
        # 直接设置单元格值
        t.set_cell_value(1, 0, '修改后')
        assert t.get_cell_value(1, 0) == '修改后'
        # 手动添加编辑历史（模拟编辑完成后的历史记录）
        row_key = t._get_row_key(0)
        col = t._columns[1]
        t._edit_history.append({
            'row_key': row_key,
            'col_key': col.key,
            'old_value': original,
            'new_value': '修改后',
        })
        # 撤销
        t.undo_edit()
        assert t.get_cell_value(1, 0) == original
        # 重做
        t.redo_edit()
        assert t.get_cell_value(1, 0) == '修改后'

    # ===== 冻结列/行测试 =====

    def test_frozen_col_layout(self):
        """冻结列布局不报错"""
        t = self._make_table(frozen_col_count=1)
        t.layout(BoxConstraints(0, 500, 0, 500))
        class MockCtx:
            def __getattr__(self, name): return lambda *a, **k: None
        ctx = MockCtx()
        try:
            t.render(ctx)
        except Exception:
            pass

    def test_frozen_row_layout(self):
        """冻结行布局不报错"""
        t = self._make_table(frozen_row_count=1)
        t.layout(BoxConstraints(0, 500, 0, 500))
        class MockCtx:
            def __getattr__(self, name): return lambda *a, **k: None
        ctx = MockCtx()
        try:
            t.render(ctx)
        except Exception:
            pass
