"""测试 TimerManager 完整功能

使用 ``threading.Event`` 等待定时器触发（替代固定 ``time.sleep``），
触发即返回，避免慢测与竞态。剩余时间测试使用假时钟和假定时器，无真实等待。
"""

import threading

import pytest

import tiny_gui.core.timer_manager as timer_module
from tiny_gui.core.timer_manager import TimerManager


@pytest.fixture
def fake_timer_backend(monkeypatch):
    class FakeClock:
        now = 10.0

    class FakeTimer:
        def __init__(self, interval, function, args):
            self.interval = interval
            self.function = function
            self.args = args
            self.daemon = False
            self.started = False
            self.cancelled = False

        def start(self):
            self.started = True

        def cancel(self):
            self.cancelled = True

        def fire(self):
            assert self.started
            if not self.cancelled:
                self.function(*self.args)

    clock = FakeClock()
    monkeypatch.setattr(timer_module.time, "monotonic", lambda: clock.now)
    monkeypatch.setattr(timer_module.threading, "Timer", FakeTimer)
    return clock, FakeTimer


class TestTimerManager:
    def test_default_state(self):
        tm = TimerManager()
        assert tm._timers == {}
        assert tm._deadlines == {}
        assert tm._interval_holders == {}
        assert tm._timer_id_counter == 0
        assert tm._scheduler is None
        assert tm._scheduler_accepts_priority is False

    def test_set_timer_single_shot(self):
        tm = TimerManager()
        fired = threading.Event()
        timer_id = tm.set_timer(fired.set, 20)
        assert isinstance(timer_id, int)
        assert timer_id > 0
        assert fired.wait(2)

    def test_set_timer_removes_itself_after_fire(self):
        tm = TimerManager()
        fired = threading.Event()
        timer_id = tm.set_timer(fired.set, 20)
        assert timer_id in tm._timers
        assert fired.wait(2)
        assert timer_id not in tm._timers

    def test_kill_timer_cancels_future_execution(self):
        tm = TimerManager()
        fired = threading.Event()
        timer_id = tm.set_timer(fired.set, 200)
        tm.kill_timer(timer_id)
        assert not fired.wait(0.3)

    def test_kill_timer_nonexistent(self):
        tm = TimerManager()
        tm.kill_timer(999)

    def test_get_active_timer_count(self):
        tm = TimerManager()
        assert tm.get_active_timer_count() == 0
        tm.set_timer(lambda: None, 5000)
        assert tm.get_active_timer_count() == 1
        tm.set_timer(lambda: None, 5000)
        assert tm.get_active_timer_count() == 2
        tm.clear_all_timers()

    def test_clear_all_timers(self):
        tm = TimerManager()
        tm.set_timer(lambda: None, 5000)
        tm.set_timer(lambda: None, 5000)
        assert tm.get_active_timer_count() == 2
        tm.clear_all_timers()
        assert tm.get_active_timer_count() == 0

    def test_set_interval_repeats(self):
        tm = TimerManager()
        ticks = []
        second_tick = threading.Event()

        def tick():
            ticks.append(1)
            if len(ticks) >= 2:
                second_tick.set()

        timer_id = tm.set_interval(tick, 20)
        try:
            assert second_tick.wait(2)
        finally:
            tm.kill_timer(timer_id)
        assert len(ticks) >= 2

    def test_set_interval_kill_stops(self):
        tm = TimerManager()
        fired = []
        first_tick = threading.Event()
        after_kill = threading.Event()

        def tick():
            fired.append(1)
            if len(fired) == 1:
                first_tick.set()
            after_kill.set()

        timer_id = tm.set_interval(tick, 20)
        assert first_tick.wait(2)
        tm.kill_timer(timer_id)
        count_before = len(fired)
        after_kill.clear()
        # 允许最多 1 次已在途的竞态触发
        after_kill.wait(0.2)
        assert len(fired) <= count_before + 1

    def test_set_interval_registered_in_holders(self):
        tm = TimerManager()
        timer_id = tm.set_interval(lambda: None, 10000)
        assert timer_id in tm._interval_holders
        tm.kill_timer(timer_id)
        assert timer_id not in tm._interval_holders

    def test_scheduler_called_instead_of_direct(self):
        tm = TimerManager()
        scheduled = []
        scheduled_event = threading.Event()

        def scheduler(cb):
            scheduled.append(cb)
            scheduled_event.set()

        tm.set_scheduler(scheduler)
        tm.set_timer(lambda: None, 20)
        assert scheduled_event.wait(2)
        assert len(scheduled) == 1

    def test_scheduler_with_priority(self):
        tm = TimerManager()
        scheduled_priorities = []
        scheduled_event = threading.Event()

        def scheduler(cb, priority=None):
            scheduled_priorities.append(priority)
            scheduled_event.set()

        tm.set_scheduler(scheduler)
        tm.set_timer(lambda: None, 20, priority="high")
        assert scheduled_event.wait(2)
        assert "high" in scheduled_priorities

    def test_clear_scheduler(self):
        tm = TimerManager()

        def scheduler(cb, priority=None):
            pass

        tm.set_scheduler(scheduler)
        assert tm._scheduler is not None
        assert tm._scheduler_accepts_priority is True
        tm.clear_scheduler()
        assert tm._scheduler is None
        assert tm._scheduler_accepts_priority is False

    def test_set_scheduler_replaces_priority_capability(self):
        tm = TimerManager()
        calls = []
        fired = threading.Event()

        def priority_scheduler(cb, priority=None):
            calls.append("old")
            fired.set()

        def plain_scheduler(cb):
            calls.append("new")
            fired.set()

        tm.set_scheduler(priority_scheduler)
        tm.set_scheduler(plain_scheduler)
        assert tm._scheduler_accepts_priority is False
        tm.set_timer(lambda: None, 20, priority="high")
        assert fired.wait(2)
        assert calls == ["new"], "替换后的普通调度器不应把回调留给旧优先级调度器"

    @staticmethod
    def _raise_after(event):
        event.set()
        raise RuntimeError("boom")

    def test_callback_exception_does_not_crash(self):
        tm = TimerManager()
        fired = threading.Event()
        tm.set_timer(lambda: self._raise_after(fired), 20)
        assert fired.wait(2)

    def test_callback_exception_in_direct_mode(self):
        tm = TimerManager()
        fired = threading.Event()
        tm.set_timer(lambda: self._raise_after(fired), 20)
        assert fired.wait(2)

    def test_scheduler_exception_handled(self):
        tm = TimerManager()
        fired = threading.Event()

        def bad_scheduler(cb):
            fired.set()
            raise RuntimeError("scheduler boom")

        tm.set_scheduler(bad_scheduler)
        tm.set_timer(lambda: None, 20)
        assert fired.wait(2)

    @staticmethod
    def _queued_wrapper(tm, timer_id):
        """取 interval 底层已排队的 wrapper（模拟定时器到期后投递到主线程的回调）"""
        return tm._timers[timer_id].args[1]

    def test_clear_all_timers_neutralizes_queued_interval_wrapper(self):
        tm = TimerManager()
        fired = []
        timer_id = tm.set_interval(lambda: fired.append("tick"), 10_000)
        wrapper = self._queued_wrapper(tm, timer_id)

        tm.clear_all_timers()
        wrapper()

        assert fired == [], "清空后已排队的 wrapper 不应执行回调"
        assert tm.get_active_timer_count() == 0, "wrapper 不应重新排期"
        assert tm._interval_holders == {}

    def test_kill_timer_neutralizes_queued_interval_wrapper(self):
        tm = TimerManager()
        fired = []
        timer_id = tm.set_interval(lambda: fired.append("tick"), 10_000)
        wrapper = self._queued_wrapper(tm, timer_id)

        tm.kill_timer(timer_id)
        wrapper()

        assert fired == [], "kill 后已排队的 wrapper 不应执行回调"
        assert tm.get_active_timer_count() == 0, "kill 后整个间隔链不应复活"
        assert tm._interval_holders == {}

    def test_clear_all_timers_stops_every_interval_chain(self):
        tm = TimerManager()
        fired = []
        wrappers = []
        for _ in range(3):
            timer_id = tm.set_interval(lambda: fired.append("tick"), 10_000)
            wrappers.append(self._queued_wrapper(tm, timer_id))

        tm.clear_all_timers()
        for wrapper in wrappers:
            wrapper()

        assert fired == []
        assert tm.get_active_timer_count() == 0

    def test_timer_id_increments(self):
        tm = TimerManager()
        id1 = tm.set_timer(lambda: None, 5000)
        id2 = tm.set_timer(lambda: None, 5000)
        tm.kill_timer(id1)
        tm.kill_timer(id2)
        assert id2 > id1


