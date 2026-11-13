"""Space / Layout 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Content, Footer, Header, Layout, Sider, Space, Text, Window
from tiny_gui.ui.layouts.column import Column
from tiny_gui.ui.layouts.row import Row
from tiny_gui.ui.layouts.wrap import Wrap


def _mount(root, width=600, height=400):
    win = Window(title="t", width=width, height=height, child=root)
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestSpace:
    def test_horizontal_spacing(self):
        a, b = Text("A"), Text("B")
        space = Space(children=[a, b], size=12)
        _, runner = _mount(space)
        try:
            assert isinstance(space._root, Row)
            assert b.offset_x == a.width + 12
            assert space._spacing_px() == 12
        finally:
            runner.teardown()

    def test_vertical(self):
        a, b = Text("A"), Text("B")
        space = Space(children=[a, b], direction="vertical", size="medium")
        _, runner = _mount(space)
        try:
            assert isinstance(space._root, Column)
            assert b.offset_y == a.height + 16
        finally:
            runner.teardown()

    def test_wrap(self):
        space = Space(children=[Text("A"), Text("B")], wrap=True)
        assert isinstance(space._root, Wrap)

    def test_size_presets(self):
        assert Space(size="small")._spacing_px() == 8
        assert Space(size="medium")._spacing_px() == 16
        assert Space(size="large")._spacing_px() == 24
        assert Space(size=6)._spacing_px() == 6

    def test_dynamic_add_child(self):
        a = Text("A")
        space = Space(children=[a])
        _, runner = _mount(space)
        try:
            b = Text("B")
            space.add_child(b)
            runner.pump_frame()
            assert b.parent is not None
            assert b in space.items
            assert b.offset_x >= a.width
        finally:
            runner.teardown()

    def test_padding(self):
        space = Space(children=[Text("A")], padding=10)
        _, runner = _mount(space)
        try:
            child = space.items[0]
            assert child.offset_x == 10
            assert child.offset_y == 10
        finally:
            runner.teardown()


class TestLayout:
    def test_vertical_auto_direction(self):
        content = Text("内容")
        layout = Layout(
            children=[
                Header(child=Text("Header")),
                Content(child=content),
                Footer(child=Text("Footer")),
            ]
        )
        _, runner = _mount(layout)
        try:
            assert layout.direction == "vertical"
            header = layout.children[0]
            body = layout.children[1]
            footer = layout.children[2]
            assert (header.height, body.height, footer.height) == (64.0, 272.0, 64.0)
            assert body.offset_y == 64
            assert footer.offset_y == 64 + 272
            assert content.height == 272 - 48
        finally:
            runner.teardown()

    def test_horizontal_with_sider(self):
        layout = Layout(
            children=[
                Sider(child=Text("Side"), width=180),
                Layout(children=[Header(child=Text("H")), Content(child=Text("C"))]),
            ]
        )
        _, runner = _mount(layout)
        try:
            assert layout.direction == "horizontal"
            sider = layout.children[0]
            inner = layout.children[1]
            assert sider.width == 180
            assert inner.offset_x == 180
            assert inner.width == 420
        finally:
            runner.teardown()

    def test_explicit_direction_override(self):
        layout = Layout(children=[Sider(child=Text("S")), Content(child=Text("C"))], direction="vertical")
        assert layout.direction == "vertical"

    def test_header_defaults(self):
        header = Header(child=Text("H"))
        assert header.get_preferred_size()[1] == 64
        footer = Footer(child=Text("F"))
        assert footer.get_preferred_size()[1] == 64
        sider = Sider(child=Text("S"))
        assert sider.get_preferred_size()[0] == 200
