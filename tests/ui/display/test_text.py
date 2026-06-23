"""测试 Text 文本组件"""

from unittest.mock import MagicMock
import pytest
from tiny_gui.ui import Component, BoxConstraints
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.enums import ComponentType


class TestText:
    def test_default(self):
        t = Text()
        assert t.text == ""
        assert t.type == ComponentType.DEFAULT
        assert t.font_size is not None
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

    def test_font_size(self):
        t = Text(font_size=20)
        assert t.font_size == 20

    def test_font_size_setter(self):
        t = Text()
        t._font_size = 24
        assert t.font_size == 24

    def test_default_font_size(self):
        t = Text()
        assert t.font_size == Text.DEFAULT_FONT_SIZE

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

    def test_custom_font_size(self):
        t = Text(text="小", font_size=12)
        constraints = BoxConstraints(0, 500, 0, 500)
        t.layout(constraints)
        assert t.font_size == 12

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


class TestWrapText:
    """测试 _wrap_text 和 _wrap_text_with_renderer 的换行逻辑"""

    # ---- _wrap_text（无 renderer 回退） ----

    def test_wrap_text_narrow_max_width(self):
        """窄 max_width 下中文文本应正确换行"""
        t = Text(text="这是一段很长的中文测试文本", wrap=True)
        mock_ctx = MagicMock()

        def fake_measure(text, font):
            w = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    w += 14
                else:
                    w += 8
            return (w, 16)

        mock_ctx.measure_text = fake_measure
        lines = t._wrap_text(t.text, mock_ctx, 60)
        # 每个中文字符约 14px（font_size=14），60px 约放 4 个字
        assert len(lines) >= 3, f"应在窄宽度下换行，实际行数: {len(lines)}"

    def test_wrap_text_long_word_between_spaces(self):
        """中文夹杂空格时，长段中文应被逐字符拆分，不溢出"""
        t = Text(text="短词 这是一段很长的中文文本测试内容超过最大宽度限制", wrap=True)
        mock_ctx = MagicMock()

        # 模拟 measure_text：每个中文字符 14px，英文/数字 8px
        def fake_measure(text, font):
            width = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    width += 14
                else:
                    width += 8
            return (width, 16)

        mock_ctx.measure_text = fake_measure
        lines = t._wrap_text(t.text, mock_ctx, 100)
        # 每行最多约 7 个中文字符（7*14=98），确保没有行溢出
        for line in lines:
            if line:
                w, _ = fake_measure(line, None)
                assert w <= 100, f"行 '{line}' 宽度 {w} 超出 100"

    def test_wrap_text_demo_dialog_content(self):
        """演示文本：中文 + 空格 + 英文混合，应正确换行"""
        text = (
            "这是一段很长的内容文本，用于演示 Dialog 对话框的自动换行功能。"
            "当内容文本超过对话框的可用宽度时，Text 组件会自动将文本折行显示，"
            "确保所有内容都能完整展示而不会被截断或溢出。"
            "这个特性对于显示详细说明、错误信息、操作提示等场景非常实用。"
        )
        t = Text(text=text, wrap=True)
        mock_ctx = MagicMock()

        def fake_measure(text, font):
            w = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    w += 14
                else:
                    w += 8
            return (w, 16)

        mock_ctx.measure_text = fake_measure
        lines = t._wrap_text(t.text, mock_ctx, 380)
        for line in lines:
            if line:
                w, _ = fake_measure(line, None)
                assert w <= 380, f"行 '{line[:20]}...' 宽度 {w} 超出 380"
        # 长文本应产生多行
        assert len(lines) >= 4, f"长文本应产生至少 4 行，实际: {len(lines)}"

    # ---- _wrap_text_with_renderer ----

    def test_wrap_text_with_renderer_long_word_between_spaces(self):
        """中文夹杂空格时，长段中文应被逐字符拆分，不溢出"""
        t = Text(text="短词 这是一段很长的中文文本测试内容超过最大宽度限制", wrap=True)
        mock_renderer = MagicMock()

        def fake_measure(text, font):
            w = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    w += 14
                else:
                    w += 8
            return (w, 16)

        mock_renderer.measure_text = fake_measure
        lines = t._wrap_text_with_renderer(mock_renderer, t.text, 100)
        for line in lines:
            if line:
                w, _ = fake_measure(line, None)
                assert w <= 100, f"行 '{line}' 宽度 {w} 超出 100"

    def test_wrap_text_with_renderer_demo_dialog_content(self):
        """演示文本：中文 + 空格 + 英文混合，应正确换行"""
        text = (
            "这是一段很长的内容文本，用于演示 Dialog 对话框的自动换行功能。"
            "当内容文本超过对话框的可用宽度时，Text 组件会自动将文本折行显示，"
            "确保所有内容都能完整展示而不会被截断或溢出。"
            "这个特性对于显示详细说明、错误信息、操作提示等场景非常实用。"
        )
        t = Text(text=text, wrap=True)
        mock_renderer = MagicMock()

        def fake_measure(text, font):
            w = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    w += 14
                else:
                    w += 8
            return (w, 16)

        mock_renderer.measure_text = fake_measure
        lines = t._wrap_text_with_renderer(mock_renderer, t.text, 380)
        for line in lines:
            if line:
                w, _ = fake_measure(line, None)
                assert w <= 380, f"行 '{line[:20]}...' 宽度 {w} 超出 380"
        assert len(lines) >= 4, f"长文本应产生至少 4 行，实际: {len(lines)}"

    def test_wrap_text_with_renderer_pure_english_long_word(self):
        """纯英文超长单词应被逐字符拆分"""
        t = Text(text="ThisIsAVeryLongWordThatExceedsTheMaximumWidth", wrap=True)
        mock_renderer = MagicMock()

        def fake_measure(text, font):
            w = 0
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff":
                    w += 14
                else:
                    w += 8
            return (w, 16)

        mock_renderer.measure_text = fake_measure
        lines = t._wrap_text_with_renderer(mock_renderer, t.text, 50)
        for line in lines:
            if line:
                w, _ = fake_measure(line, None)
                assert w <= 50, f"行 '{line}' 宽度 {w} 超出 50"
        assert len(lines) > 1, "超长单词应被拆分为多行"
