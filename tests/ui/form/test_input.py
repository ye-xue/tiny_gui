from tiny_gui.ui import BoxConstraints, Input
from tiny_gui.ui.enums import InputType


class TestInput:
    def test_default(self):
        inp = Input()
        assert inp.text == ""
        assert inp.placeholder == ""
        assert inp.max_length == 0
        assert inp.input_type == InputType.TEXT
        assert inp.password is False
        assert inp.multiline is False
        assert inp.readonly is False

    def test_with_text(self):
        inp = Input(text="hello")
        assert inp.text == "hello"

    def test_with_placeholder(self):
        inp = Input(placeholder="请输入")
        assert inp.placeholder == "请输入"

    def test_password_type(self):
        inp = Input(input_type=InputType.PASSWORD)
        assert inp.input_type == InputType.PASSWORD
        assert inp.password is True

    def test_password_type_string(self):
        inp = Input(input_type="password")
        assert inp.input_type == InputType.PASSWORD
        assert inp.password is True

    def test_textarea_type(self):
        inp = Input(input_type=InputType.TEXTAREA)
        assert inp.input_type == InputType.TEXTAREA
        assert inp.multiline is True

    def test_default_height(self):
        from tiny_gui.theme import theme_manager
        inp = Input()
        assert inp.effective_height == theme_manager.current_theme.height_default

    def test_custom_font_size(self):
        inp = Input(font_size=20)
        assert inp.font_size == 20

    def test_custom_border_radius(self):
        inp = Input(border_radius=8)
        assert inp.border_radius == 8

    def test_custom_padding(self):
        inp = Input(padding_x=20, padding_y=10)
        assert inp._padding_x == 20
        assert inp._padding_y == 10

    def test_max_length(self):
        inp = Input(max_length=100)
        assert inp.max_length == 100

    def test_input_type_setter(self):
        inp = Input()
        assert inp.input_type == InputType.TEXT
        inp.input_type = InputType.PASSWORD
        assert inp.input_type == InputType.PASSWORD
        assert inp.password is True

    def test_layout(self):
        inp = Input(text="测试")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = inp.layout(constraints)
        assert w > 0
        assert h > 0


class TestInputImePosition:
    """回归：IME 光标区域必须通过 root.set_ime_cursor_area 设置（而非已移除的 root.wm）

    UI Window 重构后 wm 更名为 _platform_window，input.py 旧的 root.wm 引用
    导致 AttributeError 被吞掉，IME 位置从未设置、候选窗显示在系统默认位置。
    """

    class _FakeRenderer:
        def create_measure_context(self, hwnd):
            from unittest.mock import MagicMock

            ctx = MagicMock()
            ctx.measure_text = lambda text, font: (len(str(text)) * 7, 12)
            return ctx

        def release_measure_context(self, hwnd, ctx):
            pass

    class _FakeRoot:
        _is_window = True

        def __init__(self):
            self.hwnd = 12345
            self._renderer = TestInputImePosition._FakeRenderer()
            self.ime_calls = []
            self.width = 800
            self.height = 600
            self.offset_x = 0.0
            self.offset_y = 0.0
            self.parent = None

        @property
        def renderer(self):
            return self._renderer

        def set_ime_cursor_area(self, x, y, width, height):
            self.ime_calls.append((x, y, width, height))

    @staticmethod
    def _attach(inp, root):
        inp.parent = root
        root._children = [inp]
        # 测试环境存在全局 current window，需显式劫持 get_root_window
        inp.get_root_window = lambda: root

    def test_single_line_calls_root_not_wm(self):
        root = self._FakeRoot()
        inp = Input(placeholder="测试", font_size=14)
        inp._padding_x = 11
        inp._padding_y = 5
        inp.width = 760
        inp.height = 40
        inp.scroll_offset_x = 0
        inp.scroll_offset_y = 0
        inp.offset_x = 20.0
        inp.offset_y = 80.0
        self._attach(inp, root)

        inp._set_ime_window_position()

        # 必须经由 root.set_ime_cursor_area（而非不存在的 root.wm）
        assert len(root.ime_calls) == 1
        x, y, w, h = root.ime_calls[0]
        assert x == 20 + 11, x  # 空文本光标局部 x = padding_x
        assert y == 80 + (40 - 12) // 2, y  # 单行垂直居中

    def test_multiline_wrapped_uses_visual_line(self):
        root = self._FakeRoot()
        long_text = "一二三四五六七八九十" * 20  # 200 汉字，必换行
        inp = Input(text=long_text, input_type=InputType.TEXTAREA, font_size=14)
        inp._padding_x = 11
        inp._padding_y = 5
        inp.width = 200
        inp.height = 120
        inp.scroll_offset_x = 0
        inp.scroll_offset_y = 0
        inp.offset_x = 20.0
        inp.offset_y = 80.0
        inp.cursor_pos = 40
        self._attach(inp, root)

        inp._set_ime_window_position()

        assert len(root.ime_calls) == 1
        _, y, _, _ = root.ime_calls[0]
        # area_y 基于视觉行号（与渲染一致），而非内容行号
        assert y == 80 + 5 + 1 * 14, y


