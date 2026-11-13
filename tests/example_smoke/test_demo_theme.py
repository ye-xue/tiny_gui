"""E10c：demo_theme 的自定义主题注册、overrides/components 与切回内置主题。"""

from examples.core import demo_theme
from tiny_gui.core import Color
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.theme import theme_manager
from tiny_gui.ui import Button


def _click(window, runner, text):
    stack = [window]
    while stack:
        node = stack.pop()
        if isinstance(node, Button) and node.text == text:
            node.on_click(None)
            runner.pump_frame()
            return
        stack.extend(getattr(node, "_children", []))
    raise AssertionError(f"button {text!r} not found")


def test_custom_theme_seeds_derivation_and_overrides():
    window = demo_theme.create_demo_window()
    runner = HeadlessRunner(window)
    runner.setup()
    runner.pump_frame()
    try:
        _click(window, runner, "自定义主题（SeedTokens + components）")

        theme = theme_manager.current_theme
        assert theme.name == demo_theme.CUSTOM_THEME_NAME
        assert theme.primary == Color.from_hex("#0EA5E9")
        assert theme.border_radius == 10
        # overrides 是派生后的最终覆盖
        assert theme.border_radius_sm == 8
        assert theme.bg_container == Color.from_hex("#F1F5F9")
        # components 组件级覆盖
        assert theme.components["Button"]["height"] == 38
        assert theme.components["Tag"]["height"] == 24

        _click(window, runner, "内置 light")
        assert theme_manager.current_theme.name == "light"
    finally:
        window.overlay_host.clear()
        window.unmount()
        runner.teardown()
