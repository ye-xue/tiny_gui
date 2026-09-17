from tiny_gui.core.events import EventType
from tiny_gui.ui import BoxConstraints, Select, Window
from tiny_gui.ui.form.select import SelectOption


class TestSelectOption:
    def test_default(self):
        opt = SelectOption(label="选项")
        assert opt.label == "选项"
        assert opt.value == "选项"
        assert opt.disabled is False

    def test_with_value(self):
        opt = SelectOption(label="显示文本", value="val")
        assert opt.value == "val"

    def test_disabled(self):
        opt = SelectOption(label="禁用", disabled=True)
        assert opt.disabled is True


class TestSelect:
    def test_default(self):
        s = Select()
        assert s.value is None
        assert s.placeholder == "请选择"
        assert s.enabled is True

    def test_with_options(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options)
        assert len(s._options) == 2

    def test_with_string_options(self):
        s = Select(options=["选项1", "选项2", "选项3"])
        assert len(s._options) == 3

    def test_with_value(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options, value="opt1")
        assert s.value == "opt1"

    def test_disabled(self):
        s = Select(enabled=False)
        assert s.enabled is False

    def test_layout(self):
        options = [
            SelectOption(label="选项1", value="opt1"),
            SelectOption(label="选项2", value="opt2"),
        ]
        s = Select(options=options)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0


