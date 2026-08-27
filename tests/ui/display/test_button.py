from tiny_gui.core import Color
from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Button
from tiny_gui.ui.enums import ComponentType


def test_button_default():
    btn = Button()
    assert btn.text == "Button"
    assert btn.type == ComponentType.DEFAULT
    assert btn.only_text is False


def test_button_with_enum():
    buttons = [
        Button(text="默认", type=ComponentType.DEFAULT),
        Button(text="主要", type=ComponentType.PRIMARY),
        Button(text="成功", type=ComponentType.SUCCESS),
        Button(text="警告", type=ComponentType.WARNING),
        Button(text="危险", type=ComponentType.DANGER),
        Button(text="信息", type=ComponentType.INFO),
    ]
    expected = [
        ComponentType.DEFAULT,
        ComponentType.PRIMARY,
        ComponentType.SUCCESS,
        ComponentType.WARNING,
        ComponentType.DANGER,
        ComponentType.INFO,
    ]
    for btn, exp in zip(buttons, expected):
        assert btn.type == exp


def test_button_with_string():
    btn = Button(text="主要", type="primary")
    assert btn.type == ComponentType.PRIMARY


def test_button_type_setter():
    btn = Button(text="按钮", type=ComponentType.DEFAULT)
    assert btn.type == ComponentType.DEFAULT
    btn.type = ComponentType.DANGER
    assert btn.type == ComponentType.DANGER


def test_button_internal_storage():
    btn = Button(text="Enum类型", type=ComponentType.DANGER)
    assert btn.type == ComponentType.DANGER
    assert isinstance(btn.type, ComponentType)


def test_button_text_setter():
    btn = Button(text="原始")
    assert btn.text == "原始"
    btn.text = "修改"
    assert btn.text == "修改"


def test_button_preferred_height_default():
    btn = Button()
    h = btn.get_preferred_size()[1]
    assert h == theme_manager.current_theme.height_default


def test_button_height_with_sized_box():
    from tiny_gui.ui.layouts.sized_box import SizedBox

    btn = Button()
    sb = SizedBox(height=60, child=btn)
    sb.layout(BoxConstraints(0, 500, 0, 500))
    assert btn.height == 60


def test_button_only_text_preferred_size():
    btn = Button(text="测试", only_text=True)
    pw, ph = btn.get_preferred_size()
    assert pw > 0
    assert ph == btn.effective_font_size + 4


def test_button_plain_default():
    btn = Button(text="朴素")
    assert btn.plain is False
    btn2 = Button(text="朴素", plain=True)
    assert btn2.plain is True


def test_button_effective_xxx_defaults():
    """样式参数默认 None，effective_xxx 返回主题默认值"""
    btn = Button(text="x")
    assert btn.font_size is None
    assert btn.padding_x is None
    assert btn.effective_font_size == theme_manager.current_theme.font_size_base
    assert btn.effective_padding_x == theme_manager.current_theme.control_padding_horizontal
    assert btn.effective_height == theme_manager.current_theme.height_default


def test_button_effective_xxx_override():
    """用户显式值优先于默认值"""
    btn = Button(text="x", font_size=20, padding_x=16)
    assert btn.font_size == 20
    assert btn.padding_x == 16
    assert btn.effective_font_size == 20
    assert btn.effective_padding_x == 16


def test_button_effective_height_override():
    """§17: height 用户值优先于默认值"""
    btn = Button(text="x", height=50)
    assert btn.effective_height == 50

    btn_default = Button(text="x")
    assert btn_default.effective_height == theme_manager.current_theme.height_default


def test_button_effective_border_radius_round():
    """§17: round=True 时 effective_border_radius 覆盖用户值；getter 无副作用"""
    btn_round = Button(text="x", round=True, border_radius=4)
    assert btn_round.effective_border_radius == theme_manager.current_theme.height_default // 2
    # getter 无副作用：读取 border_radius 不应改变存储值
    assert btn_round.border_radius == 4

    btn_normal = Button(text="x", border_radius=8)
    assert btn_normal.effective_border_radius == 8


def test_button_color_override():
    """color 参数覆盖 type 派生色"""
    btn_default = Button(text="x")
    assert btn_default.color is None
    assert btn_default.effective_color == theme_manager.current_theme.bg_container

    btn_primary = Button(text="x", type=ComponentType.PRIMARY)
    assert btn_primary.effective_color == theme_manager.current_theme.primary

    btn_override = Button(text="x", type=ComponentType.PRIMARY, color=Color.from_hex("#123456"))
    assert btn_override.color == Color.from_hex("#123456")
    assert btn_override.effective_color == Color.from_hex("#123456")
