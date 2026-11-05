"""VirtualTable 组合场景回归测试基线（TODO VT0–VT18）

本文件固化 VirtualTable 只读代码审查中发现的缺陷，覆盖审查时单功能测试
触及不到的组合场景：筛选×排序、真实事件分发、冻结列×水平滚动、可见列区间、
带 summary 的 layout、动态行高×编辑、AUTO 列宽×编辑、Enter 提交事件链。

约定：每个 VT0-x 用例对应 TODO.md 中的一组复现；后续 VT1–VT18 的专项回归
追加在文件末尾对应小节，全部用例最终保持常绿。
"""

from tiny_gui.core.events import EventType, KeyEvent, MouseEvent, MouseInputEvent
from tiny_gui.ui import BoxConstraints
from tiny_gui.ui.display.virtual_table import TableColumn, VirtualTable
from tiny_gui.ui.enums import ScrollbarMode, TableColumnWidthMode, TableSelectMode


def _cols(n, width=100, **kwargs):
    return [TableColumn(key=f"c{i}", title=f"c{i}", width=width, **kwargs) for i in range(n)]


def _rows(n, n_cols=1, value="x"):
    return [{f"c{i}": value for i in range(n_cols)} for _ in range(n)]


# ==================== VT0 · 8 组缺陷复现 ====================


class TestVT0Regressions:
    def test_vt0_1_filter_with_sort_uses_single_mapping(self):
        """VT1：降序 + 筛选后显示行仍应是通过筛选的记录"""
        cols = [TableColumn(key="n", title="n", width=100)]
        t = VirtualTable(columns=cols, records=[{"n": c} for c in "ABCD"])
        t._toggle_sort("n")  # asc
        t._toggle_sort("n")  # desc -> [3, 2, 1, 0]
        assert t._sorted_indices == [3, 2, 1, 0]

        t.set_filter("n", "B")
        assert t._get_total_row_count() == 1, f"实际行数={t._get_total_row_count()}"
        got = t._get_row_data(0)
        assert got == {"n": "B"}, f"显示行 0 实际={got}，期望 {{'n': 'B'}}"

    def test_vt0_2_wheel_event_registered_once(self):
        """VT3：真实事件分发下一次滚轮只走一格（40）"""
        t = VirtualTable(columns=_cols(3), records=_rows(100, 3), scrollbar_mode=ScrollbarMode.NEVER)
        t.layout(BoxConstraints.tight(500, 300))
        assert t.max_scroll > 40
        evt = MouseInputEvent(EventType.MOUSE_WHEEL, MouseEvent(x=200, y=150, wheel_delta=-120))
        t.handle_event(evt)
        cb_count = len(t._event_callbacks.get(EventType.MOUSE_WHEEL, []))
        assert cb_count == 1, f"MOUSE_WHEEL 回调数={cb_count}，期望 1"
        assert t.scroll_offset == 40, f"实际 scroll_offset={t.scroll_offset}，期望 40"

    def test_vt0_3_frozen_col_hit_after_horizontal_scroll(self):
        """VT5：水平滚动后点击冻结列区域应命中冻结列"""
        t = VirtualTable(columns=_cols(20), records=_rows(10, 20), frozen_col_count=1)
        t.layout(BoxConstraints.tight(500, 300))
        t._h_max_scroll = 1500
        t._h_scroll_offset = 60
        assert t._get_col_at(50) == 0, f"实际命中列={t._get_col_at(50)}，期望 0"

    def test_vt0_4_visible_col_range_uses_absolute_baseline(self):
        """VT6：水平偏移 500 时可见列区间应约为 (3, 11)（含 overscan=2）"""
        t = VirtualTable(
            columns=_cols(20), records=_rows(10, 20), overscan_count=2, scrollbar_mode=ScrollbarMode.NEVER
        )
        t.layout(BoxConstraints.tight(500, 300))
        t._h_max_scroll = 1500
        t._h_scroll_offset = 500
        widths = t._get_col_widths(500 - t._v_scrollbar_width)
        start, end = t._get_visible_col_range(widths)
        assert (start, end) == (3, 11), f"实际可见列区间={(start, end)}，期望 (3, 11)"

    def test_vt0_5_summary_height_counts_in_preferred_size(self):
        """VT7：带汇总行时不应凭空产生垂直滚动，3 行应全部可见"""
        t = VirtualTable(
            columns=_cols(1),
            records=_rows(3),
            summary={"height": 40, "cells": {}},
            scrollbar_mode=ScrollbarMode.NEVER,
        )
        t.layout(BoxConstraints.loose(500, 600))
        assert t.height == 204, f"实际 height={t.height}，期望 204（44+120+40）"
        assert t.max_scroll == 0, f"实际 max_scroll={t.max_scroll}，期望 0"
        assert t._get_visible_row_range() == (0, 2), f"实际可见行={t._get_visible_row_range()}"

    def test_vt0_6_dynamic_row_height_invalidated_by_edit(self):
        """VT8：依赖单元格内容的动态行高在写入后应重算"""
        t = VirtualTable(
            columns=_cols(1),
            records=[{"c0": "x"}],
            row_height_func=lambda r, i: 40.0 if r["c0"] == "x" else 100.0,
        )
        assert t._get_row_height_at(0) == 40.0
        t.set_cell_value(0, 0, "LONG")
        got = t._get_row_height_at(0)
        assert got == 100.0, f"编辑后行高={got}，期望 100.0"

    def test_vt0_7_auto_col_width_invalidated_by_edit(self):
        """VT9：AUTO 列内容变长后内容宽应重新估算"""
        col = TableColumn(key="c0", title="c0", width_mode=TableColumnWidthMode.AUTO)
        t = VirtualTable(columns=[col], records=[{"c0": "x"} for _ in range(5)])
        before = t._estimate_content_width(col)
        assert before == 60, f"初始内容宽={before}，期望 60"
        t.set_cell_value(0, 0, "A" * 200)
        after = t._estimate_content_width(col)
        assert after > before, f"编辑后内容宽={after}，编辑前={before}，期望增大"

    def test_vt0_8_enter_submit_does_not_reopen_editor(self):
        """VT4：编辑器 on_submit 后同一 KEY_DOWN 冒泡不应重开编辑器"""
        col = TableColumn(key="c0", title="c0", width=100, editable=True)
        t = VirtualTable(columns=[col], records=[{"c0": "x"}])
        t.layout(BoxConstraints.tight(300, 200))
        t._focused_cell = (0, 0)
        t._start_editing(0, 0)
        editor = t._editor_component
        t._commit_edit()
        assert t._editing_cell is None

        class _EnterBubble:
            key = KeyEvent(13)
            target = editor

            def stop_propagation(self):
                pass

        t._handle_key_down(_EnterBubble())
        assert t._editing_cell is None, f"Enter 冒泡后编辑器重开于 {t._editing_cell}"


