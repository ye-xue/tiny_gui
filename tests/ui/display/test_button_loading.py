"""Button loading 态测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, Window


def _mount(button, width=320, height=120):
    win = Window(title="t", width=width, height=height, children=[button])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestButtonLoading:
    def test_loading_shows_spinner_and_blocks_click(self):
        clicks = []
        button = Button(text="提交", type="primary", loading=True, on_click=lambda e: clicks.append(True))
        _, runner = _mount(button)
        try:
            assert button.loading is True
            assert button._loading_icon is not None
            assert button._loading_icon.spinning is True
            x, y = button.get_absolute_position()
            runner.click(int(x + button.width / 2), int(y + button.height / 2))
            assert clicks == []
        finally:
            runner.teardown()

    def test_loading_off_restores_clicks(self):
        clicks = []
        button = Button(text="提交", loading=True, on_click=lambda e: clicks.append(True))
        _, runner = _mount(button)
        try:
            button.loading = False
            runner.pump_frame()
            assert button.loading is False
            assert button._loading_icon.spinning is False
            x, y = button.get_absolute_position()
            runner.click(int(x + button.width / 2), int(y + button.height / 2))
            assert clicks == [True]
        finally:
            runner.teardown()

    def test_width_stable_while_loading(self):
        button = Button(text="提交订单", loading=True)
        _, runner = _mount(button)
        try:
            first_width = button.width
            runner.pump_frame()
            runner.pump_frame()
            assert button.width == first_width
        finally:
            runner.teardown()

    def test_loading_does_not_change_disabled_source(self):
        button = Button(text="提交", loading=True)
        assert button.disabled is False
        assert button.enabled is True
        assert button._is_interaction_blocked() is True
