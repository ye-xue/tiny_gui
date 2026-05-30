"""测试 Text 文本组件"""

import pytest
from tiny_gui.ui import Component, BoxConstraints
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.enums import ComponentSize, ComponentType


class TestText:

    def test_default(self):
        t = Text()
        assert t.text == ""
        assert t.type == ComponentType.DEFAULT
        assert t.size == ComponentSize.DEFAULT
        assert t.effective_font_size is not None
        assert t.bold is False
        assert t.selectable is True
        assert t.max_width is None
        assert t.wrap is False

    def test_with_text(self):
        t = Text(text="Hello World")
        assert t.text == "Hello World"

    def test_text_setter(self):
        t = Text(text="原始")
        assert t.text == "原始"
        t.text = "修改后"
        assert t.text == "修改后"

    def test_type_enum(self):
        t = Text(type=ComponentType.PRIMARY)
        assert t.type == ComponentType.PRIMARY

    def test_type_string(self):
        t = Text(type="success")
        assert t.type == ComponentType.SUCCESS

    def test_type_setter(self):
        t = Text()
        t.type = "danger"
        assert t.type == ComponentType.DANGER
        t.type = ComponentType.INFO
        assert t.type == ComponentType.INFO

    def test_size_enum(self):
        t = Text(size=ComponentSize.SMALL)
        assert t.size == ComponentSize.SMALL

    def test_size_string(self):
        t = Text(size="large")
        assert t.size == ComponentSize.LARGE

    def test_size_setter(self):
        t = Text()
        t.size = ComponentSize.LARGE
        assert t.size == ComponentSize.LARGE

    def test_font_size(self):
        t = Text(font_size=20)
        assert t.effective_font_size == 20

    def test_font_size_setter(self):
        t = Text()
        t._font_size = 24
        assert t.effective_font_size == 24

    def test_font_size_from_size_config(self):
        t = Text(size=ComponentSize.SMALL)
        sm_font = t.effective_font_size
        t.size = ComponentSize.LARGE
        lg_font = t.effective_font_size
        assert sm_font < lg_font

    def test_bold(self):
        t = Text(bold=True)
        assert t.bold is True

    def test_bold_setter(self):
        t = Text()
        t.bold = True
        assert t.bold is True

    def test_max_width(self):
        t = Text(max_width=200)
        assert t.max_width == 200

    def test_max_width_setter(self):
        t = Text()
        t.max_width = 150
        assert t.max_width == 150

    def test_wrap(self):
        t = Text(wrap=True)
        assert t.wrap is True

    def test_wrap_setter(self):
        t = Text()
        t.wrap = True
        assert t.wrap is True

    def test_not_selectable(self):
        t = Text(selectable=False)
        assert t.selectable is False

    def test_layout_returns_reasonable_size(self):
        t = Text(text="测试文本")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_empty_text(self):
        t = Text()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_layout_respects_max_width(self):
        t = Text(text="这是一段较长的测试文本，用于验证布局")
        constraints = BoxConstraints(0, 100, 0, 500)
        w, h = t.layout(constraints)
        assert w <= 100

    def test_layout_small_text(self):
        t = Text(text="A")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_respects_min_width(self):
        t = Text(text="测试")
        constraints = BoxConstraints(min_width=100, max_width=500, min_height=20, max_height=500)
        w, h = t.layout(constraints)
        assert w >= 100
        assert h >= 20

    def test_get_preferred_size(self):
        t = Text(text="Hello")
        pref = t.get_preferred_size()
        assert len(pref) == 2
        assert pref[0] >= 0
        assert pref[1] >= 0

    def test_small_size(self):
        t = Text(text="小", size=ComponentSize.SMALL)
        constraints = BoxConstraints(0, 500, 0, 500)
        t.layout(constraints)
        assert t.effective_font_size > 0

    def test_large_size(self):
        t = Text(text="大", size=ComponentSize.LARGE)
        constraints = BoxConstraints(0, 500, 0, 500)
        t.layout(constraints)
        assert t.effective_font_size > 0

    def test_all_sizes(self):
        for cs in ComponentSize:
            t = Text(text=cs.name, size=cs)
            assert t.size == cs
            assert t.effective_font_size > 0

    def test_all_types(self):
        for ct in ComponentType:
            t = Text(text=ct.name, type=ct)
            assert t.type == ct

    def test_long_text_estimated_size(self):
        t = Text(text="A" * 100)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_mixed_chinese_english(self):
        t = Text(text="Hello 世界 Test 测试")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_get_preferred_size_after_layout(self):
        t = Text(text="测试")
        constraints = BoxConstraints(0, 500, 0, 500)
        w1, h1 = t.layout(constraints)
        pref = t.get_preferred_size()
        assert pref[0] >= 0
