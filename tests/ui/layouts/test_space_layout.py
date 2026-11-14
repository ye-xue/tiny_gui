"""Space / Layout 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import ComponentSize, Content, Footer, Header, Layout, Sider, Space, Text, Window
from tiny_gui.ui.layouts import HBox, VBox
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
            assert isinstance(space._root, HBox)
            assert b.offset_x == a.width + 12
            assert space._spacing_px() == 12
        finally:
            runner.teardown()

    def test_vertical(self):
        a, b = Text("A"), Text("B")
        space = Space(children=[a, b], direction="vertical", size="medium")
        _, runner = _mount(space)
        try:
            assert isinstance(space._root, VBox)
            assert b.offset_y == a.height + 16
        finally:
            runner.teardown()

    def test_wrap(self):
        space = Space(children=[Text("A"), Text("B")], wrap=True)
        assert isinstance(space._root, Wrap)

    def test_size_presets(self):
        assert Space(size="small")._spacing_px() == 8
        assert Space(size="middle")._spacing_px() == 16
        assert Space(size="medium")._spacing_px() == 16
        assert Space(size="large")._spacing_px() == 24
        assert Space(size=6)._spacing_px() == 6
        assert Space(size="middle").size is ComponentSize.MEDIUM

    def test_invalid_size_raises(self):
        try:
            Space(size="huge")
        except ValueError:
            pass
        else:
            raise AssertionError("Space.size 非法字符串应抛 ValueError")

    def test_separator_string_inserted_between_items(self):
        a, b = Text("A"), Text("B")
        space = Space(children=[a, b], size=8, separator="|")
        _, runner = _mount(space)
        try:
            assert len(space.items) == 2
            assert len(space._root.children) == 3
            sep = space._root.children[1]
            assert isinstance(sep, Text)
            assert sep.text == "|"
            assert b.offset_x == a.width + 8 + sep.width + 8
        finally:
            runner.teardown()

    def test_separator_component_and_runtime_update(self):
        sep = Text("·")
        space = Space(children=[Text("A"), Text("B")], separator=sep)
        proxy = space._root.children[1]
        assert proxy._source is sep
        space.separator = "|"
        assert isinstance(space._root.children[1], Text)
        assert space._root.children[1].text == "|"
        space.separator = None
        assert len(space._root.children) == 2

    def test_component_separator_renders_in_every_gap(self):
        sep = Text("·")
        space = Space(children=[Text("A"), Text("B"), Text("C")], separator=sep)
        _, runner = _mount(space)
        try:
            texts = runner.pump_frame().texts()
            assert texts.count("·") == 2
        finally:
            runner.teardown()

    def test_separator_rejects_unknown_type(self):
        try:
            Space(children=[Text("A")], separator=123)
        except ValueError:
            pass
        else:
            raise AssertionError("Space.separator 应拒绝非 Component/str")

    def test_baseline_aligns_text_baselines(self):
        small = Text("small", font_size=14)
        big = Text("BIG", font_size=24)
        space = Space(children=[small, big], align="baseline")
        assert space.align == "baseline"
        _, runner = _mount(space)
        try:
            # 大字号基线更低：小字号文本需要下移，大字号保持在顶部
            assert big.offset_y == 0
            assert small.offset_y > 0
            # 基线位置一致（行高近似 0.8 比例）
            small_baseline = small.offset_y + small.height * 0.8
            big_baseline = big.offset_y + big.height * 0.8
            assert abs(small_baseline - big_baseline) <= max(small.height, big.height) * 0.1
        finally:
            runner.teardown()

    def test_baseline_without_text_falls_back(self):
        from tiny_gui.ui.layouts import Container

        a = Container(width=40, height=20)
        b = Container(width=40, height=30)
        space = Space(children=[a, b], align="baseline")
        _, runner = _mount(space)
        try:
            assert a.offset_y == 0
            assert b.offset_y == 0
        finally:
            runner.teardown()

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


class TestSiderCollapse:
    @staticmethod
    def _make(headless_runner, sider, width=600, height=400):
        layout = Layout(children=[sider, Content(child=Text("C"))])
        win = Window(title="sider", width=width, height=height, child=layout)
        runner = headless_runner(win)
        runner.pump_frame()
        return win, runner

    @staticmethod
    def _advance(sider, delta=1.0):
        from tiny_gui.core.animation import AnimationFrame

        sider._anim_ctrl.on_animation_frame(AnimationFrame(0, delta))

    @staticmethod
    def _click_trigger(runner, sider):
        x, y = sider.get_absolute_position()
        runner.click(int(x + 20), int(y + sider.height - 10))
        runner.pump_frame()

    def test_defaults(self):
        sider = Sider(child=Text("S"))
        assert sider.layout_fixed_width == 200
        assert sider.collapsible is False
        assert sider.collapsed is False
        assert sider.collapsed_width == 80

    def test_default_collapsed_starts_collapsed(self):
        sider = Sider(child=Text("S"), collapsible=True, default_collapsed=True)
        assert sider.collapsed is True
        assert sider.layout_fixed_width == 80

    def test_uncontrolled_click_toggles_and_animates(self, headless_runner):
        calls = []
        sider = Sider(
            child=Text("S"),
            collapsible=True,
            collapsed_width=80,
            on_collapse=lambda collapsed, source: calls.append((collapsed, source)),
        )
        win, runner = self._make(headless_runner, sider)
        try:
            self._click_trigger(runner, sider)
            assert sider.collapsed is True
            assert calls == [(True, "click")]
            assert sider._anim_ctrl.is_animation_active() is True

            self._advance(sider)
            runner.pump_frame()
            assert sider.width == 80
            assert sider.layout_fixed_width == 80

            self._click_trigger(runner, sider)
            self._advance(sider)
            runner.pump_frame()
            assert sider.collapsed is False
            assert sider.width == 200
            assert calls[-1] == (False, "click")
        finally:
            runner.teardown()

    def test_controlled_click_only_notifies(self, headless_runner):
        calls = []
        sider = Sider(
            child=Text("S"),
            collapsible=True,
            collapsed=False,
            on_collapse=lambda collapsed, source: calls.append((collapsed, source)),
        )
        win, runner = self._make(headless_runner, sider)
        try:
            self._click_trigger(runner, sider)
            assert calls == [(True, "click")]
            assert sider.collapsed is False
            assert sider.width == 200

            sider.collapsed = True
            self._advance(sider)
            runner.pump_frame()
            assert sider.width == 80
            assert calls == [(True, "click")]
        finally:
            runner.teardown()

    def test_custom_trigger_renders_and_toggles(self, headless_runner):
        sider = Sider(child=Text("S"), collapsible=True, trigger=Text("≡"))
        win, runner = self._make(headless_runner, sider)
        try:
            ctx = runner.pump_frame()
            assert "≡" in ctx.texts()
            self._click_trigger(runner, sider)
            assert sider.collapsed is True
        finally:
            runner.teardown()

    def test_breakpoint_auto_collapses_and_expands(self, headless_runner):
        calls = []
        sider = Sider(
            child=Text("S"),
            collapsible=True,
            breakpoint="md",
            on_collapse=lambda collapsed, source: calls.append((collapsed, source)),
        )
        win, runner = self._make(headless_runner, sider, width=600)
        try:
            self._advance(sider)
            runner.pump_frame()
            assert sider.collapsed is True
            assert sider.width == 80
            assert calls == [(True, "responsive")]

            runner.resize(900, 400)
            runner.pump_frame()
            self._advance(sider)
            runner.pump_frame()
            assert sider.collapsed is False
            assert sider.width == 200
            assert calls[-1] == (False, "responsive")
        finally:
            runner.teardown()

    def test_invalid_breakpoint_rejected(self):
        try:
            Sider(breakpoint="tablet")
        except ValueError:
            pass
        else:
            raise AssertionError("Sider.breakpoint 非法值应抛 ValueError")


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
