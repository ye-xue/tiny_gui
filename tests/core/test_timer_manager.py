"""测试 TimerManager 完整功能"""

import time

from tiny_gui.core.timer_manager import TimerManager


class TestTimerManager:
    def test_default_state(self):
        tm = TimerManager()
        assert tm._timers == {}
        assert tm._interval_holders == {}
        assert tm._timer_id_counter == 0
        assert tm._scheduler is None
        assert tm._scheduler_with_priority is None

    def test_set_timer_single_shot(self):
        tm = TimerManager()
        results = []
        timer_id = tm.set_timer(lambda: results.append("fired"), 50)
        assert isinstance(timer_id, int)
        assert timer_id > 0
        time.sleep(0.15)
        assert results == ["fired"]

    def test_set_timer_removes_itself_after_fire(self):
        tm = TimerManager()
        timer_id = tm.set_timer(lambda: None, 50)
        assert timer_id in tm._timers
        time.sleep(0.15)
        assert timer_id not in tm._timers

    def test_kill_timer_cancels_future_execution(self):
        tm = TimerManager()
        results = []
        timer_id = tm.set_timer(lambda: results.append("should not fire"), 200)
        tm.kill_timer(timer_id)
        time.sleep(0.3)
        assert results == []

    def test_kill_timer_nonexistent(self):
        tm = TimerManager()
        tm.kill_timer(999)

    def test_get_active_timer_count(self):
        tm = TimerManager()
        assert tm.get_active_timer_count() == 0
        tm.set_timer(lambda: None, 500)
        assert tm.get_active_timer_count() == 1
        tm.set_timer(lambda: None, 500)
        assert tm.get_active_timer_count() == 2

    def test_clear_all_timers(self):
        tm = TimerManager()
        tm.set_timer(lambda: None, 500)
        tm.set_timer(lambda: None, 500)
        assert tm.get_active_timer_count() == 2
        tm.clear_all_timers()
        assert tm.get_active_timer_count() == 0

    def test_set_interval_repeats(self):
        tm = TimerManager()
        results = []
        timer_id = tm.set_interval(lambda: results.append("tick"), 50)
        time.sleep(0.2)
        assert len(results) >= 2
        tm.kill_timer(timer_id)

    def test_set_interval_kill_stops(self):
        tm = TimerManager()
        results = []
        timer_id = tm.set_interval(lambda: results.append("tick"), 50)
        time.sleep(0.15)
        count_before = len(results)
        tm.kill_timer(timer_id)
        time.sleep(0.15)
        # kill 后不应再持续触发，允许最多多 1 次竞态触发
        assert len(results) <= count_before + 1

    def test_set_interval_registered_in_holders(self):
        tm = TimerManager()
        timer_id = tm.set_interval(lambda: None, 100)
        assert timer_id in tm._interval_holders
        tm.kill_timer(timer_id)
        assert timer_id not in tm._interval_holders

    def test_scheduler_called_instead_of_direct(self):
        tm = TimerManager()
        scheduled = []
        tm.set_scheduler(lambda cb: scheduled.append(cb))
        tm.set_timer(lambda: None, 50)
        time.sleep(0.15)
        assert len(scheduled) == 1

    def test_scheduler_with_priority(self):
        tm = TimerManager()
        scheduled_cbs = []

        def scheduler(cb, priority=None):
            scheduled_cbs.append(priority)

        tm.set_scheduler(scheduler)
        tm.set_timer(lambda: None, 50, priority="high")
        time.sleep(0.15)
        assert "high" in scheduled_cbs

    def test_clear_scheduler(self):
        tm = TimerManager()
        tm.set_scheduler(lambda cb: None)
        assert tm._scheduler is not None
        tm.clear_scheduler()
        assert tm._scheduler is None

    def test_callback_exception_does_not_crash(self):
        tm = TimerManager()
        tm.set_timer(lambda: (_ for _ in ()).throw(RuntimeError("boom")), 50)
        time.sleep(0.15)

    def test_callback_exception_in_direct_mode(self):
        tm = TimerManager()
        tm.set_timer(lambda: (_ for _ in ()).throw(RuntimeError("boom")), 50)
        time.sleep(0.15)

    def test_scheduler_exception_handled(self):
        tm = TimerManager()

        def bad_scheduler(cb):
            raise RuntimeError("scheduler boom")

        tm.set_scheduler(bad_scheduler)
        tm.set_timer(lambda: None, 50)
        time.sleep(0.15)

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
        id1 = tm.set_timer(lambda: None, 500)
        id2 = tm.set_timer(lambda: None, 500)
        tm.kill_timer(id1)
        tm.kill_timer(id2)
        assert id2 > id1
