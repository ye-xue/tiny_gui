"""动效关闭时 loading 指示器静态化（审计 §9.2 reduced / off 档位）。

reduced / off 下 loading 显示**静态指示器**且不注册帧循环（零动画帧、省电）；
恢复 full 不自动补播（由用户后续交互触发的新加载再走完整动画）。
"""

import pytest

from tiny_gui.ui import Spin, Window
from tiny_gui.ui.motion import reset_motion_state, set_motion_tier


@pytest.fixture(autouse=True)
def _clean_motion():
    reset_motion_state()
    yield
    reset_motion_state()


def _mounted_spin(headless_runner, spinning=True):
    spin = Spin(spinning=spinning)
    win = Window(title="t", width=200, height=120, child=spin)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner, spin


def test_spin_full_tier_registers_animation(headless_runner):
    """基线：full 档位下独立 Spin 注册帧循环。"""
    win, runner, spin = _mounted_spin(headless_runner)
    assert spin.is_animation_active() is True
    assert win.animation_manager.has_active_animations() is True


@pytest.mark.parametrize("tier", ["reduced", "off"])
def test_spin_static_without_frames_when_motion_disabled(headless_runner, tier):
    set_motion_tier(tier)
    win, runner, spin = _mounted_spin(headless_runner)
    assert spin.is_animation_active() is False
    assert win.animation_manager._animatables == []
    assert win.animation_manager.has_active_animations() is False
    # 静态指示器仍然绘制（加载状态可见）
    ctx = runner.pump_frame()
    assert ctx.method_count("draw_arc") + ctx.method_count("draw_rectangle") > 0


def test_spinning_toggle_under_reduced_never_registers(headless_runner):
    set_motion_tier("reduced")
    win = Window(title="t", width=200, height=120)
    runner = headless_runner(win)
    spin = Spin(spinning=False)
    win.add_child(spin)
    runner.pump_frame()
    spin.spinning = True
    runner.pump_frame()
    spin.spinning = False
    runner.pump_frame()
    assert win.animation_manager._animatables == []