class TestSelectScroll:
    """长选项列表：ListView 视口 + 滚动条（回归选项超出 6 项不可见/不可选的问题）"""

    @staticmethod
    def _open_select(headless_runner, options=None, **kwargs):
        options = options if options is not None else [f"选项{i}" for i in range(20)]
        select = Select(options=options, **kwargs)
        window = Window(title="T", width=400, height=300, children=[select])
        runner = headless_runner(window)
        runner.pump_frame()
        select._open_dropdown()
        runner.pump_frame()
        return select, runner

    def test_all_options_built_and_scrollable(self, headless_runner):
        select, _ = self._open_select(headless_runner)
        overlay = select._overlay
        list_view = overlay._options_list
        assert list_view is not None
        # 全部 20 项都构建（旧实现只构建前 6 项）
        assert len(overlay._option_rows) == 20
        assert len(list_view.children) == 21  # 20 行 + scrollbar
        # 视口仍为 max_visible_items 行，超出部分滚动可达
        assert list_view.height == select.max_visible_items * select.effective_item_height
        assert select._get_dropdown_height() == select.max_visible_items * select.effective_item_height
        assert list_view.max_scroll == (20 - select.max_visible_items) * select.effective_item_height
        # 常驻滚动条滑块可见
        assert list_view.scrollbar is not None
        assert list_view.scrollbar.thumb_rect.height > 0

    def test_max_visible_items_param(self, headless_runner):
        select, _ = self._open_select(headless_runner, max_visible_items=3)
        assert select.max_visible_items == 3
        assert select._overlay._options_list.height == 3 * select.effective_item_height
        assert select._get_dropdown_height() == 3 * select.effective_item_height

    def test_get_option_at_accounts_for_scroll(self, headless_runner):
        select, _ = self._open_select(headless_runner)
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height

        list_view.scroll_offset = item_height
        overlay._layout_panel()

        mx = panel.x + 10
        my = panel.y + list_view.offset_y + item_height // 2
        opt, idx = overlay._get_option_at(mx, my)
        assert idx == 1
        assert opt is not None and opt.label == "选项1"

    def test_wheel_scrolls_and_refreshes_hover(self, headless_runner):
        select, runner = self._open_select(headless_runner)
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height
        mx = int(panel.x + 10)
        my = int(panel.y + list_view.offset_y + item_height // 2)

        runner.dispatch_mouse(EventType.MOUSE_MOVE, mx, my)
        assert select._hovered_index == 0

        runner.dispatch_mouse(EventType.MOUSE_WHEEL, mx, my, wheel_delta=-120)
        assert list_view.scroll_offset == 40
        # 滚动后子项 offset 已重排（浮层手动重布局）
        assert overlay._option_rows[0].offset_y == -40
        # 鼠标下的选项随滚动更新
        expected_idx = (item_height // 2 + 40) // item_height
        assert select._hovered_index == expected_idx

    def test_hover_keeps_scroll_position(self, headless_runner):
        select, runner = self._open_select(headless_runner)
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height

        list_view.scroll_offset = item_height
        overlay._layout_panel()

        mx = int(panel.x + 10)
        my = int(panel.y + list_view.offset_y + item_height + item_height // 2)
        runner.dispatch_mouse(EventType.MOUSE_MOVE, mx, my)
        assert select._hovered_index == 2
        # hover 原地刷新，不重建 ListView、不重置滚动
        assert overlay._options_list is list_view
        assert list_view.scroll_offset == item_height

    def test_keyboard_nav_scrolls_into_view(self, headless_runner):
        select, runner = self._open_select(headless_runner)
        list_view = select._overlay._options_list
        item_height = select.effective_item_height

        for _ in range(8):
            runner.dispatch_key(EventType.KEY_DOWN, 40)  # ArrowDown
        assert select._hovered_index == 7
        # 超出视口的行自动滚动到完整可见
        assert list_view.scroll_offset > 0
        assert 7 * item_height >= list_view.scroll_offset
        assert (7 + 1) * item_height <= list_view.scroll_offset + list_view.height

    def test_click_after_scroll_selects_visible_option(self, headless_runner):
        select, runner = self._open_select(headless_runner)
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height

        list_view.scroll_offset = item_height
        overlay._layout_panel()

        mx = int(panel.x + 10)
        my = int(panel.y + list_view.offset_y + item_height // 2)
        runner.dispatch_mouse(EventType.MOUSE_DOWN, mx, my)
        runner.dispatch_mouse(EventType.MOUSE_UP, mx, my)
        assert select.value == "选项1"
        assert select.dropdown_open is False

    def test_arrow_down_opens_dropdown(self, headless_runner):
        select = Select(options=["a", "b"])
        window = Window(title="T", width=400, height=300, children=[select])
        runner = headless_runner(window)
        runner.pump_frame()
        window.focus_manager.request_focus(select)
        runner.dispatch_key(EventType.KEY_DOWN, 40)  # ArrowDown
        assert select.dropdown_open is True

    def test_filter_resets_scroll_and_no_match_single_row(self, headless_runner):
        select, runner = self._open_select(headless_runner, filterable=True)
        overlay = select._overlay
        list_view = overlay._options_list
        list_view.scroll_offset = 64
        overlay._layout_panel()

        select._on_filter_input_change("无匹配关键字")
        runner.pump_frame()
        filtered = overlay._options_list
        assert overlay._option_rows == []
        assert len(filtered.children) == 2  # 1 行"无匹配结果" + scrollbar
        assert filtered.scroll_offset == 0
        assert filtered.max_scroll == 0


class TestSelectLongText:
    """长选项文本：单行截断 + hover tooltip（对齐 antd 默认行为）"""

    LONG_LABEL = "这是一条非常非常长的选项文本内容用于验证省略号和悬停提示行为"

    @staticmethod
    def _open_select(headless_runner, options):
        select = Select(options=options)
        window = Window(title="T", width=400, height=300, children=[select])
        runner = headless_runner(window)
        runner.pump_frame()
        select._open_dropdown()
        runner.pump_frame()
        return select, runner

    def test_long_option_truncated_and_tooltip_shown(self, headless_runner):
        select, runner = self._open_select(
            headless_runner, [SelectOption(self.LONG_LABEL, "long"), "短选项"]
        )
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height

        assert overlay._option_texts[0].is_truncated is True
        assert overlay._option_texts[1].is_truncated is False

        mx = int(panel.x + 10)
        my = int(panel.y + list_view.offset_y + item_height // 2)
        runner.dispatch_mouse(EventType.MOUSE_MOVE, mx, my)
        tooltip = select._option_tooltip
        assert tooltip is not None
        assert tooltip._visible_tooltip is True
        assert tooltip.content == self.LONG_LABEL

        # 移到未截断的选项 → tooltip 隐藏
        runner.dispatch_mouse(
            EventType.MOUSE_MOVE, mx, int(panel.y + list_view.offset_y + item_height + item_height // 2)
        )
        assert tooltip._visible_tooltip is False

    def test_tooltip_hidden_on_leave_and_close(self, headless_runner):
        select, runner = self._open_select(
            headless_runner, [SelectOption(self.LONG_LABEL, "long"), "短选项"]
        )
        overlay = select._overlay
        list_view = overlay._options_list
        panel = overlay._dropdown_panel
        item_height = select.effective_item_height
        mx = int(panel.x + 10)
        my = int(panel.y + list_view.offset_y + item_height // 2)

        runner.dispatch_mouse(EventType.MOUSE_MOVE, mx, my)
        assert select._option_tooltip._visible_tooltip is True

        # 移出选项区域 → 隐藏
        runner.dispatch_mouse(EventType.MOUSE_MOVE, 5, 250)
        assert select._option_tooltip._visible_tooltip is False

        # 重新 hover 后关闭下拉 → 隐藏
        runner.dispatch_mouse(EventType.MOUSE_MOVE, mx, my)
        assert select._option_tooltip._visible_tooltip is True
        select._close_dropdown()
        assert select._option_tooltip._visible_tooltip is False

    def test_trigger_tooltip_for_truncated_value(self, headless_runner):
        select, runner = self._open_select(headless_runner, [SelectOption(self.LONG_LABEL, "long")])
        select._select_option(select._options[0])
        runner.pump_frame()
        assert select._trigger_text.is_truncated is True

        select._handle_mouse_enter(None)
        tooltip = select._option_tooltip
        assert tooltip is not None
        assert tooltip._visible_tooltip is True
        assert tooltip.content == self.LONG_LABEL

        select._handle_mouse_leave(None)
        assert tooltip._visible_tooltip is False

    def test_trigger_tooltip_not_shown_for_short_value(self, headless_runner):
        select, runner = self._open_select(headless_runner, ["短值", "另一个"])
        select._select_option(select._options[0])
        runner.pump_frame()
        assert select._trigger_text.is_truncated is False

        select._handle_mouse_enter(None)
        assert select._option_tooltip is None or select._option_tooltip._visible_tooltip is False
