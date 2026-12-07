"""demo_complete 回归：路由页内容、页面滚动与表单回调签名。

覆盖四类实际使用问题：
1. 系统设置等长页面必须可滚动，底部内容能进入视口；
2. Select.on_change 回调契约是 ``(value, option)``；
3. Button 便捷回调接收原生 Event，无参处理器必须用 lambda 包裹；
4. 关于页 TimelineItem 使用 ``color=``（不是 ``type=``），页面不能空白。
"""

import logging

import pytest

from examples import demo_complete
from tiny_gui.core.events import EventType
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Button, ListView, RouterView, Select, Switch, Timeline

PAGES = [
    ("/", demo_complete.HomePage),
    ("/dashboard", demo_complete.DashboardPage),
    ("/users", demo_complete.UsersPage),
    ("/settings", demo_complete.SettingsPage),
    ("/form", demo_complete.FormPage),
    ("/about", demo_complete.AboutPage),
]


def _find(root, cls):
    result = []

    def walk(component):
        if isinstance(component, cls):
            result.append(component)
        for child in component.all_children:
            walk(child)

    walk(root)
    return result


def _find_button(page, text):
    for button in _find(page, Button):
        if button.text == text:
            return button
    raise AssertionError(f"未找到按钮 {text!r}")


def _scroll_to_bottom(page, runner):
    lists = _find(page, ListView)
    assert lists, "页面应使用 ListView 承载可滚动内容"
    scroll = lists[0]
    scroll.scroll_offset = scroll.max_scroll
    scroll.request_layout()
    runner.pump_frame()
    return scroll


def _click(runner, component):
    x, y = component.get_absolute_position()
    runner.click(int(x + component.width / 2), int(y + component.height / 2))


def _warnings(caplog):
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.WARNING and "[BACKGROUND]" not in record.getMessage()
    ]


@pytest.fixture
def demo():
    window = demo_complete.create_app()
    runner = HeadlessRunner(window)
    runner.setup()
    runner.pump_frame()

    router_view = _find(window, RouterView)[0]

    def navigate(path):
        window._router.push(path)
        window.event_loop.process_events()
        runner.pump_frame()
        page = router_view.current_component
        assert page is not None, f"路由 {path} 未渲染页面"
        return page

    yield window, runner, navigate

    runner.teardown()
    window.overlay_host.clear()
    window.unmount()


@pytest.mark.parametrize("path,page_type", PAGES)
def test_every_route_renders_page(path, page_type, demo, caplog):
    _, _, navigate = demo
    caplog.clear()

    page = navigate(path)

    assert isinstance(page, page_type)
    assert page.width > 0 and page.height > 0
    assert _warnings(caplog) == []


def test_settings_page_scrolls_to_bottom(demo):
    _, runner, navigate = demo
    page = navigate("/settings")

    scroll = _find(page, ListView)[0]
    assert scroll.max_scroll > 0, "系统设置页内容超过视口时必须可滚动"

    x, y = scroll.get_absolute_position()
    runner.dispatch_mouse(
        EventType.MOUSE_WHEEL,
        int(x + scroll.width / 2),
        int(y + scroll.height / 2),
        wheel_delta=-120,
    )
    runner.pump_frame()
    assert scroll.scroll_offset > 0

    _scroll_to_bottom(page, runner)
    save = _find_button(page, "保存设置")
    _, button_y = save.get_absolute_position()
    assert 0 <= button_y < page.height, "滚动到底后保存按钮应进入视口"


def test_about_page_renders_timeline(demo):
    _, _, navigate = demo
    page = navigate("/about")

    timelines = _find(page, Timeline)
    assert len(timelines) == 1
    assert len(timelines[0].items) == 5
    assert timelines[0].width > 0 and timelines[0].height > 0


def test_select_on_change_receives_value_and_option(demo):
    _, _, navigate = demo

    settings = navigate("/settings")
    language = _find(settings, Select)[0]
    assert language.options[1].label == "English (US)"
    language._select_option(language.options[1])
    assert language.value == "en-US"
    assert settings._lang == "en-US"

    form = navigate("/form")
    city = form._city_select
    city._select_option(city.options[1])
    assert city.value == "上海"
    assert form._form_data["city"] == "上海"

    # 可搜索 Select 同样使用两参数回调
    searchable = next(select for select in _find(form, Select) if select is not city)
    searchable._select_option(searchable.options[0])
    assert searchable.value == "北京"


def test_form_action_buttons_dispatch(demo, caplog):
    _, runner, navigate = demo
    page = navigate("/form")

    page._username_input.value = "临时用户"
    page._city_select.value = "上海"
    _scroll_to_bottom(page, runner)

    for text in ("保存表单", "重置表单"):
        caplog.clear()
        _click(runner, _find_button(page, text))
        page.get_root_window().event_loop.process_events()
        runner.pump_frame()
        assert _warnings(caplog) == [], f"{text} 点击后出现异常日志"

    assert page._form_data["username"] == ""
    assert page._form_data["city"] is None
    assert page._username_input.value == ""
    assert page._city_select.value is None


@pytest.mark.parametrize(
    "path,label",
    [
        ("/dashboard", "刷新数据"),
        ("/settings", "保存设置"),
        ("/about", "GitHub"),
    ],
)
def test_bottom_buttons_dispatch_event(path, label, demo, caplog):
    _, runner, navigate = demo
    page = navigate(path)
    _scroll_to_bottom(page, runner)

    caplog.clear()
    _click(runner, _find_button(page, label))
    page.get_root_window().event_loop.process_events()
    runner.pump_frame()

    assert _warnings(caplog) == [], f"{label} 点击后出现异常日志"


def test_settings_switch_animates_after_theme_change(demo):
    """切主题重建子树后 Switch 仍必须滑动（历史 bug：只变色不滑动）。

    Card 在 ``_on_theme_changed`` 里 ``replace_child`` 换 root：页内 Switch 会
    走 unmount → mount 复用同一实例。若过渡基元在 unmount 时摘掉 listener 且
    复挂载不接回，controller 仍逐帧推进、进度却冻结在旧值——用户看到"点了没
    反应"，而 on_change 日志照常输出（图一/图二现象差异的根因）。
    """
    import time

    _, runner, navigate = demo
    page = navigate("/settings")

    switches = _find(page, Switch)
    assert len(switches) >= 3
    theme_switch = switches[0]

    def settle(frames: int = 12) -> None:
        for _ in range(frames):
            time.sleep(0.03)  # pump_frame 的 delta 依赖墙钟，单帧推不满 0.2s
            runner.pump_frame()

    def toggle_and_measure(switch) -> float:
        before = switch._position.value
        switch._toggle()
        settle()
        return abs(switch._position.value - before)

    # 1. 首次点击「暗色主题」：切主题 → Card 重建子树
    moved = toggle_and_measure(theme_switch)
    assert moved > 0.9, f"切主题后开关滑块未移动（位移 {moved:.3f}）"

    # 2. 重建后再次点击同一切换件：仍必须滑动
    moved = toggle_and_measure(theme_switch)
    assert moved > 0.9, f"主题重建后开关滑块未移动（位移 {moved:.3f}）"

    # 3. 同页其余开关（未触发重建）同样不受影响
    for switch in switches[1:]:
        moved = toggle_and_measure(switch)
        assert moved > 0.9, f"{type(switch).__name__} 滑块未移动（位移 {moved:.3f}）"
