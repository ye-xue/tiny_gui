"""Tabs P1：closable / card / tabPosition / extra / icon 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import HBox, TabItem, Tabs, Text, Window
from tiny_gui.ui.display.icons import Search


def _items():
    return [
        TabItem("a", "标签 A", child=Text("内容 A")),
        TabItem("b", "标签 B", child=Text("内容 B")),
        TabItem("c", "标签 C", child=Text("内容 C"), disabled=True),
    ]


def _mount(tabs, width=520, height=360):
    win = Window(title="t", width=width, height=height, children=[tabs])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestTabsIcon:
    def test_icon_is_child_and_rendered(self):
        icon = Search(size=12)
        tabs = Tabs(items=[TabItem("a", "搜索", child=Text("x"), icon=icon)])
        _, runner = _mount(tabs)
        try:
            title = tabs._tab_titles[0]
            assert title._icon is icon
            assert icon.parent is title
            assert tabs.get_preferred_size()[0] > 0
        finally:
            runner.teardown()


class TestTabsClosable:
    def test_global_closable_marks_titles(self):
        tabs = Tabs(items=_items(), closable=True, on_close=lambda key: None)
        assert all(title._closable for title in tabs._tab_titles)
        tabs.closable = False
        assert not any(title._closable for title in tabs._tab_titles)

    def test_item_closable(self):
        tabs = Tabs(items=[TabItem("a", "A", child=Text("a"), closable=True), TabItem("b", "B")])
        assert tabs._tab_titles[0]._closable is True
        assert tabs._tab_titles[1]._closable is False

    def test_close_click_callback(self):
        closed = []
        tabs = Tabs(items=_items(), closable=True, on_close=closed.append)
        _, runner = _mount(tabs)
        try:
            title = tabs._tab_titles[0]
            x, y, w, h = title._close_rect()

            class FakeEvent:
                local_x = x + w / 2
                local_y = y + h / 2

            title._handle_click(FakeEvent())
            assert closed == ["a"]
            # 关闭不自动移除条目不切换激活项
            assert [item.key for item in tabs.items] == ["a", "b", "c"]
        finally:
            runner.teardown()


class TestTabsVariant:
    def test_card_variant_renders(self):
        tabs = Tabs(items=_items(), variant="card")
        _, runner = _mount(tabs)
        try:
            ctx = runner.pump_frame()
            assert "标签 A" in ctx.texts()
            assert tabs.variant.value == "card"
        finally:
            runner.teardown()


class TestTabsPositions:
    def test_bottom_position_layout(self):
        tabs = Tabs(items=_items(), tab_position="bottom")
        _, runner = _mount(tabs)
        try:
            titles = tabs._tab_titles
            assert titles[0].offset_y > 0
            content = tabs.items[0].child
            assert content is not None
            assert content.offset_y == 0
        finally:
            runner.teardown()

    def test_left_position_layout(self):
        tabs = Tabs(items=_items(), tab_position="left")
        _, runner = _mount(tabs)
        try:
            title = tabs._tab_titles[0]
            assert title.offset_x == 0
            content = tabs.items[0].child
            assert content is not None
            assert content.offset_x > 0
        finally:
            runner.teardown()

    def test_right_position_layout(self):
        tabs = Tabs(items=_items(), tab_position="right")
        _, runner = _mount(tabs)
        try:
            title = tabs._tab_titles[0]
            assert title.offset_x > 0
            content = tabs.items[0].child
            assert content is not None
            assert content.offset_x == 0
        finally:
            runner.teardown()

    def test_position_hit_testing(self):
        tabs = Tabs(items=_items(), tab_position="left")
        _, runner = _mount(tabs)
        try:
            title = tabs._tab_titles[1]
            hit = tabs.find_component_at(
                title.offset_x + title.width / 2, title.offset_y + title.height / 2
            )
            assert hit is title
        finally:
            runner.teardown()


class TestTabsExtra:
    def test_extra_layout_and_hit(self):
        extra = HBox(children=[Text("额外内容")])
        tabs = Tabs(items=_items(), extra=extra)
        _, runner = _mount(tabs)
        try:
            assert extra.parent is tabs
            assert extra.offset_x > 0
            ctx = runner.pump_frame()
            assert "额外内容" in ctx.texts()
            hit = tabs.find_component_at(
                extra.offset_x + 4, extra.offset_y + extra.height / 2
            )
            assert hit is not None and hit is not tabs
        finally:
            runner.teardown()
