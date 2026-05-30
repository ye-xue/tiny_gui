from tiny_gui.ui import Input, BoxConstraints
from tiny_gui.ui.enums import ComponentSize, InputType


class TestInput:

    def test_default(self):
        inp = Input()
        assert inp.text == ""
        assert inp.placeholder == ""
        assert inp.max_length == 0
        assert inp.input_type == InputType.TEXT
        assert inp.size == ComponentSize.DEFAULT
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

    def test_size_enum(self):
        inp = Input(size=ComponentSize.SMALL)
        assert inp.size == ComponentSize.SMALL

    def test_size_string(self):
        inp = Input(size="large")
        assert inp.size == ComponentSize.LARGE

    def test_size_affects_input_height(self):
        inp_s = Input(size=ComponentSize.SMALL)
        inp_d = Input(size=ComponentSize.DEFAULT)
        inp_l = Input(size=ComponentSize.LARGE)
        assert inp_s.effective_height < inp_d.effective_height < inp_l.effective_height

    def test_custom_input_height(self):
        inp = Input(height=50)
        assert inp.effective_height == 50

    def test_custom_font_size(self):
        inp = Input(font_size=20)
        assert inp.effective_font_size == 20

    def test_custom_border_radius(self):
        inp = Input(border_radius=8)
        assert inp.border_radius == 8

    def test_custom_padding(self):
        inp = Input(padding_x=20, padding_y=10)
        assert inp.effective_padding_x == 20
        assert inp.effective_padding_y == 10

    def test_max_length(self):
        inp = Input(max_length=100)
        assert inp.max_length == 100

    def test_input_type_setter(self):
        inp = Input()
        assert inp.input_type == InputType.TEXT
        inp.input_type = InputType.PASSWORD
        assert inp.input_type == InputType.PASSWORD
        assert inp.password is True

    def test_size_setter(self):
        inp = Input()
        inp.size = ComponentSize.LARGE
        assert inp.size == ComponentSize.LARGE

    def test_all_sizes(self):
        for cs in ComponentSize:
            inp = Input(size=cs)
            assert inp.size == cs
            assert inp.effective_height > 0
            assert inp.effective_font_size > 0
            assert inp.effective_padding_x > 0
            assert inp.effective_padding_y > 0

    def test_layout(self):
        inp = Input(text="测试")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = inp.layout(constraints)
        assert w > 0
        assert h > 0