class TestInputTextareaScrollbar:
    """回归：多行输入框滚动条

    1. 滚轮步进必须归一化（±120/格 → 2 行字高/格），否则一步滚到顶/底
    2. 点击滑块必须按实际渲染位置判定，滚动后滑块不在轨道顶部
    """

    @staticmethod
    def _make_textarea(text, height=100, font_size=14, padding_y=5):
        from tiny_gui.ui.layouts.scrollbar import Scrollbar

        inp = Input(text=text, input_type=InputType.TEXTAREA, font_size=font_size)
        inp._padding_x = 11
        inp._padding_y = padding_y
        inp.width = 760
        inp.height = height
        inp.scroll_offset_y = 0
        inp._line_height = 16
        inp._cached_content_height = 0
        inp._scrollbar = Scrollbar()
        return inp

    def test_wheel_step_normalized(self):
        from types import SimpleNamespace

        from tiny_gui.core.events import EventType, MouseInputEvent

        text = "\n".join([f"第{i}行内容" for i in range(30)])
        inp = self._make_textarea(text)
        inp.scroll_offset_y = 50
        inp.hit_test = lambda x, y: True

        ev = MouseInputEvent(EventType.MOUSE_WHEEL, SimpleNamespace(x=100, y=50, wheel_delta=120))
        inp._handle_mouse_wheel(ev)
        assert inp.scroll_offset_y == 50 - 14 * 2, inp.scroll_offset_y  # 一格 28px

        ev = MouseInputEvent(EventType.MOUSE_WHEEL, SimpleNamespace(x=100, y=50, wheel_delta=-120))
        inp._handle_mouse_wheel(ev)
        assert inp.scroll_offset_y == 50, inp.scroll_offset_y  # 反向一格恢复

    def test_thumb_grab_uses_rendered_position(self):
        text = "\n".join([f"第{i}行内容" for i in range(30)])
        inp = self._make_textarea(text, height=100)
        content_h = 30 * 16  # 480
        visible_h = max(14, 100 - 5 * 2)  # 90
        max_scroll = content_h - visible_h  # 390
        inp._get_content_height = lambda: content_h
        inp.scroll_offset_y = max_scroll // 2  # 195

        thumb_h = max(20, int(90 * 90 / 480))
        thumb_y = int(inp.scroll_offset_y * (visible_h - thumb_h) / max_scroll)

        # 点击可见滑块中心 → 应进入拖拽
        inp._handle_scrollbar_click(770, inp._padding_y + thumb_y + thumb_h // 2)
        assert inp._is_scrollbar_dragging is True

        # 拖拽 +20px → scroll 应线性增加
        from types import SimpleNamespace

        from tiny_gui.core.events import EventType, MouseInputEvent

        start_pos = inp._padding_y + thumb_y + thumb_h // 2
        inp._scrollbar_drag_start_pos = start_pos
        inp._scrollbar_drag_start_offset = inp.scroll_offset_y
        old_offset = inp.scroll_offset_y
        ev = MouseInputEvent(EventType.MOUSE_MOVE, SimpleNamespace(x=770, y=start_pos + 20))
        inp._handle_scrollbar_drag(ev)
        expected_delta = int(20 / (visible_h - thumb_h) * max_scroll)
        assert inp.scroll_offset_y == old_offset + expected_delta, inp.scroll_offset_y

    def test_track_click_is_page_jump(self):
        text = "\n".join([f"第{i}行内容" for i in range(30)])
        inp = self._make_textarea(text, height=100)
        content_h = 30 * 16
        inp._get_content_height = lambda: content_h
        inp.scroll_offset_y = 0

        # 点击 thumb(高 20) 下方的轨道空白处 → 页跳转而非拖拽
        inp._handle_scrollbar_click(770, inp._padding_y + 60)
        assert inp._is_scrollbar_dragging is False
        assert inp.scroll_offset_y > 0
