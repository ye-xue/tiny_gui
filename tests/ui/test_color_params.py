"""测试颜色系统重构：组件颜色参数直接使用 Color 对象

覆盖提交 3fd408a / 10a9c7f 中未测试的组件颜色参数类型变更：
- Alert.color / effective_color
- Container.color(bg_color) / border_color / gradient
- 表单组件 Checkbox / Radio / Rate / Slider / Switch 接受 Color 对象
- 反馈组件 Loading / Modal / Tooltip 接受 Color 对象
- _resolve_color 已移除（Container 直接存储 Color，不做字符串转换）
"""


from tiny_gui.core import Color
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Container
from tiny_gui.ui.enums import ComponentType
from tiny_gui.ui.feedback import Alert
from tiny_gui.ui.form import Checkbox, Radio, Rate, Slider, Switch
from tiny_gui.ui.layouts import LinearGradient

# ==================== Alert 颜色参数 ====================


class TestAlertColor:
    def test_default_color_is_none(self):
        a = Alert(title="test")
        assert a.color is None

    def test_custom_color_in_constructor(self):
        c = Color.from_hex("#FF0000")
        a = Alert(title="test", color=c)
        assert a.color is c

    def test_color_setter(self):
        a = Alert(title="test")
        c = Color.from_hex("#00FF00")
        a.color = c
        assert a.color is c

    def test_color_setter_to_none(self):
        a = Alert(title="test", color=Color.from_hex("#FF0000"))
        a.color = None
        assert a.color is None

    def test_effective_color_uses_custom_when_set(self):
        custom = Color.from_hex("#123456")
        a = Alert(title="test", color=custom)
        assert a.effective_color is custom

    def test_effective_color_falls_back_to_type_default(self):
        a = Alert(title="test", type=ComponentType.SUCCESS)
        expected = theme_manager.current_theme.success
        assert a.effective_color == expected

    def test_effective_color_falls_back_to_default_type(self):
        a = Alert(title="test", type=ComponentType.DEFAULT)
        colors = Alert._TYPE_COLOR_MAP[ComponentType.DEFAULT]
        assert a.effective_color == colors["title"]

    def test_effective_color_changes_with_type(self):
        a_success = Alert(title="t", type=ComponentType.SUCCESS)
        a_warning = Alert(title="t", type=ComponentType.WARNING)
        assert a_success.effective_color != a_warning.effective_color

    def test_color_overrides_only_title_not_bg(self):
        """color 仅覆盖 title 颜色，不影响背景/边框"""
        custom = Color.from_hex("#FF0000")
        a = Alert(title="t", type=ComponentType.SUCCESS, color=custom)
        colors = a._get_colors()
        assert colors["title"] is custom
        # 背景仍为 SUCCESS 类型的 bg
        assert colors["bg"] == Alert._TYPE_COLOR_MAP[ComponentType.SUCCESS]["bg"]

    def test_color_is_color_instance(self):
        """effective_color 应返回 Color 实例"""
        a = Alert(title="t")
        assert isinstance(a.effective_color, Color)


# ==================== Container 颜色参数 ====================


