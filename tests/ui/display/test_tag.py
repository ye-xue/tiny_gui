from tiny_gui.ui import BoxConstraints, Tag
from tiny_gui.ui.enums import ComponentType


class TestTag:
    def test_default(self):
        t = Tag()
        assert t.text == ""
        assert t.type == ComponentType.DEFAULT
        assert t.closable is False
        assert t.light is False

    def test_with_text(self):
        t = Tag(text="标签")
        assert t.text == "标签"

    def test_type_enum(self):
        t = Tag(text="主要", type=ComponentType.PRIMARY)
        assert t.type == ComponentType.PRIMARY

    def test_type_string(self):
        t = Tag(text="成功", type="success")
        assert t.type == ComponentType.SUCCESS

    def test_closable(self):
        t = Tag(text="可关闭", closable=True)
        assert t.closable is True

    def test_light(self):
        t = Tag(text="浅色", light=True)
        assert t.light is True

    def test_custom_font_size(self):
        t = Tag(text="标签", font_size=14)
        assert t.font_size == 14

    def test_layout(self):
        t = Tag(text="测试标签")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_closable_layout(self):
        t = Tag(text="可关闭", closable=True)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_text_setter(self):
        t = Tag(text="旧文本")
        t.text = "新文本"
        assert t.text == "新文本"

    def test_type_setter(self):
        t = Tag(text="标签", type="default")
        t.type = ComponentType.ERROR
        assert t.type == ComponentType.ERROR

    def test_all_types(self):
        for ct in ComponentType:
            t = Tag(text=ct.name, type=ct)
            assert t.type == ct


# ==================== EP 三效果（light/plain/dark）与关闭钮状态 ====================


class TestTagEffects:
    def test_light_effect_colors(self):
        """默认效果 = AntD 预设 Tag：bg=X_bg / border=X_border / text=X。"""
        from tiny_gui.theme import theme_manager

        t = Tag(text="x", type=ComponentType.PRIMARY)
        colors = t._get_colors()
        theme = theme_manager.current_theme
        assert colors["bg"] == theme.primary_bg
        assert colors["border"] == theme.primary_border
        assert colors["text"] == theme.primary

    def test_default_type_follows_primary(self):
        """DEFAULT 跟随主色：未指定类型的 tag 即主色浅色样式"""
        t_default = Tag(text="x")
        t_primary = Tag(text="x", type=ComponentType.PRIMARY)
        assert t_default._get_colors() == t_primary._get_colors()

    def test_plain_effect_colors(self):
        """light=True（plain 扩展）：白底 / 浅边框 / X 文字。"""
        from tiny_gui.theme import theme_manager

        t = Tag(text="x", type=ComponentType.PRIMARY, light=True)
        colors = t._get_colors()
        theme = theme_manager.current_theme
        assert colors["bg"] == theme.bg_container
        assert colors["border"] == theme.primary_border_hover
        assert colors["text"] == theme.primary

    def test_dark_effect_colors(self):
        """dark=True（tiny_gui 扩展）：实底 X / 白色文字。"""
        from tiny_gui.theme import theme_manager

        t = Tag(text="x", type=ComponentType.PRIMARY, dark=True)
        colors = t._get_colors()
        theme = theme_manager.current_theme
        assert colors["bg"] == theme.primary
        assert colors["text"] == theme.white

    def test_dark_takes_precedence_over_light(self):
        """dark=True 优先于 light=True（effect 单选语义）"""
        from tiny_gui.theme import theme_manager

        t = Tag(text="x", type=ComponentType.PRIMARY, light=True, dark=True)
        colors = t._get_colors()
        assert colors["bg"] == theme_manager.current_theme.primary
        assert colors["text"] == theme_manager.current_theme.white

    def test_custom_color_antd_palette(self):
        """自定义 color 按 AntD 色板派生：bg=palette[1] / border=palette[3]"""
        from tiny_gui.core import Color
        from tiny_gui.theme import generate_palette, theme_manager

        c = Color.from_hex("#123456")
        theme = theme_manager.current_theme
        palette = generate_palette(c.to_hex(), is_dark=theme.is_dark)
        t = Tag(text="x", color=c)
        colors = t._get_colors()
        assert colors["bg"] == palette[1]
        assert colors["border"] == palette[3]
        assert colors["text"] == c

    def test_close_hover_bg(self):
        """关闭钮悬停圆底：light 效果 = 类型色，dark = colorXHover。"""
        from tiny_gui.theme import theme_manager

        t = Tag(text="x", type=ComponentType.PRIMARY, closable=True)
        assert t._get_close_hover_bg() == theme_manager.current_theme.primary
        t_dark = Tag(text="x", type=ComponentType.PRIMARY, closable=True, dark=True)
        assert t_dark._get_close_hover_bg() == theme_manager.current_theme.primary_hover

    def test_all_types_all_effects_have_colors(self):
        for ct in ComponentType:
            for kwargs in ({}, {"light": True}, {"dark": True}):
                t = Tag(text="x", type=ct, **kwargs)
                colors = t._get_colors()
                assert colors["bg"] is not None
                assert colors["border"] is not None
                assert colors["text"] is not None


class TestTagRender:
    def test_closable_hover_render_no_crash(self, headless_runner):
        """关闭钮悬停/按下圆底渲染不崩溃"""
        from tiny_gui.ui import Window

        t = Tag(text="可关闭", closable=True)
        win = Window(title="T", width=200, height=80, child=t)
        runner = headless_runner(win)
        assert runner.pump_frame() is not None

        t._close_hovered = True
        assert runner.pump_frame() is not None
        t._close_hovered = False
        t._close_pressed = True
        assert runner.pump_frame() is not None

    def test_dark_tag_render_no_crash(self, headless_runner):
        from tiny_gui.ui import Window

        win = Window(title="T", width=200, height=80, child=Tag(text="深色", dark=True))
        runner = headless_runner(win)
        assert runner.pump_frame() is not None
