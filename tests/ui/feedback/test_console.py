"""测试 Console 组件"""

from tiny_gui.core import Color
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Component
from tiny_gui.ui.enums import ComponentType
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
    line = ConsoleLine(text="warning", type=ComponentType.WARNING, color=Color.from_hex("#E6A23C"), bold=True, font_size=16)
    assert line.text == "warning"
    assert line.type == ComponentType.WARNING
    assert line.color == Color.from_hex("#E6A23C")
    assert line.bold is True
    assert line.font_size == 16


def test_console_line_effective_color_default():
    line = ConsoleLine(text="test")
    color = line.effective_color_hex
    assert color is not None


def test_console_line_effective_color_custom():
    line = ConsoleLine(text="test", color=Color.from_hex("#FF0000"))
    assert line.effective_color_hex == Color.from_hex("#FF0000")


def test_console_line_effective_color_from_type():
    line = ConsoleLine(text="test", type=ComponentType.PRIMARY)
    color = line.effective_color_hex
    assert color is not None
    assert color != "#FF0000"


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
    c.write("error", type="danger")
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
