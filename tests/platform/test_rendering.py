"""测试渲染系统抽象接口"""

from tiny_gui.platform.rendering import (
    Rect, Color, Font, IGraphicsContext,
    DEFAULT_FALLBACK_FAMILIES,
)


# ==================== Rect ====================

def test_rect_creation():
    r = Rect(10, 20, 100, 50)
    assert r.x == 10
    assert r.y == 20
    assert r.width == 100
    assert r.height == 50


def test_rect_edges():
    r = Rect(10, 20, 100, 50)
    assert r.left == 10
    assert r.top == 20
    assert r.right == 110
    assert r.bottom == 70


def test_rect_equality():
    assert Rect(10, 20, 100, 50) == Rect(10, 20, 100, 50)
    assert Rect(10, 20, 100, 50) != Rect(10, 20, 200, 50)


def test_rect_not_equals_non_rect():
    assert Rect(0, 0, 10, 10).__eq__("not_a_rect") is NotImplemented


def test_rect_float_edges():
    """预计算的 right/bottom 在浮点数坐标下正确"""
    r = Rect(10.5, 20.3, 100.7, 50.9)
    assert r.right == 10.5 + 100.7
    assert r.bottom == 20.3 + 50.9


def test_rect_zero_size():
    """零宽高矩形的 right/bottom 等于 x/y"""
    r = Rect(5, 10, 0, 0)
    assert r.right == 5
    assert r.bottom == 10


def test_rect_negative_coords():
    """负坐标下 right/bottom 仍正确"""
    r = Rect(-10, -20, 100, 50)
    assert r.right == 90
    assert r.bottom == 30


# ==================== Color ====================

def test_color_creation():
    c = Color(64, 158, 255)
    assert c.r == 64
    assert c.g == 158
    assert c.b == 255
    assert c.a == 255


def test_color_from_rgb():
    c = Color.from_rgb(255, 0, 0)
    assert c.r == 255
    assert c.g == 0
    assert c.b == 0
    assert c.a == 255


def test_color_from_rgba():
    c = Color.from_rgba(255, 0, 0, 128)
    assert c.r == 255
    assert c.g == 0
    assert c.b == 0
    assert c.a == 128


def test_color_from_hex():
    c = Color.from_hex('#409EFF')
    assert c.r == 64
    assert c.g == 158
    assert c.b == 255
    assert c.a == 255


def test_color_from_tuple():
    c = Color.from_tuple((64, 158, 255))
    assert (c.r, c.g, c.b) == (64, 158, 255)


def test_color_to_tuple():
    c = Color(64, 158, 255)
    assert c.to_tuple() == (64, 158, 255)


def test_color_equality():
    assert Color(10, 20, 30) == Color(10, 20, 30)
    assert Color(10, 20, 30) != Color(10, 20, 31)


def test_color_not_equals_non_color():
    assert Color(0, 0, 0).__eq__("not_a_color") is NotImplemented


# ==================== Font ====================

def test_font_defaults():
    f = Font()
    assert f.family == "Microsoft YaHei"
    assert f.size == 14
    assert f.weight == 400
    assert f.italic is False
    assert f.underline is False
    assert f.strikeout is False


def test_font_custom():
    f = Font(family="Arial", size=16, weight=700, italic=True)
    assert f.family == "Arial"
    assert f.size == 16
    assert f.weight == 700
    assert f.italic is True


def test_font_equality():
    assert Font("Arial", 12) == Font("Arial", 12)
    assert Font("Arial", 12) != Font("Arial", 14)


def test_font_not_equals_non_font():
    assert Font().__eq__("not_a_font") is NotImplemented


# ==================== DEFAULT_FALLBACK_FAMILIES ====================

def test_default_fallback_families():
    assert "Microsoft YaHei" in DEFAULT_FALLBACK_FAMILIES
    assert "Segoe UI Emoji" in DEFAULT_FALLBACK_FAMILIES


# ==================== IGraphicsContext ====================

def test_igraphics_context_is_abstract():
    """确保 IGraphicsContext 不能直接实例化"""
    import pytest
    with pytest.raises(TypeError):
        IGraphicsContext()


# ==================== @final 装饰器测试 ====================

def test_rect_is_final():
    """Rect 标记为 @final（类型检查器层面禁止继承）"""
    assert getattr(Rect, '__final__', False) is True


def test_color_is_final():
    """Color 标记为 @final"""
    assert getattr(Color, '__final__', False) is True


def test_font_is_final():
    """Font 标记为 @final"""
    assert getattr(Font, '__final__', False) is True
