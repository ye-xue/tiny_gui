"""动效关闭时 Progress 静态化（审计 §9.2 reduced / off 档位）。"""

import pytest

from tiny_gui.ui import Progress, Window
from tiny_gui.ui.motion import reset_motion_state, set_motion_tier


@pytest.fixture(autouse=True)
def _clean_motion():
    reset_motion_state()
    yield
    reset_motion_state()


def _mount(headless_runner, child):
    win = Window(title="t", width=320, height=160, child=child)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


@pytest.mark.parametrize("tier", ["reduced", "off"])
def test_indeterminate_progress_static_when_motion_disabled(headless_runner, tier):
    set_motion_tier(tier)
    progress = Progress(indeterminate=True)
    win, runner = _mount(headless_runner, progress)
    assert progress.is_animation_active() is False
    assert win.animation_manager._animatables == []
    assert win.animation_manager.has_active_animations() is False
    # 静态指示块仍然绘制（不确定态可见）
    ctx = runner.pump_frame()
    assert ctx.method_count("draw_rectangle") > 0


def test_indeterminate_progress_animates_when_full(headless_runner):
    progress = Progress(indeterminate=True)
    win, runner = _mount(headless_runner, progress)
    assert progress.is_animation_active() is True
    assert win.animation_manager.has_active_animations() is True


def test_determinate_percent_snaps_when_motion_disabled(headless_runner):
    set_motion_tier("reduced")
    progress = Progress(percent=10)
    win, runner = _mount(headless_runner, progress)
    progress.percent = 80
    runner.pump_frame()
    assert progress._display_percent == pytest.approx(80.0)
    assert win.animation_manager.has_active_animations() is False
