"""
线程局部上下文 — 每个线程独立的活跃事件循环和窗口

解决多线程场景下的竞态问题：
  - 每个窗口运行在独立线程中，各自拥有独立的 event_loop 和 Window
  - 子线程无法继承父线程的 local 值（这是正确的行为，子线程不需要）
  - run_in_background() 在调用线程上捕获 event_loop，子线程只使用已捕获的引用
"""

import threading

_thread_local = threading.local()


# ── 事件循环 ──────────────────────────────────────────────


def _set_active_event_loop(loop):
    """设置当前线程的活跃事件循环"""
    _thread_local.event_loop = loop


def get_active_event_loop():
    """获取当前线程的活跃事件循环（线程安全）"""
    return getattr(_thread_local, "event_loop", None)


# ── 窗口 ──────────────────────────────────────────────────


def _set_active_window(window):
    """设置当前线程的活跃窗口"""
    _thread_local.window = window


def get_active_window():
    """获取当前线程的活跃窗口（线程安全）"""
    return getattr(_thread_local, "window", None)
