from tiny_gui.ui.enums import ComponentType
from tiny_gui.ui import Button, BoxConstraints
from tiny_gui.theme import DesignTokens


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
    assert h == DesignTokens.size.HEIGHT_DEFAULT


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
    assert ph == btn.font_size + 4


def test_button_plain_default():
    btn = Button(text="朴素")
    assert btn.plain is False
    btn2 = Button(text="朴素", plain=True)
    assert btn2.plain is True
