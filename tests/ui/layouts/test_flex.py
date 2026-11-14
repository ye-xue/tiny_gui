"""Ant Design Flex 容器测试。"""

import pytest

from tiny_gui.ui import (
    BoxConstraints,
    Component,
    CrossAxisAlignment,
    HBox,
    MainAxisAlignment,
    MainAxisSize,
)
from tiny_gui.ui.layouts.flex import Flex


class _FixedChild(Component):
    def __init__(self, width=50, height=30):
        super().__init__()
        self._pref_w = width
        self._pref_h = height
        self.layout_calls = 0

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints):
        self.layout_calls += 1
        w = max(constraints.min_width, min(self._pref_w, constraints.max_width))
        h = max(constraints.min_height, min(self._pref_h, constraints.max_height))
        self.width = w
        self.height = h
        return (w, h)


class TestFlexDefaults:
    def test_default_values(self):
        flex = Flex()
        assert flex.vertical is False
        assert flex.wrap is False
        assert flex.justify == MainAxisAlignment.START
        assert flex.align == CrossAxisAlignment.START
        assert flex.gap == 8
        assert flex.flex == 0

    def test_gap_accepts_size_keywords(self):
        assert Flex(gap="small").gap == 8
        assert Flex(gap="middle").gap == 16
        assert Flex(gap="medium").gap == 16
        assert Flex(gap="large").gap == 24

    def test_invalid_props_rejected(self):
        with pytest.raises(ValueError):
            Flex(gap=-1)
        with pytest.raises(ValueError):
            Flex(gap="huge")
        with pytest.raises(ValueError):
            Flex(flex="1 1 auto")
        with pytest.raises(ValueError):
            Flex(flex=True)
        with pytest.raises(ValueError):
            Flex(wrap=True, align="stretch")


class TestFlexLayout:
    def test_horizontal_fills_main_axis(self):
        left = _FixedChild(50, 30)
        right = _FixedChild(50, 30)
        flex = Flex(children=[left, right], gap=10)
        width, height = flex.layout(BoxConstraints(0, 300, 0, 100))
        assert (width, height) == (300, 30)
        assert left.offset_x == 0
        assert right.offset_x == 60

    def test_vertical_sizes_to_content(self):
        top = _FixedChild(50, 30)
        bottom = _FixedChild(50, 20)
        flex = Flex(children=[top, bottom], vertical=True, gap=10)
        width, height = flex.layout(BoxConstraints(0, 300, 0, 200))
        assert (width, height) == (50, 60)
        assert top.offset_y == 0
        assert bottom.offset_y == 40

    def test_justify_space_between(self):
        left = _FixedChild(50, 30)
        right = _FixedChild(50, 30)
        flex = Flex(children=[left, right], gap=0, justify="space-between")
        flex.layout(BoxConstraints(0, 300, 0, 100))
        assert left.offset_x == 0
        assert right.offset_x == 250

    def test_align_center(self):
        tall = _FixedChild(50, 30)
        short = _FixedChild(50, 10)
        flex = Flex(children=[tall, short], gap=0, align="middle")
        flex.layout(BoxConstraints(0, 300, 0, 100))
        assert short.offset_y == 10

    def test_wrap_uses_wrap_container(self):
        children = [_FixedChild(100, 30) for _ in range(3)]
        flex = Flex(children=children, wrap=True, gap=10)
        width, height = flex.layout(BoxConstraints(0, 250, 0, 200))
        assert width == 210
        assert height == 70
        assert children[2].offset_y == 40

    def test_flex_grow_inside_hbox(self):
        inner = _FixedChild(10, 10)
        grow = Flex(children=[inner], flex=1)
        outer = HBox(children=[_FixedChild(50, 30), grow])
        outer.layout(BoxConstraints(0, 300, 0, 100))
        assert grow.width == 250
        assert outer.children[0].width == 50

    def test_add_child_rebuilds_root(self):
        flex = Flex(gap=0)
        child = _FixedChild(50, 30)
        flex.add_child(child)
        assert flex.items == [child]
        assert flex.children[0].main_axis_size == MainAxisSize.MAX
        width, height = flex.layout(BoxConstraints(0, 100, 0, 100))
        assert (width, height) == (100, 30)
        assert child.offset_x == 0

    def test_property_change_rebuilds_root(self):
        left = _FixedChild(50, 30)
        right = _FixedChild(50, 30)
        flex = Flex(children=[left, right], gap=0)
        flex.layout(BoxConstraints(0, 300, 0, 100))
        assert right.offset_x == 50

        flex.gap = 10
        flex.layout(BoxConstraints(0, 300, 0, 100))
        assert right.offset_x == 60

    def test_each_child_layouts_once(self):
        left = _FixedChild()
        right = _FixedChild()
        flex = Flex(children=[left, right])
        flex.layout(BoxConstraints(0, 300, 0, 100))
        assert left.layout_calls == 1
        assert right.layout_calls == 1
