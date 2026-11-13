"""Button icon / block / href 测试。"""

import tiny_gui.platform as platform_module
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, ComponentSize, Window
from tiny_gui.ui.display.icons import Search
from tiny_gui.ui.enums import ButtonVariant


def _mount(button, width=400, height=160):
    win = Window(title="t", width=width, height=height, children=[button])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestButtonIcon:
    def test_icon_slot_adds_child_and_width(self):
        plain = Button(text="搜索")
        with_icon = Button(text="搜索", icon=Search(size=14))
        assert with_icon.icon is not None
        assert with_icon.icon.parent is with_icon
        assert len(with_icon.children) == 1
        assert with_icon.get_preferred_size()[0] > plain.get_preferred_size()[0]

    def test_icon_replaced(self):
        old = Search(size=14)
        button = Button(text="搜索", icon=old)
        new = Search(size=16)
        button.icon = new
        assert button.icon is new
        assert old.parent is None
        assert new.parent is button

    def test_icon_rejected_non_component(self):
        try:
            Button(text="x", icon="not-a-component")
        except TypeError:
            pass
        else:  # pragma: no cover
            raise AssertionError("非 Component icon 应抛 TypeError")

    def test_icon_renders_without_error(self):
        button = Button(text="搜索", icon=Search(size=14))
        _, runner = _mount(button)
        try:
            ctx = runner.pump_frame()
            assert "搜索" in ctx.texts()
        finally:
            runner.teardown()


class TestButtonBlock:
    def test_block_fills_constraint_width(self):
        button = Button(text="保存", block=True)
        _, runner = _mount(button, width=420)
        try:
            assert button.width == 420
        finally:
            runner.teardown()

    def test_non_block_uses_content_width(self):
        button = Button(text="保存")
        _, runner = _mount(button, width=420)
        try:
            assert button.width < 420
        finally:
            runner.teardown()


class TestButtonHref:
    def test_href_uses_link_style(self):
        button = Button(text="文档", href="https://example.com")
        assert button.href == "https://example.com"
        assert button.effective_variant is ButtonVariant.TEXT
        assert button.effective_color_token.value == "primary"

    def test_href_click_opens_url(self, monkeypatch):
        calls = []

        class FakeSystem:
            def open_url(self, url):
                calls.append(url)
                return True

        monkeypatch.setattr(platform_module, "get_system", lambda: FakeSystem())
        button = Button(text="文档", href="https://example.com")
        _, runner = _mount(button)
        try:
            x, y = button.get_absolute_position()
            runner.click(int(x + button.width / 2), int(y + button.height / 2))
            assert calls == ["https://example.com"]
        finally:
            runner.teardown()

    def test_href_not_opened_when_disabled(self, monkeypatch):
        calls = []

        class FakeSystem:
            def open_url(self, url):
                calls.append(url)
                return True

        monkeypatch.setattr(platform_module, "get_system", lambda: FakeSystem())
        button = Button(text="文档", href="https://example.com", disabled=True)
        _, runner = _mount(button)
        try:
            button._handle_href_click(None)
            assert calls == []
        finally:
            runner.teardown()

    def test_href_with_custom_icon_and_size(self):
        button = Button(text="下载", href="https://example.com", icon=Search(size=12), size=ComponentSize.SMALL)
        assert button.size is ComponentSize.SMALL
        assert button.icon is not None
