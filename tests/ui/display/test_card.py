from tiny_gui.ui import BoxConstraints, Card, Text


class TestCard:
    def test_default(self):
        c = Card()
        assert c.header == ""
        assert c.sub_header == ""
        assert c.shadow is True

    def test_with_header(self):
        c = Card(header="卡片标题")
        assert c.header == "卡片标题"

    def test_with_sub_header(self):
        c = Card(header="标题", sub_header="副标题")
        assert c.sub_header == "副标题"

    def test_with_child(self):
        child = Text(text="内容")
        c = Card(header="标题", child=child)
        assert len(c.children) > 0

    def test_no_shadow(self):
        c = Card(shadow=False)
        assert c.shadow is False

    def test_layout_with_child(self):
        child = Text(text="内容")
        c = Card(header="标题", child=child, padding=0)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_without_child(self):
        c = Card(header="标题")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_header_setter(self):
        c = Card(header="旧标题")
        c.header = "新标题"
        assert c.header == "新标题"

    def test_shadow_setter(self):
        c = Card(shadow=True)
        c.shadow = False
        assert c.shadow is False


class TestCardThemeSnapshot:
    """主题快照收口（T4.4）：构造后/卸载期间切主题，挂载后颜色仍正确。"""

    @staticmethod
    def _register_theme():
        from tiny_gui.theme import SeedTokens, Theme, theme_manager

        name = "_card_theme_test"
        theme_manager.register(
            Theme(SeedTokens(name=name, is_dark=True, color_bg_base="#101010", color_text_base="#FFFFFF"))
        )
        return name

    def test_mount_after_theme_switch_uses_new_theme(self):
        from tiny_gui.theme import theme_manager

        c = Card(header="标题")
        name = self._register_theme()
        original = theme_manager.current_theme.name
        try:
            theme_manager.set_theme(name)
            c.mount()
            assert c._root.bg_color == theme_manager.current_theme.bg_container
        finally:
            c.unmount()
            theme_manager.set_theme(original)

    def test_mounted_theme_switch_rebuilds_colors(self):
        from tiny_gui.theme import theme_manager

        c = Card(header="标题")
        c.mount()
        original = theme_manager.current_theme.name
        name = self._register_theme()
        try:
            theme_manager.set_theme(name)
            assert c._root.bg_color == theme_manager.current_theme.bg_container
            theme_manager.set_theme(original)
            assert c._root.bg_color == theme_manager.current_theme.bg_container
        finally:
            c.unmount()
            theme_manager.set_theme(original)

    def test_remount_after_unmounted_theme_switch_uses_new_theme(self):
        from tiny_gui.theme import theme_manager

        c = Card(header="标题")
        c.mount()
        c.unmount()
        original = theme_manager.current_theme.name
        name = self._register_theme()
        try:
            theme_manager.set_theme(name)
            c.mount()
            assert c._root.bg_color == theme_manager.current_theme.bg_container
        finally:
            c.unmount()
            theme_manager.set_theme(original)
