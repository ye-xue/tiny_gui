"""测试 Text 文本组件"""

from unittest.mock import MagicMock

from tiny_gui.core.text_utils import get_cluster_boundaries, split_into_clusters
from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, SizedBox, Window
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.enums import ComponentType


class TestText:
    def test_default(self):
        t = Text()
        assert t.text == ""
        assert t.type == ComponentType.DEFAULT
        assert t.font_size is None
        assert t.effective_font_size == theme_manager.current_theme.font_size_base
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
        t.type = "error"
        assert t.type == ComponentType.ERROR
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
        # font_size 默认 None，effective_font_size 从主题解析（§17）
        assert t.font_size is None
        assert t.effective_font_size == theme_manager.current_theme.font_size_base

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

    def test_line_height_default_none(self):
        t = Text(text="A")
        assert t.line_height is None

    def test_line_height_overrides_multiline_height(self):
        """显式 line_height：多行高度 = line_height × 行数（覆盖实测/估算行高）。"""
        t = Text(text="第一行\n第二行\n第三行", line_height=30)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert h == 90

    def test_line_height_change_invalidates_layout_cache(self):
        t = Text(text="A\nB", line_height=20)
        constraints = BoxConstraints(0, 500, 0, 500)
        _, h1 = t.layout(constraints)
        assert h1 == 40
        t.line_height = 26
        _, h2 = t.layout(constraints)
        assert h2 == 52

    def test_line_height_none_keeps_previous_behavior(self):
        """未指定 line_height 时不改变原有高度路径（估算行高）。"""
        t = Text(text="A\nB")
        constraints = BoxConstraints(0, 500, 0, 500)
        _, h = t.layout(constraints)
        assert h > 0
        assert h != 2 * 22  # 非显式行高时不做统一覆盖

    def test_line_height_single_line(self):
        t = Text(text="一行", line_height=24)
        constraints = BoxConstraints(0, 500, 0, 500)
        _, h = t.layout(constraints)
        assert h == 24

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


class FakeMeasureContext:
    """模拟渲染器测量上下文：measure_text_cumulative 返回值可配置"""

    def __init__(self, cumulative_fn):
        self._cumulative_fn = cumulative_fn

    def create_measure_context(self, hwnd):
        return self

    def release_measure_context(self, hwnd, context):
        pass

    def measure_text(self, text, font):
        w = sum(20 if ord(ch) > 127 else 10 for ch in text)
        return (w, 16)

    def measure_text_cumulative(self, text, font):
        return self._cumulative_fn(text)


class FakeWindow:
    """模拟根窗口：只提供 measure_context 所需的最小接口"""

    def __init__(self, ctx):
        self.hwnd = 1
        self.renderer = ctx