class TestRemainingTime:
    def test_unknown_timer(self, fake_timer_backend):
        tm = TimerManager()
        assert tm.get_remaining_time_ms(999) is None
        assert tm._timers == {}
        assert tm._deadlines == {}

    def test_countdown_rounds_up(self, fake_timer_backend):
        clock, _ = fake_timer_backend
        tm = TimerManager()
        timer_id = tm.set_timer(lambda: None, 1000)
        timer = tm._timers[timer_id]
        assert timer.started
        assert timer.daemon
        assert timer.interval == 1.0
        assert tm._deadlines[timer_id] == 11.0

        for now, expected in [(10.0, 1000), (10.25, 750), (10.5005, 500), (10.9995, 1)]:
            clock.now = now
            remaining = tm.get_remaining_time_ms(timer_id)
            assert isinstance(remaining, int)
            assert remaining == expected
            assert remaining >= 0

    def test_cancel_removes_deadline(self, fake_timer_backend):
        tm = TimerManager()
        fired = []
        timer_id = tm.set_timer(lambda: fired.append("tick"), 1000)
        timer = tm._timers[timer_id]

        tm.kill_timer(timer_id)
        tm.kill_timer(timer_id)
        assert timer.cancelled
        assert tm.get_remaining_time_ms(timer_id) is None
        assert tm._timers == {}
        assert tm._deadlines == {}
        timer.fire()
        assert fired == []

    @pytest.mark.parametrize("now", [11.0, 11.25])
    def test_expiry_before_callback_removes_deadline(self, fake_timer_backend, now):
        clock, _ = fake_timer_backend
        tm = TimerManager()
        scheduled = []
        fired = []
        tm.set_scheduler(scheduled.append)
        timer_id = tm.set_timer(lambda: fired.append("tick"), 1000)
        timer = tm._timers[timer_id]

        # 后台线程尚未投递回调，单调时钟已到期时也应返回 None。
        clock.now = now
        assert tm.get_remaining_time_ms(timer_id) is None
        assert tm.get_active_timer_count() == 1
        timer.fire()
        assert tm._timers == {}
        assert tm._deadlines == {}
        assert tm.get_remaining_time_ms(timer_id) is None
        assert fired == []
        assert len(scheduled) == 1
        scheduled[0]()
        assert fired == ["tick"]

    def test_zero_delay_registers_before_start(self, fake_timer_backend, monkeypatch):
        clock, timer_type = fake_timer_backend
        tm = TimerManager()
        fired = []

        def start(timer):
            timer.started = True
            timer_id = timer.args[0]
            assert tm._timers[timer_id] is timer
            assert tm._deadlines[timer_id] == clock.now
            assert tm.get_remaining_time_ms(timer_id) is None
            timer.fire()

        monkeypatch.setattr(timer_type, "start", start)
        timer_id = tm.set_timer(lambda: fired.append("tick"), 0)
        assert fired == ["tick"]
        assert tm.get_remaining_time_ms(timer_id) is None
        assert tm._timers == {}
        assert tm._deadlines == {}

    @pytest.mark.parametrize("fire_first", [False, True])
    def test_cancel_interval_removes_current_deadline(self, fake_timer_backend, fire_first):
        clock, _ = fake_timer_backend
        tm = TimerManager()
        initial_id = tm.set_interval(lambda: None, 1000)
        if fire_first:
            clock.now = 11.0
            tm._timers[initial_id].fire()
            assert initial_id not in tm._timers
            assert initial_id not in tm._deadlines

        current_id = tm._interval_holders[initial_id][0]
        timer = tm._timers[current_id]
        assert tm.get_remaining_time_ms(current_id) == 1000
        tm.kill_timer(initial_id)
        assert timer.cancelled
        assert tm.get_remaining_time_ms(initial_id) is None
        assert tm.get_remaining_time_ms(current_id) is None
        assert tm._timers == {}
        assert tm._deadlines == {}
        assert tm._interval_holders == {}

    def test_clear_all_removes_all_deadlines(self, fake_timer_backend):
        tm = TimerManager()
        fired = []
        tm.set_timer(lambda: fired.append("single"), 1000)
        tm.set_timer(lambda: fired.append("single"), 2000)
        tm.set_interval(lambda: fired.append("interval"), 3000)
        timers = dict(tm._timers)
        assert len(tm._deadlines) == 3

        tm.clear_all_timers()
        assert tm._timers == {}
        assert tm._deadlines == {}
        assert tm._interval_holders == {}
        for timer_id, timer in timers.items():
            assert timer.cancelled
            assert tm.get_remaining_time_ms(timer_id) is None
            timer.fire()
        assert fired == []
        assert tm._timers == {}
        assert tm._deadlines == {}
