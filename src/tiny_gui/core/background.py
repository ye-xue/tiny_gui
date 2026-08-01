import threading
from typing import Any, Callable, Optional, TypeVar

from .event_loop import EventLoop, TaskPriority
from .logger import logger

T = TypeVar("T")


class BackgroundTask:
    """
    后台任务句柄

    由 run_in_background() 返回，可用于取消任务或查询状态。

    状态流转：
        PENDING → RUNNING → COMPLETED
                 └──→ CANCELLED
                 └──→ FAILED
    """

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"

    def __init__(self):
        self._state = self.PENDING
        self._result: Any = None
        self._error: Optional[BaseException] = None
        self._thread: Optional[threading.Thread] = None
        self._cancel_event = threading.Event()

    @property
    def state(self) -> str:
        return self._state

    @property
    def result(self) -> Any:
        if self._state != self.COMPLETED:
            raise RuntimeError(f"Task is {self._state}, not COMPLETED")
        return self._result

    @property
    def error(self) -> Optional[BaseException]:
        return self._error

    @property
    def is_done(self) -> bool:
        return self._state in (self.COMPLETED, self.CANCELLED, self.FAILED)

    def cancel(self):
        """
        请求取消任务

        注意：这不会强制中断线程（Python 没有安全的线程中断机制），
        而是设置取消标志。被取消的函数可以通过 is_cancelled() 检查
        并主动退出。如果后台函数不检查取消标志，它仍会执行完毕，
        但 on_complete 不会被调用。
        """
        if self._state in (self.PENDING, self.RUNNING):
            self._cancel_event.set()
            if self._state == self.PENDING:
                self._state = self.CANCELLED
            logger.debug("[BACKGROUND] Cancel requested for task")

    def is_cancelled(self) -> bool:
        """
        后台函数可以调用此方法检查是否被取消

        用法：
            def long_task(task):
                for item in large_list:
                    if task.is_cancelled():
                        return None
                    process(item)
                return result

            task = run_in_background(lambda t: long_task(t), pass_task=True)
        """
        return self._cancel_event.is_set()


def run_in_background(
    fn: Callable[..., T],
    on_complete: Optional[Callable[[T], None]] = None,
    on_error: Optional[Callable[[BaseException], None]] = None,
    event_loop: Optional[EventLoop] = None,
    priority: TaskPriority = TaskPriority.NORMAL,
    pass_task: bool = False,
    daemon: bool = True,
) -> BackgroundTask:
    """
    在后台线程执行耗时函数，完成后将回调投递到主线程事件循环

    这是 Tiny GUI 的"Web Worker"——后台线程执行耗时操作，
    结果通过事件循环安全地回到主线程更新 UI。

    Args:
        fn: 要在后台执行的函数。如果 pass_task=True，签名为 fn(task)，
            否则签名为 fn() -> result
        on_complete: 成功回调，在主线程执行，接收 fn 的返回值
        on_error: 错误回调，在主线程执行，接收异常对象
        event_loop: 目标事件循环。None 时默认使用当前 Window 的 event_loop
                    （单窗口架构，见 core.current_window）。尚未创建 Window 时
                    必须显式传入
        priority: 回调在事件循环中的优先级，默认 NORMAL
        pass_task: 是否将 BackgroundTask 传递给 fn，用于支持取消检查
        daemon: 后台线程是否为守护线程（默认 True，主程序退出时自动结束）

    Returns:
        BackgroundTask 实例，可用于取消任务或查询状态

    基本用法：
        from tiny_gui.core import run_in_background

        def on_click():
            run_in_background(
                fn=lambda: requests.get(url).json(),
                on_complete=lambda data: update_ui(data)
            )

    带错误处理：
        run_in_background(
            fn=fetch_data,
            on_complete=update_ui,
            on_error=lambda e: show_error(str(e))
        )

    支持取消：
        def long_task(task):
            results = []
            for item in large_list:
                if task.is_cancelled():
                    return None
                results.append(process(item))
            return results

        task = run_in_background(
            fn=lambda t: long_task(t),
            on_complete=update_ui,
            pass_task=True
        )
        # 用户点击取消按钮时
        task.cancel()

    多线程场景：
        # 多窗口/自定义事件循环：显式传入
        run_in_background(
            fn=fetch_data,
            on_complete=update_ui,
            event_loop=self.event_loop
        )
    """
    loop = event_loop
    if loop is None:
        # ✅ 单窗口架构：默认使用当前 Window 的 event_loop
        from .current_window import get_current_window

        window = get_current_window()
        if window is not None:
            loop = getattr(window, "event_loop", None)
    if loop is None:
        raise RuntimeError(
            "no event_loop available; pass event_loop= explicitly "
            "or create a Window first (its event_loop is used by default)"
        )
    task = BackgroundTask()

    def _make_deliver_result(cb, res, ev_loop, prio):
        captured_res = res

        def _deliver():
            cb(captured_res)

        ev_loop.post_event(_deliver, prio)

    def _make_deliver_error(cb, exc, ev_loop, prio):
        captured_exc = exc

        def _deliver():
            cb(captured_exc)

        ev_loop.post_event(_deliver, prio)

    def _make_log_error(exc, ev_loop, prio):
        captured_exc = exc

        def _log():
            logger.error("[BACKGROUND] Unhandled error in background task: %s", captured_exc)

        ev_loop.post_event(_log, prio)

    def _worker():
        task._state = BackgroundTask.RUNNING
        try:
            if pass_task:
                result = fn(task)
            else:
                result = fn()

            if task.is_cancelled():
                task._state = BackgroundTask.CANCELLED
                logger.debug("[BACKGROUND] Task cancelled, skipping on_complete")
                return

            task._result = result
            task._state = BackgroundTask.COMPLETED

            if on_complete:
                _make_deliver_result(on_complete, result, loop, priority)

        except Exception as exc:
            task._error = exc

            if task.is_cancelled():
                task._state = BackgroundTask.CANCELLED
                return

            task._state = BackgroundTask.FAILED
            logger.error("[BACKGROUND] Task failed: %s", exc)

            if on_error:
                _make_deliver_error(on_error, exc, loop, priority)
            else:
                _make_log_error(exc, loop, priority)

    thread = threading.Thread(target=_worker, daemon=daemon)
    task._thread = thread
    thread.start()

    return task
