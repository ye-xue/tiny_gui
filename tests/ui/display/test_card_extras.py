"""Card P1：extra / actions / cover / hoverable / loading 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, Card, Text, Window


def _mount(card, width=600, height=420):
    win = Window(title="t", width=width, height=height, children=[card])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestCardExtras:
    def test_extra_rendered(self):
        extra = Button(text="更多")
        card = Card(title="标题", child=Text("内容"), extra=extra)
        _, runner = _mount(card)
        try:
            assert card.extra is extra
            assert extra.parent is not None
            ctx = runner.pump_frame()
            assert "更多" in ctx.texts()
        finally:
            runner.teardown()

    def test_cover_top(self):
        cover = Text("封面内容")
        card = Card(title="标题", child=Text("内容"), cover=cover)
        _, runner = _mount(card)
        try:
            assert card.cover is cover
            assert cover.parent is not None
            ctx = runner.pump_frame()
            assert "封面内容" in ctx.texts()
        finally:
            runner.teardown()

    def test_actions(self):
        a, b = Button(text="编辑"), Button(text="删除")
        card = Card(title="标题", child=Text("内容"), actions=[a, b])
        _, runner = _mount(card)
        try:
            assert card.actions == [a, b]
            assert a.parent is not None and b.parent is not None
            ctx = runner.pump_frame()
            assert "编辑" in ctx.texts() and "删除" in ctx.texts()
        finally:
            runner.teardown()

    def test_children_list(self):
        card = Card(title="标题", children=[Text("行1"), Text("行2")])
        _, runner = _mount(card)
        try:
            ctx = runner.pump_frame()
            assert "行1" in ctx.texts() and "行2" in ctx.texts()
        finally:
            runner.teardown()

    def test_hoverable_runtime(self):
        card = Card(title="标题", child=Text("内容"))
        _, runner = _mount(card)
        try:
            card.hoverable = True
            card._handle_hover_enter(None)
            assert card._hovered is True
            card._handle_hover_leave(None)
            assert card._hovered is False
        finally:
            runner.teardown()

    def test_loading_overlay(self):
        card = Card(title="标题", child=Text("内容"), loading=True)
        _, runner = _mount(card)
        try:
            assert card.loading is True
            assert card._loading_view is not None
            assert card._loading_view.spinning is True
            runner.pump_frame()
            assert card._loading_view.width == 24
            card.loading = False
            assert card._loading_view.spinning is False
        finally:
            runner.teardown()
