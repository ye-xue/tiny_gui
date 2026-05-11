#!/usr/bin/env python
from tiny_gui.ui.enums import ComponentType
from tiny_gui.ui import Button


def test_button_default():
    btn = Button()
    assert btn.text == "Button"
    assert btn.type == ComponentType.DEFAULT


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
