from tiny_gui.ui import Input, BoxConstraints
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
        inp = Input()
        assert inp.effective_height == Input.DEFAULT_HEIGHT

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
