"""Select 分组 / 远程搜索 / 自定义渲染 / 受控 open 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Select, SelectOption, Text, Window


def _mount(select, width=420, height=320):
    win = Window(title="t", width=width, height=height, children=[select])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


def _grouped():
    return [
        SelectOption("苹果", "apple", group="水果"),
        SelectOption("香蕉", "banana", group="水果"),
        SelectOption("白菜", "cabbage", group="蔬菜"),
        SelectOption("萝卜", "radish", group="蔬菜"),
    ]


class TestSelectGrouping:
    def test_group_headers_inserted(self):
        select = Select(options=_grouped())
        headers = [opt.label for opt in select.options if opt.group_header]
        assert headers == ["水果", "蔬菜"]
        assert select.options[0].group_header is True
        assert select.options[1].label == "苹果"

    def test_group_headers_rendered_and_not_selectable(self):
        select = Select(options=_grouped())
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            ctx = runner.pump_frame()
            assert "水果" in ctx.texts()
            assert "蔬菜" in ctx.texts()
            header = next(opt for opt in select.options if opt.group_header)
            select._select_option(header)
            assert select.value is None
        finally:
            runner.teardown()

    def test_keyboard_skips_headers(self):
        select = Select(options=_grouped())
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            select._move_hover(1)
            assert select._get_visible_options()[select._hovered_index].label == "苹果"
            select._move_hover(1)
            assert select._get_visible_options()[select._hovered_index].label == "香蕉"
            select._move_hover(1)
            # 跳过「蔬菜」标题
            assert select._get_visible_options()[select._hovered_index].label == "白菜"
        finally:
            runner.teardown()

    def test_search_hides_group_headers(self):
        select = Select(options=_grouped(), show_search=True)
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            select._filter_input.value = "苹"
            select._filter_input.on_change("苹")
            runner.pump_frame()
            visible = select._get_visible_options()
            assert [opt.label for opt in visible] == ["苹果"]
            assert all(not opt.group_header for opt in visible)
        finally:
            runner.teardown()


class TestSelectSearch:
    def test_custom_filter_option(self):
        select = Select(
            options=[SelectOption(x, x) for x in ("apple", "apricot", "banana")],
            show_search=True,
            filter_option=lambda query, option: option.label.startswith(query),
        )
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            select._filter_input.value = "ap"
            select._filter_input.on_change("ap")
            runner.pump_frame()
            assert [opt.label for opt in select._get_visible_options()] == ["apple", "apricot"]
        finally:
            runner.teardown()

    def test_remote_search_callback_and_options_update(self):
        queries = []
        select = Select(options=[SelectOption("a", "a")], show_search=True, on_search=queries.append)
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            select._filter_input.value = "py"
            select._filter_input.on_change("py")
            assert select._search_timer_id is not None
            select._emit_search("py")
            assert queries == ["py"]
            # 本地不二次过滤，等待外部更新 options
            assert [opt.label for opt in select._get_visible_options()] == ["a"]

            select.options = [SelectOption("python", "python"), SelectOption("pytorch", "pytorch")]
            runner.pump_frame()
            assert [opt.label for opt in select._get_visible_options()] == ["python", "pytorch"]
        finally:
            runner.teardown()


class TestSelectRenderOption:
    def test_custom_render(self):
        select = Select(
            options=[SelectOption("alpha", "alpha"), SelectOption("beta", "beta")],
            value="alpha",
            render_option=lambda option, selected: Text(text=f"{'*' if selected else ''}{option.label}"),
        )
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            ctx = runner.pump_frame()
            overlay = select._overlay
            assert overlay._option_texts[0] is None
            assert "*alpha" in ctx.texts()
        finally:
            runner.teardown()

    def test_custom_render_fallback_on_none(self):
        select = Select(options=[SelectOption("alpha", "alpha")], render_option=lambda option, selected: None)
        _, runner = _mount(select)
        try:
            select._open_dropdown()
            ctx = runner.pump_frame()
            assert "alpha" in ctx.texts()
        finally:
            runner.teardown()


class TestSelectControlledOpen:
    def test_controlled_open_initial(self):
        select = Select(options=[SelectOption("a", "a")], open=True)
        _, runner = _mount(select)
        try:
            assert select.open is True
            assert select._dropdown_open is True
            assert select._overlay is not None and select._overlay.visible
        finally:
            runner.teardown()

    def test_trigger_click_only_notifies(self):
        changes = []
        select = Select(options=[SelectOption("a", "a")], open=False, on_open_change=changes.append)
        _, runner = _mount(select)
        try:
            runner.click(10, 10)
            runner.pump_frame()
            assert changes == [True]
            assert select.open is False
            assert select._dropdown_open is False
        finally:
            runner.teardown()

    def test_parent_updates_open(self):
        select = Select(options=[SelectOption("a", "a")], open=False)
        _, runner = _mount(select)
        try:
            select.open = True
            assert select._dropdown_open is True
            select.open = False
            assert select._dropdown_open is False
        finally:
            runner.teardown()