# ==================== VT1 · 筛选 + 排序单一映射链 ====================


class TestVT1SingleMapping:
    def _table(self, **kwargs):
        cols = [
            TableColumn(key="id", title="id", width=60),
            TableColumn(key="n", title="n", width=100, sortable=True),
            TableColumn(key="v", title="v", width=80, sortable=True, filter_func=lambda val, f: val >= f),
        ]
        data = [
            {"id": 1, "n": "A", "v": 3},
            {"id": 2, "n": "B", "v": 1},
            {"id": 3, "n": "C", "v": 2},
            {"id": 4, "n": "D", "v": 4},
        ]
        return VirtualTable(columns=cols, records=data, row_key="id", **kwargs)

    @staticmethod
    def _names(t):
        return [t._get_row_data(i)["n"] for i in range(t._get_total_row_count())]

    def test_filter_then_sort_and_clear_keep_same_mapping(self):
        """筛选 → 排序 → 清除筛选，显示行始终是筛选结果按排序顺序排列"""
        t = self._table()
        t.set_filter("v", 2)
        assert self._names(t) == ["A", "C", "D"]
        t._toggle_sort("v")  # asc
        assert self._names(t) == ["C", "A", "D"]
        t._toggle_sort("v")  # desc
        assert self._names(t) == ["D", "A", "C"]
        t.clear_filter()
        assert self._names(t) == ["D", "A", "C", "B"]

    def test_multi_sort_with_filter_no_duplicate_indices(self):
        """多列排序 + 筛选：映射不重复、每行都通过筛选"""
        t = self._table(multiple_sort=True)
        t._toggle_sort("n")
        t._toggle_sort("v")
        t.set_filter("v", 2)
        assert t._get_total_row_count() == 3
        assert all(t._get_row_data(i)["v"] >= 2 for i in range(3))
        indices = [t._resolve_row_index(i) for i in range(3)]
        assert len(set(indices)) == 3, f"映射出现重复: {indices}"

    def test_edit_selection_clipboard_share_single_mapping(self):
        """编辑 / 选择 / 复制均解析到同一原始数据行"""
        t = self._table(select_mode=TableSelectMode.CELL)
        t._toggle_sort("n")
        t._toggle_sort("n")  # desc: D, C, B, A
        t.set_filter("n", "B")
        assert t._resolve_row_index(0) == 1
        t.set_cell_value(1, 0, "B2")  # col=1 (n), display row=0
        assert t._data[1]["n"] == "B2"
        assert t._data[0]["n"] == "A", "写入污染了其他数据行"
        t.select_cell(0, 1)
        assert t._selected_cells == {(2, 1)}, f"选择 key 实际={t._selected_cells}"
        assert t.get_selected_cells() == [(0, 1)]
        t._focused_cell = (0, 1)
        t._copy_selection()
        assert t._clipboard == "B2", f"复制内容实际={t._clipboard!r}"

    def test_row_builder_mode_keeps_identity_mapping(self):
        """懒构建模式下排序/筛选不可用，但不应改变恒等映射"""
        t = VirtualTable(columns=_cols(1), row_count=3, row_builder=lambda i: {"c0": i})
        assert t._get_total_row_count() == 3
        assert [t._get_row_data(i)["c0"] for i in range(3)] == [0, 1, 2]
        t._toggle_sort("c0")
        assert [t._get_row_data(i)["c0"] for i in range(3)] == [0, 1, 2]
        t.set_filter("c0", "1")
        assert t._get_total_row_count() == 3
        assert [t._get_row_data(i)["c0"] for i in range(3)] == [0, 1, 2]


