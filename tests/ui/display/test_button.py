from tiny_gui.core import Color
from tiny_gui.theme import generate_palette, theme_manager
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
        Button(text="危险", type=ComponentType.ERROR),
        Button(text="信息", type=ComponentType.INFO),
    ]
    expected = [
        ComponentType.DEFAULT,
        ComponentType.PRIMARY,
        ComponentType.SUCCESS,
        ComponentType.WARNING,
        ComponentType.ERROR,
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
    btn.type = ComponentType.ERROR
    assert btn.type == ComponentType.ERROR


def test_button_internal_storage():
    btn = Button(text="Enum类型", type=ComponentType.ERROR)
    assert btn.type == ComponentType.ERROR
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


# ==================== EP 状态矩阵（_get_state_colors）====================


def test_button_state_colors_solid_default():
    """DEFAULT 实底按钮：default_* 系列（EP 默认按钮）"""
    theme = theme_manager.current_theme
    btn = Button(text="x")
    assert btn._get_state_colors() == (theme.default_bg, theme.default_border, theme.default_color)
    btn._hovered = True
    assert btn._get_state_colors() == (theme.default_hover_bg, theme.default_hover_border, theme.default_hover_color)
    btn._hovered = False
    btn._pressed = True
    assert btn._get_state_colors() == (theme.default_active_bg, theme.default_active_border, theme.default_active_color)
    btn._pressed = False
    btn.enabled = False
    assert btn._get_state_colors() == (theme.default_disabled_bg, theme.default_disabled_border, theme.default_disabled_color)


def test_button_state_colors_solid_primary():
    """类型实底按钮：X / hover=X_light3 / active=X_dark2 / disabled=X_light5"""
    theme = theme_manager.current_theme
    btn = Button(text="x", type=ComponentType.PRIMARY)
    assert btn._get_state_colors() == (theme.primary, theme.primary, theme.white)
    btn._hovered = True
    assert btn._get_state_colors() == (theme.primary_light3, theme.primary_light3, theme.white)
    btn._hovered = False
    btn._pressed = True
    assert btn._get_state_colors() == (theme.primary_dark2, theme.primary_dark2, theme.white)
    btn._pressed = False
    btn.enabled = False
    assert btn._get_state_colors() == (theme.primary_light5, theme.primary_light5, theme.white)


def test_button_state_colors_plain_primary():
    """plain 类型按钮：bg=X_light9 / border=X_light5 / 文字=X；悬停实底；按下 dark2"""
    theme = theme_manager.current_theme
    btn = Button(text="x", type=ComponentType.PRIMARY, plain=True)
    assert btn._get_state_colors() == (theme.primary_light9, theme.primary_light5, theme.primary)
    btn._hovered = True
    assert btn._get_state_colors() == (theme.primary, theme.primary, theme.white)
    btn._hovered = False
    btn._pressed = True
    assert btn._get_state_colors() == (theme.primary_dark2, theme.primary_dark2, theme.white)
    btn._pressed = False
    btn.enabled = False
    assert btn._get_state_colors() == (theme.primary_light9, theme.primary_light8, theme.primary_light5)


def test_button_state_colors_plain_default():
    """plain DEFAULT：常规同默认按钮，悬停白底主色边框，按下 light9 底"""
    theme = theme_manager.current_theme
    btn = Button(text="x", plain=True)
    assert btn._get_state_colors() == (theme.default_bg, theme.default_border, theme.default_color)
    btn._hovered = True
    assert btn._get_state_colors() == (theme.default_bg, theme.primary, theme.primary)
    btn._hovered = False
    btn._pressed = True
    assert btn._get_state_colors() == (theme.default_active_bg, theme.default_active_border, theme.default_active_color)


def test_button_state_colors_only_text():
    """only_text = EP is-text：文字恒为类型色，悬停/按下仅显示灰底"""
    theme = theme_manager.current_theme
    btn = Button(text="x", type=ComponentType.PRIMARY, only_text=True)
    assert btn._get_state_colors() == (None, None, theme.primary)
    btn._hovered = True
    bg, border, text = btn._get_state_colors()
    assert bg == theme.fill_tertiary and border is None and text == theme.primary
    btn._hovered = False
    btn._pressed = True
    bg, border, text = btn._get_state_colors()
    assert bg == theme.fill_secondary and border is None and text == theme.primary
    btn._pressed = False
    btn.enabled = False
    assert btn._get_state_colors() == (None, None, theme.text_disabled)


def test_button_state_colors_custom_color_uses_antd_algorithm():
    """自定义 color 按 AntD 色板派生（hover=palette[5]，active=palette[7]）。"""
    theme = theme_manager.current_theme
    c = Color.from_hex("#123456")
    palette = generate_palette(c.to_hex(), is_dark=theme.is_dark)
    btn = Button(text="x", type=ComponentType.PRIMARY, color=c)
    assert btn._get_state_colors() == (c, c, theme.white)
    btn._hovered = True
    assert btn._get_state_colors() == (palette[5], palette[5], theme.white)
    btn._hovered = False
    btn._pressed = True
    assert btn._get_state_colors() == (palette[7], palette[7], theme.white)


def test_button_state_colors_all_semantic_types():
    """全部语义类型都有独立的 hover/active 变体"""
    for ctype in (ComponentType.PRIMARY, ComponentType.SUCCESS, ComponentType.WARNING, ComponentType.ERROR, ComponentType.INFO):
        btn = Button(text="x", type=ctype)
        btn._hovered = True
        bg, _, _ = btn._get_state_colors()
        assert bg != btn.effective_color, f"{ctype} 悬停色应不同于基色"
        assert isinstance(bg, Color)


# ==================== 渲染路径（headless 无崩溃回归）====================


def test_button_render_all_states_no_crash(headless_runner):
    """实底/plain/only_text × 常规/悬停/点击/禁用 渲染不崩溃"""
    from tiny_gui.ui import Column, Window

    buttons = [
        Button(text="默认"),
        Button(text="主色", type=ComponentType.PRIMARY),
        Button(text="朴素", type=ComponentType.PRIMARY, plain=True),
        Button(text="文字", type=ComponentType.PRIMARY, only_text=True),
    ]
    win = Window(title="T", width=500, height=400, child=Column(children=buttons))
    runner = headless_runner(win)
    assert runner.pump_frame() is not None

    for btn in buttons:
        for attr in ("_hovered", "_pressed"):
            setattr(btn, attr, True)
            assert runner.pump_frame() is not None
            setattr(btn, attr, False)
        btn.enabled = False
        assert runner.pump_frame() is not None
        btn.enabled = True


# ==================== 按压事件跟踪（EP :active 与 on_click 无关）====================


def _dispatch_mouse(win, event_type, btn, dx=2, dy=2):
    from tiny_gui.core.events import MouseEvent, MouseInputEvent

    ax, ay = btn.get_absolute_position()
    win.handle_event(MouseInputEvent(event_type, MouseEvent(int(ax + dx), int(ay + dy))))


def test_button_pressed_feedback_without_on_click(headless_runner):
    """回归：未绑定 on_click 的按钮按压也有 :active 视觉反馈"""
    from tiny_gui.core.events import EventType
    from tiny_gui.ui import Window

    btn = Button(text="x", type=ComponentType.PRIMARY)
    win = Window(title="T", width=200, height=100, child=btn)
    runner = headless_runner(win)
    runner.pump_frame()

    # 按压事件注册与 on_click 无关（EP：所有按钮均有 :active）
    assert EventType.MOUSE_DOWN in btn._event_callbacks
    assert EventType.MOUSE_UP in btn._event_callbacks

    _dispatch_mouse(win, EventType.MOUSE_DOWN, btn)
    assert btn._pressed is True
    theme = theme_manager.current_theme
    assert btn._get_state_colors() == (theme.primary_dark2, theme.primary_dark2, theme.white)

    _dispatch_mouse(win, EventType.MOUSE_UP, btn)
    assert btn._pressed is False


def test_button_pressed_feedback_with_on_click_fires_once(headless_runner):
    """绑定 on_click 的按钮：按压反馈正常且回调仅触发一次"""
    from tiny_gui.core.events import EventType
    from tiny_gui.ui import Window

    calls = []
    btn = Button(text="x", on_click=lambda: calls.append(1))
    win = Window(title="T", width=200, height=100, child=btn)
    runner = headless_runner(win)
    runner.pump_frame()

    _dispatch_mouse(win, EventType.MOUSE_DOWN, btn)
    assert btn._pressed is True
    _dispatch_mouse(win, EventType.MOUSE_UP, btn)
    assert btn._pressed is False
    assert calls == [1]
