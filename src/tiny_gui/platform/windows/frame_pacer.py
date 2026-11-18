"""Windows 帧节拍器：用 DWM 合成时钟对齐 VSync 的帧调度。

背景：``SetTimer`` 的到期检查受系统时钟节拍限制（默认 15.6ms），
``SetTimer(hwnd, id, 16)`` 实际会在 15.6ms / 31.2ms 之间跳变，帧间隔抖动
15~47ms（实测均值约 25ms）。此外 ``WM_TIMER`` 是最低优先级消息，只有消息
队列空闲时才投递，鼠标持续移动时会被输入消息饿死——恰好发生在动画最需要
稳定帧率的时候。

本模块用一个守护线程等待 DWM 合成时钟（``DwmFlush``，与显示器刷新率对齐），
每个垂直同步向窗口投递一条帧消息；窗口在消息处理中完成绘制。线程只在存在
帧请求时等待一次 vsync，空闲时阻塞在条件变量上，不消耗 CPU，也不触碰 UI
状态（Win32 句柄 / D2D / DComp 设备仍只在 UI 线程使用）。

降级：``DwmFlush`` 不可用或返回失败时，退化为按 60Hz 睡眠；整个节拍器不可用
时由 ``WindowsWindow.schedule_repaint`` 回退到 `SetTimer` 方案。
"""

import ctypes
import threading
import time

from ...core.logger import logger

# 帧节拍消息（WM_APP 区间；与 platform/windows/message_loop.py 的唤醒消息
# （WM_APP+100）不冲突）
FRAME_PACER_MESSAGE = 0x0400 + 201

_user32 = ctypes.WinDLL("user32", use_last_error=True)

_DWM_FLUSH = None
try:  # pragma: no cover - 依赖 DWM 是否存在（Windows Vista+ 均提供）
    _dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
    _DWM_FLUSH = _dwmapi.DwmFlush
    _DWM_FLUSH.restype = ctypes.c_long
    _DWM_FLUSH.argtypes = []
except Exception:  # pragma: no cover
    _DWM_FLUSH = None

# DwmFlush 不可用/失败时的兜底帧间隔（无合成器时钟时按 60Hz 节拍）
_FALLBACK_INTERVAL = 1.0 / 60.0


def vsync_available() -> bool:
    """当前进程是否可用 DWM 合成时钟（DwmFlush）驱动帧节拍。"""
    return _DWM_FLUSH is not None


class FramePacer:
    """按显示器垂直同步投递帧消息的节拍器。

    用法（仅 UI 线程调用 request/cancel/stop）::

        pacer = FramePacer(hwnd)
        pacer.request()   # 请求下一帧：下一次 vsync 时向 hwnd 投递帧消息
        pacer.cancel()    # 取消未投递的请求（动画结束/最小化）
        pacer.stop()      # 窗口销毁：线程退出
    """

    def __init__(self, hwnd: int):
        self._hwnd = hwnd
        self._cond = threading.Condition()
        self._wanted = False  # 有帧请求尚未排定
        self._scheduled = False  # 已排定、正在等待 vsync 的一帧
        self._stopped = False
        self._thread = threading.Thread(
            target=self._run,
            name=f"tiny-gui-frame-pacer-{hwnd}",
            daemon=True,
        )
        self._thread.start()

    # ==================== UI 线程接口 ====================

    def request(self) -> None:
        """请求在下一个垂直同步投递一帧（重复请求合并为一次）。"""
        with self._cond:
            if self._stopped:
                return
            self._wanted = True
            self._cond.notify()

    def cancel(self) -> None:
        """取消尚未投递的帧请求（含正在等待 vsync 的那一帧）。"""
        with self._cond:
            self._wanted = False
            self._scheduled = False

    def stop(self) -> None:
        """停止节拍线程（幂等；不等待线程退出，避免阻塞窗口销毁）。"""
        with self._cond:
            self._stopped = True
            self._wanted = False
            self._scheduled = False
            self._cond.notify_all()

    @property
    def is_stopped(self) -> bool:
        with self._cond:
            return self._stopped

    # ==================== 节拍线程 ====================

    def _run(self) -> None:
        while True:
            with self._cond:
                while not self._stopped and not (self._wanted and not self._scheduled):
                    self._cond.wait(0.2)
                if self._stopped:
                    return
                # 排定一帧后立刻释放锁：等待 vsync 期间到来的新请求
                # 由下一轮循环排定，保证一个垂直同步最多投递一帧。
                self._wanted = False
                self._scheduled = True
            self._wait_vsync()
            with self._cond:
                # 用属性读取而非直接读字段：mypy 会把上一处 ``if self._stopped`` 的
                # 收窄结果沿用到本函数末尾，误判本分支不可达（线程间写入不可见）。
                if self.is_stopped:
                    return
                if not self._scheduled:
                    # 等待期间被 cancel（动画结束/最小化）：不投递这一帧
                    continue
                self._scheduled = False
            self._post_frame()

    @staticmethod
    def _wait_vsync() -> None:
        if _DWM_FLUSH is not None:
            try:
                if _DWM_FLUSH() == 0:
                    return
            except Exception:  # pragma: no cover - 驱动/DWM 异常时走兜底
                logger.debug("[FramePacer] DwmFlush failed", exc_info=True)
        time.sleep(_FALLBACK_INTERVAL)

    def _post_frame(self) -> None:
        hwnd = self._hwnd
        if not hwnd:
            return
        try:
            _user32.PostMessageW(hwnd, FRAME_PACER_MESSAGE, 0, 0)
        except Exception:  # pragma: no cover - 窗口已销毁时投递失败属预期
            logger.debug("[FramePacer] PostMessageW failed", exc_info=True)


__all__ = ["FRAME_PACER_MESSAGE", "FramePacer", "vsync_available"]
