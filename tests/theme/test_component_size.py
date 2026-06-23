"""测试组件默认尺寸"""

from tiny_gui.ui import Button


def test_button_default_height():
    btn = Button(text="默认按钮")
    assert btn.DEFAULT_HEIGHT == Button.DEFAULT_HEIGHT
    # font_size 默认 None（哨兵），通过 effective_font_size 取默认值（§17）
    assert btn.font_size is None
    assert btn.effective_font_size == Button.DEFAULT_FONT_SIZE


def test_button_custom_font_size():
    btn = Button(text="测试", font_size=20)
    assert btn.font_size == 20


def test_button_layout():
    btn = Button(text="测试")
    from tiny_gui.ui import BoxConstraints

    constraints = BoxConstraints(0, 500, 0, 500)
    w, h = btn.layout(constraints)
    assert w > 0
    assert h > 0
