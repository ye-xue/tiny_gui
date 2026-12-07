"""``executor="process"`` 的测试辅助（必须在模块级定义，子进程需要按名导入）。

``run_in_background`` 以 **无参** 方式调用 ``fn()``（或 ``fn(task)``），因此这里
的可提交函数全部带默认参数；需要传参时在调用侧用 ``functools.partial``
（``partial`` 可 pickle，lambda / 闭包不行）。
"""


def square_sum(n=10):
    total = 0
    for i in range(n):
        total += i * i
    return total


def echo_default():
    return {"answer": 42, "items": [1, 2, 3], "nested": {"ok": True}}


def raise_value_error():
    raise ValueError("boom from child")


def return_unpicklable():
    """返回一个无法跨进程传递的对象。"""
    return lambda: 1


def cooperative_count(task=None, iterations=40, sleep_s=0.02):
    """尊重 ``task.is_cancelled()`` 的协作式任务。"""
    import time

    for _ in range(iterations):
        if task is not None and task.is_cancelled():
            return "cancelled"
        time.sleep(sleep_s)
    return "done"


def busy_forever(max_iterations=10**9):
    """不检查取消标志的 CPU 任务，用于验证 terminate() / timeout。"""
    total = 0
    for i in range(max_iterations):
        total += i * i
    return total
