"""测试 Console 组件"""

import pytest

from tiny_gui.core import Color
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Component
from tiny_gui.ui.enums import ConsoleType
from tiny_gui.ui.feedback.console import Console, ConsoleLine

# ==================== ConsoleLine ====================


def test_console_line_defaults():
    line = ConsoleLine(text="hello")
    assert line.text == "hello"
    assert line.type is None
    assert line.color is None
    assert line.bold is False
    # font_size 默认 None，渲染时从主题解析 font_size_sm
    assert line.font_size is None


def test_console_line_custom():
    line = ConsoleLine(text="warning", type=ConsoleType.WARNING, color=Color.from_hex("#E6A23C"), bold=True, font_size=16)
    assert line.text == "warning"
    assert line.type == ConsoleType.WARNING
    assert line.color == Color.from_hex("#E6A23C")
    assert line.bold is True
    assert line.font_size == 16


def test_console_line_effective_color_default():
    line = ConsoleLine(text="test")
    color = line.effective_color
    assert color is not None


def test_console_line_effective_color_custom():
    line = ConsoleLine(text="test", color=Color.from_hex("#FF0000"))
    assert line.effective_color == Color.from_hex("#FF0000")


def test_console_line_effective_color_from_type():
    line = ConsoleLine(text="test", type=ConsoleType.PRIMARY)
    color = line.effective_color
    assert color is not None
    assert color != "#FF0000"


def test_console_line_danger_maps_to_error_token():
    line = ConsoleLine(text="test", type=ConsoleType.DANGER)
    assert line.effective_color == theme_manager.current_theme.error


def test_console_shortcut_methods_set_types():
    c = Console()
    c.default("d")
    c.primary("p")
    c.success("s")
    c.warning("w")
    c.danger("e")
    c.info("i")
    assert [line.type for line in c.lines] == [
        ConsoleType.DEFAULT,
        ConsoleType.PRIMARY,
        ConsoleType.SUCCESS,
        ConsoleType.WARNING,
        ConsoleType.DANGER,
        ConsoleType.INFO,
    ]


def test_console_write_rejects_legacy_error_type():
    c = Console()
    with pytest.raises(ValueError):
        c.write("legacy", type="error")


def test_console_line_effective_font():
    font = ConsoleLine(text="test").effective_font
    assert font is not None
    assert font.size == theme_manager.current_theme.font_size_sm  # font_size_sm
    assert font.weight == 400


def test_console_line_effective_font_bold():
    font = ConsoleLine(text="test", bold=True).effective_font
    assert font.weight == 700


# ==================== Console ====================


def test_console_defaults():
    c = Console()
    assert c.visible is True


def test_console_write():
    c = Console()
    c.write("hello")
    assert len(c.lines) == 1


def test_console_write_multiple():
    c = Console()
    c.write("line1")
    c.write("line2")
    c.write("line3")
    assert len(c.lines) == 3


def test_console_write_with_type():
    c = Console()
    c.write("danger", type="danger")
    assert len(c.lines) == 1


def test_console_write_color():
    c = Console()
    c.write("colored", color=Color.from_hex("#FF0000"))
    assert len(c.lines) == 1


def test_console_clear():
    c = Console()
    c.write("line1")
    c.write("line2")
    assert len(c.lines) == 2
    c.clear()
    assert len(c.lines) == 0


def test_console_is_component():
    c = Console()
    assert isinstance(c, Component)


# ==================== Layout ====================


def test_console_get_preferred_size():
    c = Console()
    w, h = c.get_preferred_size()
    assert w > 0
    assert h > 0


def test_console_get_preferred_size_with_content():
    c = Console()
    c.write("hello")
    w, h = c.get_preferred_size()
    assert w > 0
    assert h > 0


# ==================== 滚动行为（headless）====================


def _make_console_window():
    from tiny_gui.platform.headless import HeadlessRunner
    from tiny_gui.ui import Window

    console = Console()
    window = Window(title="console-scroll", width=320, height=160, children=[console])
    runner = HeadlessRunner(window)
    runner.setup()
    runner.pump_frame()
    return console, window, runner


def _fill_console(console, runner, count=40):
    for i in range(count):
        console.write(text=f"line {i}")
    runner.pump_frame()


def _dispose(window, runner):
    runner.teardown()
    window.overlay_host.clear()
    window.unmount()


def test_console_scroll_to_bottom_rebuilds_layout():
    console, window, runner = _make_console_window()
    try:
        _fill_console(console, runner)
        assert console.max_scroll > 0

        console._on_scrollbar_scroll(0)
        assert console._layout_lines[0].y == pytest.approx(console.padding_y)
        assert console._auto_scroll is False

        console.scroll_to_bottom()
        assert console.scroll_offset == console.max_scroll
        assert console._auto_scroll is True
        assert console._layout_lines[0].y == pytest.approx(console.padding_y - console.max_scroll)
    finally:
        _dispose(window, runner)


def test_console_wheel_to_bottom_resumes_auto_scroll():
    from tiny_gui.core.events import EventType

    console, window, runner = _make_console_window()
    try:
        _fill_console(console, runner)

        runner.dispatch_mouse(EventType.MOUSE_WHEEL, 10, 10, wheel_delta=120)
        assert console._auto_scroll is False

        runner.dispatch_mouse(EventType.MOUSE_WHEEL, 10, 10, wheel_delta=-100000)
        assert console.scroll_offset == console.max_scroll
        assert console._auto_scroll is True

        console.write(text="new line")
        runner.pump_frame()
        assert console.scroll_offset == console.max_scroll
    finally:
        _dispose(window, runner)