class TestContainerColor:
    def test_default_color_is_none(self):
        c = Container()
        assert c.bg_color is None

    def test_default_border_color_is_none(self):
        c = Container()
        assert c.border_color is None

    def test_default_gradient_is_none(self):
        c = Container()
        assert c.gradient is None

    def test_color_in_constructor(self):
        color = Color.from_hex("#409EFF")
        c = Container(color=color)
        assert c.bg_color is color

    def test_border_color_in_constructor(self):
        color = Color.from_hex("#FF0000")
        c = Container(border_color=color)
        assert c.border_color is color

    def test_gradient_in_constructor(self):
        grad = LinearGradient(
            colors=[Color.from_hex("#FFF"), Color.from_hex("#000")],
            horizontal=True,
        )
        c = Container(gradient=grad)
        assert c.gradient is grad

    def test_bg_color_setter(self):
        c = Container()
        color = Color.from_hex("#123456")
        c.bg_color = color
        assert c.bg_color is color

    def test_border_color_setter(self):
        c = Container()
        color = Color.from_hex("#ABCDEF")
        c.border_color = color
        assert c.border_color is color

    def test_bg_color_setter_to_none(self):
        c = Container(color=Color.from_hex("#FFF"))
        c.bg_color = None
        assert c.bg_color is None

    def test_color_and_border_together(self):
        bg = Color.from_hex("#111111")
        border = Color.from_hex("#222222")
        c = Container(color=bg, border_color=border, border_width=2, border_radius=8)
        assert c.bg_color is bg
        assert c.border_color is border
        assert c.border_width == 2
        assert c.border_radius == 8

    def test_no_resolve_color_string_conversion(self):
        """Container 不应自动将字符串转换为 Color（_resolve_color 已移除）

        传入字符串时应直接存储字符串（或由调用方负责转换），
        不再做隐式解析。
        """
        c = Container(color="#FF0000")
        # 字符串应原样存储，不会被 _resolve_color 转换为 Color
        assert c.bg_color == "#FF0000"
        assert not isinstance(c.bg_color, Color)

    def test_border_width_setter(self):
        c = Container()
        c.border_width = 3
        assert c.border_width == 3

    def test_border_radius_setter(self):
        c = Container()
        c.border_radius = 10
        assert c.border_radius == 10

    def test_gradient_setter(self):
        c = Container()
        grad = LinearGradient(
            colors=[Color.from_hex("#F00"), Color.from_hex("#00F")],
        )
        c.gradient = grad
        assert c.gradient is grad

    def test_gradient_horizontal_flag(self):
        grad_h = LinearGradient(colors=[Color.from_hex("#FFF")], horizontal=True)
        grad_v = LinearGradient(colors=[Color.from_hex("#FFF")], horizontal=False)
        c1 = Container(gradient=grad_h)
        c2 = Container(gradient=grad_v)
        assert c1.gradient.horizontal is True
        assert c2.gradient.horizontal is False

    def test_gradient_multicolor_keeps_all_colors(self):
        colors = [Color.from_hex("#F00"), Color.from_hex("#0F0"), Color.from_hex("#00F")]
        grad = LinearGradient(colors=colors)
        assert grad.colors == colors
        assert len(grad.colors) == 3

    def test_gradient_angle_param(self):
        grad = LinearGradient(
            colors=[Color.from_hex("#FFF"), Color.from_hex("#000")],
            horizontal=False,
            angle=45.0,
        )
        assert grad.angle == 45.0
        assert grad.horizontal is False

    def test_gradient_angle_default_is_none(self):
        grad = LinearGradient(colors=[Color.from_hex("#FFF"), Color.from_hex("#000")])
        assert grad.angle is None

    def test_multi_color_gradient_render_passes_all_colors(self, headless_runner):
        from tiny_gui.ui import Window

        colors = [Color.from_hex("#FF0000"), Color.from_hex("#00FF00"), Color.from_hex("#0000FF")]
        win = Window(
            width=300,
            height=200,
            child=Container(
                width=200,
                height=100,
                gradient=LinearGradient(colors=colors, angle=45.0),
            ),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()
        calls = ctx.find_calls("draw_gradient_rect")
        assert calls
        call = calls[0]
        assert call["colors"] == colors
        assert call["angle"] == 45.0

    def test_radial_gradient_render_passes_center_outer(self, headless_runner):
        from tiny_gui.ui import Window
        from tiny_gui.ui.layouts import RadialGradient

        center = Color.from_hex("#FFF8E1")
        outer = Color.from_hex("#FF9800")
        win = Window(
            width=300,
            height=200,
            child=Container(
                width=200,
                height=100,
                gradient=RadialGradient(center_color=center, outer_color=outer, center_x_ratio=0.25),
            ),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()
        calls = ctx.find_calls("draw_radial_gradient")
        assert calls
        call = calls[0]
        assert call["center_color"] == center
        assert call["outer_color"] == outer
        assert call["center_x_ratio"] == 0.25


# ==================== 表单组件颜色参数 ====================


class TestFormComponentColorParams:
    """验证表单组件接受 Color 对象作为颜色参数"""

    def test_checkbox_default_color(self):
        cb = Checkbox(label="test")
        assert cb.color == theme_manager.current_theme.primary
        assert isinstance(cb.color, Color)

    def test_checkbox_custom_color(self):
        c = Color.from_hex("#FF0000")
        cb = Checkbox(label="test", color=c)
        assert cb.color is c

    def test_checkbox_color_setter(self):
        cb = Checkbox(label="test")
        c = Color.from_hex("#00FF00")
        cb.color = c
        assert cb.color is c

    def test_radio_default_color_is_none(self):
        r = Radio(label="test", value="a")
        # Radio 默认 color=None，通过 effective_color 回退到主题色
        assert r.color is None

    def test_radio_custom_color(self):
        c = Color.from_hex("#FF0000")
        r = Radio(label="test", value="a", color=c)
        assert r.color is c

    def test_radio_effective_color_uses_custom(self):
        c = Color.from_hex("#123456")
        r = Radio(label="test", value="a", color=c)
        assert r.effective_color is c

    def test_radio_effective_color_falls_back(self):
        r = Radio(label="test", value="a")
        assert r.effective_color == theme_manager.current_theme.primary

    def test_rate_default_colors(self):
        r = Rate()
        assert r.color == Color.from_hex("#F7BA2A")
        assert r.void_color == theme_manager.current_theme.border_secondary
        assert isinstance(r.color, Color)

    def test_rate_custom_colors(self):
        active = Color.from_hex("#FF0000")
        void = Color.from_hex("#CCCCCC")
        r = Rate(color=active, void_color=void)
        assert r.color is active
        assert r.void_color is void

    def test_slider_default_color(self):
        s = Slider()
        assert s.color == theme_manager.current_theme.primary
        assert isinstance(s.color, Color)

    def test_slider_custom_color(self):
        c = Color.from_hex("#FF0000")
        s = Slider(color=c)
        assert s.color is c

    def test_switch_default_colors(self):
        s = Switch()
        assert s.active_color == theme_manager.current_theme.primary
        assert s.inactive_color == theme_manager.current_theme.border
        assert isinstance(s.active_color, Color)

    def test_switch_custom_colors(self):
        active = Color.from_hex("#FF0000")
        inactive = Color.from_hex("#CCCCCC")
        s = Switch(active_color=active, inactive_color=inactive)
        assert s.active_color is active
        assert s.inactive_color is inactive


# ==================== 反馈组件颜色参数 ====================


class TestFeedbackComponentColorParams:
    """验证反馈组件接受 Color 对象作为颜色参数"""

    def test_spinner_default_color_uses_theme(self):
        from tiny_gui.ui.feedback import Spinner

        s = Spinner()
        # Spinner 在构造时将 None 转为主题色
        assert s.color == theme_manager.current_theme.primary
        assert isinstance(s.color, Color)

    def test_spinner_custom_color(self):
        from tiny_gui.ui.feedback import Spinner

        c = Color.from_hex("#FF0000")
        s = Spinner(color=c)
        assert s.color is c

    def test_spinner_color_setter_falls_back_to_theme(self):
        from tiny_gui.ui.feedback import Spinner

        s = Spinner(color=Color.from_hex("#FF0000"))
        s.color = None
        assert s.color == theme_manager.current_theme.primary

    def test_modal_default_mask_color(self):
        from tiny_gui.ui.feedback import Modal

        m = Modal(child=None)
        assert m.mask_color == theme_manager.current_theme.black
        assert isinstance(m.mask_color, Color)

    def test_modal_custom_mask_color(self):
        from tiny_gui.ui.feedback import Modal

        c = Color.from_hex("#000000")
        m = Modal(child=None, mask_color=c)
        assert m.mask_color is c

    def test_tooltip_accepts_color_params(self):
        from tiny_gui.ui.feedback import Tooltip

        bg = Color.from_hex("#333333")
        text_c = Color.from_hex("#FFFFFF")
        t = Tooltip(content="hello", color=bg, text_color=text_c)
        assert t.bg_color is bg
        assert t.text_color is text_c

    def test_tooltip_default_colors_are_none(self):
        from tiny_gui.ui.feedback import Tooltip

        t = Tooltip(content="hello")
        assert t.bg_color is None
        assert t.text_color is None

    def test_fullscreen_accepts_background_color(self):
        from tiny_gui.ui.feedback import Fullscreen

        c = Color.from_hex("#000000")
        f = Fullscreen(child=None, background_color=c)
        assert f.background_color is c

    def test_fullscreen_default_background_color_uses_theme(self):
        from tiny_gui.ui.feedback import Fullscreen

        f = Fullscreen(child=None)
        # None 时回退到 theme_manager.current_theme.bg_layout
        assert f.background_color == theme_manager.current_theme.bg_layout
        assert isinstance(f.background_color, Color)

    def test_fullscreen_background_color_setter_falls_back(self):
        from tiny_gui.ui.feedback import Fullscreen

        f = Fullscreen(child=None, background_color=Color.from_hex("#FF0000"))
        f.background_color = None
        assert f.background_color == theme_manager.current_theme.bg_layout