class TestCursorPosWithEmoji:
    """光标定位回归测试：含多码点 emoji 簇的文本不应崩溃，且对齐簇边界"""

    TEXT = "1\ufe0f\u20e3  基础文本类型"
    # 簇边界（码点索引）：keycap(0~3) + 空格 + 空格 + 6 汉字
    BOUNDARIES = tuple(get_cluster_boundaries(TEXT))

    @staticmethod
    def _per_char_widths(text):
        # 契约要求的形态：每字符一个累积宽度，长度 = len(text) + 1
        widths = [0.0]
        for ch in text:
            widths.append(widths[-1] + (20 if ord(ch) > 127 else 10))
        return widths

    @staticmethod
    def _cluster_widths(text):
        # 修复前的 D2D 形态：每簇一个累积宽度（短于字符数），曾导致 IndexError
        widths = [0.0]
        for _, cluster_text in split_into_clusters(text):
            widths.append(widths[-1] + sum(20 if ord(ch) > 127 else 10 for ch in cluster_text))
        return widths

    def _make_text(self):
        t = Text(text=self.TEXT, font_size=14)
        t.layout(BoxConstraints(0, 1000, 0, 1000))  # 初始化 _lines / _line_prefix_sums
        return t

    def _attach(self, t, cumulative_fn):
        t.get_root_window = lambda: FakeWindow(FakeMeasureContext(cumulative_fn))

    def test_no_crash_with_cluster_level_widths(self):
        """回归：簇级宽度（短列表）拖选到文本末尾不应抛 IndexError"""
        t = self._make_text()
        self._attach(t, self._cluster_widths)
        # 模拟从开头拖选到文本右侧任意位置（用户报告的场景）
        for x in (0, 50, 100, 150, 190, 200, 1000):
            pos = t._get_cursor_pos_from_xy(x, 5)
            assert pos in self.BOUNDARIES, f"x={x} 返回 {pos} 不在簇边界 {self.BOUNDARIES}"

    def test_cursor_snaps_to_cluster_boundaries(self):
        """逐字符宽度下光标位置对齐到簇边界（keycap 不可被拆分）"""
        t = self._make_text()
        self._attach(t, self._per_char_widths)

        assert t._get_cursor_pos_from_xy(0, 5) == 0  # 文本开头
        assert t._get_cursor_pos_from_xy(5, 5) == 0  # keycap 内前半 → 簇开头
        assert t._get_cursor_pos_from_xy(45, 5) == 3  # keycap 内后半 → 簇结尾
        assert t._get_cursor_pos_from_xy(55, 5) == 4  # 第一个空格
        assert t._get_cursor_pos_from_xy(65, 5) == 5  # 第二个空格
        assert t._get_cursor_pos_from_xy(1000, 5) == len(self.TEXT)  # 文本末尾

    def test_mouse_drag_does_not_crash(self):
        """模拟拖拽选择事件流（mouse_down → 拖到文本末尾 → mouse_up），不应抛异常"""
        from tiny_gui.core.events import EventType, MouseEvent, MouseInputEvent
        from tiny_gui.core.focus_manager import FocusManager

        t = self._make_text()
        window = FakeWindow(FakeMeasureContext(self._cluster_widths))
        window.focus_manager = FocusManager(window=window)
        t.get_root_window = lambda: window

        down = MouseInputEvent(EventType.MOUSE_DOWN, MouseEvent(x=5, y=5))
        down.current_target = t
        t._handle_mouse_down(down)
        assert t._is_dragging

        # 拖到文本末尾右侧（修复前此处抛 IndexError）
        move = MouseInputEvent(EventType.MOUSE_MOVE, MouseEvent(x=1000, y=5))
        move.current_target = t
        t._handle_mouse_move(move)
        assert t.has_selection()
        assert t.selection_end == len(self.TEXT)

        up = MouseInputEvent(EventType.MOUSE_UP, MouseEvent(x=1000, y=5))
        up.current_target = t
        t._handle_mouse_up(up)
        assert not t._is_dragging


class TestTextEllipsis:
    """单行省略号截断（ellipsis=True，供 Select 长选项等场景使用）"""

    LONG_TEXT = "这是一段非常非常长的文本内容需要被截断显示"

    @staticmethod
    def _layout_text(headless_runner, text, width, **kwargs):
        t = Text(text=text, **kwargs)
        window = Window(title="T", width=400, height=200, child=SizedBox(width=width, height=40, child=t))
        runner = headless_runner(window)
        runner.pump_frame()
        return t

    def test_long_text_truncated(self, headless_runner):
        t = self._layout_text(headless_runner, self.LONG_TEXT, 100, ellipsis=True)
        assert t.is_truncated is True
        assert t._lines[0].endswith("…")
        assert t.width <= 100

    def test_short_text_not_truncated(self, headless_runner):
        t = self._layout_text(headless_runner, "短文本", 100, ellipsis=True)
        assert t.is_truncated is False
        assert t._lines[0] == "短文本"

    def test_default_off(self, headless_runner):
        t = self._layout_text(headless_runner, self.LONG_TEXT, 100)
        assert t.is_truncated is False
        assert t._lines[0] == self.LONG_TEXT

    def test_wrap_takes_precedence(self, headless_runner):
        t = self._layout_text(headless_runner, self.LONG_TEXT, 60, ellipsis=True, wrap=True)
        assert t.is_truncated is False
        assert len(t._lines) > 1

    def test_ellipsis_setter_resets_state(self, headless_runner):
        t = self._layout_text(headless_runner, self.LONG_TEXT, 100, ellipsis=True)
        assert t.is_truncated is True
        t.ellipsis = False
        assert t.ellipsis is False
        assert t._measured_size is None
