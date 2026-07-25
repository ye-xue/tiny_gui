"""
进程级上下文 — 活跃事件循环和窗口

单窗口架构下，整个进程只有一个活跃窗口和一个事件循环。
使用模块变量存储，O(1) 查找，无需 threading.local 的线程隔离开销。

run_in_background() 的子线程不通过此模块查找窗口/事件循环，
而是在调用线程上捕获引用，子线程只使用已捕获的引用。
"""

# ── 事件循环 ──────────────────────────────────────────────

_active_event_loop = None


def _set_active_event_loop(loop):
    """设置当前进程的活跃事件循环"""
    global _active_event_loop
    _active_event_loop = loop


def get_active_event_loop():
    """获取当前进程的活跃事件循环"""
    return _active_event_loop


# ── 窗口 ──────────────────────────────────────────────────

_active_window = None


def _set_active_window(window):
    """设置当前进程的活跃窗口"""
    global _active_window
    _active_window = window


def get_active_window():
    """获取当前进程的活跃窗口"""
    return _active_window
