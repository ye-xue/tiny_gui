"""P1-5: 帧调度旁路收敛测试

覆盖：
- schedule_repaint 防重复：连续调用只产生一个帧定时器
- WM_TIMER 到达后守卫复位、可重新调度
- stop_animation_timer 复位守卫
- show / invalidate_rect / D2DRenderer.invalidate 均为异步（不调用 UpdateWindow）
- WindowsWindow.update 保留为显式同步调试接口
"""

import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32",
    reason="Windows-specific platform tests",
)


def _make_window_stub():
    from tiny_gui.platform.windows.window import WindowsWindow

    win = object.__new__(WindowsWindow)
    win._hwnd = 123
    win._root_component = None
    win._frame_timer_active = False
    win.get_monitor_refresh_rate = lambda: 60  # type: ignore[method-assign]
    return win


class TestScheduleRepaintGuard:
    def test_consecutive_calls_create_single_timer(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        timers = []
        monkeypatch.setattr(
            win_mod.user32, "SetTimer", lambda hwnd, tid, ms, cb: timers.append((tid, ms)) or 1
        )

        win = _make_window_stub()
        win.schedule_repaint()
        win.schedule_repaint()
        win.schedule_repaint()

        assert len(timers) == 1
        assert timers[0][0] == 1

    def test_timer_fire_resets_guard_and_allows_reschedule(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        timers = []
        killed = []
        invalidated = []
        monkeypatch.setattr(
            win_mod.user32, "SetTimer", lambda hwnd, tid, ms, cb: timers.append(tid) or 1
        )
        monkeypatch.setattr(win_mod.user32, "KillTimer", lambda hwnd, tid: killed.append(tid) or 1)
        monkeypatch.setattr(
            win_mod.user32, "InvalidateRect", lambda hwnd, rect, erase: invalidated.append(1) or 1
        )

        win = _make_window_stub()
        win.schedule_repaint()
        assert win._frame_timer_active is True

        # 模拟 WM_TIMER（ANIMATION_TIMER_ID=1）
        win._handle_special_message(0x0113, 1, 0)

        assert killed == [1]
        assert win._frame_timer_active is False
        assert invalidated == [1]

        win.schedule_repaint()
        assert len(timers) == 2

    def test_stop_animation_timer_resets_guard(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        killed = []
        monkeypatch.setattr(win_mod.user32, "SetTimer", lambda hwnd, tid, ms, cb: 1)
        monkeypatch.setattr(win_mod.user32, "KillTimer", lambda hwnd, tid: killed.append(tid) or 1)

        win = _make_window_stub()
        win.schedule_repaint()
        win.stop_animation_timer()

        assert killed == [1]
        assert win._frame_timer_active is False

        # 已停止后再调用为 no-op
        win.stop_animation_timer()
        assert killed == [1]


class TestFramePacerPath:
    """DWM 合成时钟帧节拍（FramePacer）接入路径"""

    class _FakePacer:
        def __init__(self):
            self.calls = []

        def request(self):
            self.calls.append("request")

        def cancel(self):
            self.calls.append("cancel")

        def stop(self):
            self.calls.append("stop")

    def test_schedule_repaint_uses_pacer_and_coalesces(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        timers = []
        monkeypatch.setattr(win_mod.user32, "SetTimer", lambda *a: timers.append(a) or 1)

        win = _make_window_stub()
        win._frame_pacer = self._FakePacer()
        win._frame_pacer_enabled = True

        win.schedule_repaint()
        win.schedule_repaint()
        win.schedule_repaint()

        assert win._frame_pacer.calls == ["request"]  # 防重复：只排定一帧
        assert timers == []  # 不再走 SetTimer

    def test_stop_animation_timer_cancels_pending_request(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        killed = []
        monkeypatch.setattr(win_mod.user32, "KillTimer", lambda hwnd, tid: killed.append(tid) or 1)

        win = _make_window_stub()
        win._frame_pacer = self._FakePacer()
        win._frame_pacer_enabled = True
        win.schedule_repaint()
        win.stop_animation_timer()

        assert win._frame_pacer.calls == ["request", "cancel"]
        assert win._frame_timer_active is False

    def test_frame_message_resets_guard_and_forces_sync_paint(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod
        from tiny_gui.platform.windows.frame_pacer import FRAME_PACER_MESSAGE

        invalidated = []
        updated = []
        monkeypatch.setattr(
            win_mod.user32, "InvalidateRect", lambda hwnd, rect, erase: invalidated.append(hwnd) or 1
        )
        monkeypatch.setattr(win_mod.user32, "UpdateWindow", lambda hwnd: updated.append(hwnd) or 1)

        win = _make_window_stub()
        win._frame_timer_active = True
        win._handle_special_message(FRAME_PACER_MESSAGE, 0, 0)

        assert win._frame_timer_active is False
        assert invalidated == [123]
        assert updated == [123]


class TestAsyncFrameRequests:
    def test_show_does_not_bypass_frame_scheduling(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        calls = []
        monkeypatch.setattr(win_mod.user32, "ShowWindow", lambda hwnd, cmd: calls.append("show") or 1)
        monkeypatch.setattr(win_mod.user32, "UpdateWindow", lambda hwnd: calls.append("update") or 1)

        win = _make_window_stub()
        win.show()

        assert calls == ["show"]

    def test_invalidate_rect_is_async(self, monkeypatch):
        from tiny_gui.platform.windows import window as win_mod

        calls = []
        monkeypatch.setattr(win_mod.user32, "InvalidateRect", lambda hwnd, rect, erase: calls.append("invalidate") or 1)
        monkeypatch.setattr(win_mod.user32, "UpdateWindow", lambda hwnd: calls.append("update") or 1)

        win = _make_window_stub()
        win.invalidate_rect()

        assert calls == ["invalidate"]

    def test_d2d_renderer_invalidate_is_async(self, monkeypatch):
        from tiny_gui.platform.windows import d2d_renderer as renderer_mod

        calls = []
        monkeypatch.setattr(
            renderer_mod.user32, "InvalidateRect", lambda hwnd, rect, erase: calls.append("invalidate") or 1
        )
        monkeypatch.setattr(renderer_mod.user32, "UpdateWindow", lambda hwnd: calls.append("update") or 1)

        renderer = object.__new__(renderer_mod.D2DRenderer)
        renderer.invalidate(321)

        assert calls == ["invalidate"]

    def test_update_method_keeps_explicit_sync_semantics(self, monkeypatch):
        """update() 保留为显式同步调试接口（调用 UpdateWindow）"""
        from tiny_gui.platform.windows import window as win_mod

        calls = []
        monkeypatch.setattr(win_mod.user32, "UpdateWindow", lambda hwnd: calls.append(hwnd) or 1)

        win = _make_window_stub()
        win.update()

        assert calls == [123]