# ==================== VT2 · 非字符串筛选值 ====================


class TestVT2NonStringFilterValue:
    def _table(self, **kwargs):
        cols = [
            TableColumn(key="n", title="n", width=80),
            TableColumn(key="v", title="v", width=100),
        ]
        data = [
            {"n": "a", "v": 9},
            {"n": "b", "v": 1.5},
            {"n": "c", "v": False},
            {"n": "d", "v": None},
            {"n": "e", "v": 0},
        ]
        return VirtualTable(columns=cols, records=data, **kwargs)

    @staticmethod
    def _names(t):
        return [t._get_row_data(i)["n"] for i in range(t._get_total_row_count())]

    def test_int_filter_value(self):
        t = self._table()
        t.set_filter("v", 9)
        assert self._names(t) == ["a"]

    def test_float_filter_value(self):
        t = self._table()
        t.set_filter("v", 1.5)
        assert self._names(t) == ["b"]

    def test_bool_filter_value(self):
        t = self._table()
        t.set_filter("v", False)
        assert self._names(t) == ["c"], "False 是合法筛选值，不应被当成清除筛选"

    def test_zero_filter_value(self):
        t = self._table()
        t.set_filter("v", 0)
        assert self._names(t) == ["e"], "0 是合法筛选值，不应被当成清除筛选"

    def test_none_and_empty_string_clear_filter(self):
        t = self._table()
        t.set_filter("v", 9)
        assert self._names(t) == ["a"]
        t.set_filter("v", None)
        assert self._names(t) == ["a", "b", "c", "d", "e"]
        t.set_filter("v", 9)
        t.set_filter("v", "")
        assert self._names(t) == ["a", "b", "c", "d", "e"]

    def test_custom_filter_func_receives_raw_value(self):
        """filter_func 分支必须透传原始筛选值（不做 str 转换）"""
        received = []
        col = TableColumn(
            key="v",
            title="v",
            filter_func=lambda val, f: received.append(type(f)) or (isinstance(val, (int, float)) and val >= f),
        )
        t = VirtualTable(columns=[col], records=[{"v": 1}, {"v": 3}, {"v": 5}])
        t.set_filter("v", 3)
        assert t._get_total_row_count() == 2
        assert received and received[0] is int, f"filter_func 收到的类型={received[:1]}"
