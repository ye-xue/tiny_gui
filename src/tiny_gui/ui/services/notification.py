"""Notification 服务（O3.2 / C1c）

``window.notification`` 是 per-window facade：

- 服务持有 ``max_count`` 策略与自动关闭定时器；
- ``Notification`` 视图只负责条目渲染、hover/关闭按钮命中与布局绘制，
  ``add_item`` / ``remove_item`` 是低层视图操作。
"""

from typing import TYPE_CHECKING, List, Optional, Union

from ..enums import MessageType
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..feedback.notification import Notification, NotificationItem


class NotificationService(OverlayService):
    """全局通知服务（window 级，跨页面）。"""

    default_layer = "notification"

    def __init__(self, window):
        super().__init__(window)
        self._view: Optional["Notification"] = None

        # 服务级配置：None 或 0 表示不限制（超出时移除最早的通知）
        self.max_count: Optional[int] = None

    # ==================== 视图 ====================

    @property
    def view(self) -> "Notification":
        """通知视图组件（懒创建并采用到 ``"notification"`` 层）。"""
        return self._ensure_view()

    def _ensure_view(self) -> "Notification":
        if self._disposed:
            raise RuntimeError(
                "NotificationService is disposed; window is closing or closed"
            )
        if self._view is None:
            from ..feedback.notification import Notification

            view = Notification()
            view.on_item_removed = self._on_item_removed
            self.adopt(view, layer=self.default_layer)
            self._view = view
        return self._view

    # ==================== 通知 API ====================

    def notify(
        self,
        title: str = "",
        message: str = "",
        *,
        body: Optional[str] = None,
        type: Union[MessageType, str] = MessageType.INFO,
        duration: float = 0,
        on_close=None,
    ) -> "NotificationItem":
        """添加一条通知（``body`` 是 ``message`` 的别名，便于服务式调用）。"""
        from ..feedback.notification import NotificationItem

        item = NotificationItem(
            title=title,
            message=body if body is not None else message,
            type=type,
            duration=duration,
            on_close=on_close,
        )
        self.add_item(item)
        return item

    def add_item(self, item: "NotificationItem") -> None:
        view = self.view
        view.add_item(item)
        if item.duration > 0:
            self._start_timer(item)
        self._trim_to_limit()

    def close(self, item: "NotificationItem") -> bool:
        """按条目对象关闭通知；返回是否命中。"""
        view = self._view
        if view is None:
            return False
        for index, current in enumerate(view.items):
            if current is item:
                self._remove_at(index)
                return True
        return False

    def clear(self) -> None:
        """关闭全部通知。"""
        view = self._view
        if view is None:
            return
        while view.items:
            self._remove_at(0)

    @property
    def items(self) -> List["NotificationItem"]:
        return list(self._view.items) if self._view is not None else []

    # ==================== 内部策略 ====================

    def _trim_to_limit(self) -> None:
        limit = self.max_count
        if limit is not None and limit > 0:
            while len(self.items) > limit:
                self._remove_at(0)

    def _remove_at(self, index: int) -> None:
        view = self._view
        if view is None:
            return
        items = view.items
        if not (0 <= index < len(items)):
            return
        item = items[index]
        self._stop_timer(item)
        view.remove_item(index)

    def _close_item(self, item: "NotificationItem") -> None:
        view = self._view
        if view is None:
            return
        for index, current in enumerate(view.items):
            if current is item:
                self._remove_at(index)
                return

    def _on_item_removed(self, item: "NotificationItem") -> None:
        """视图移除条目后停止其自动关闭定时器（用户点击关闭等路径）。"""
        self._stop_timer(item)

    def _start_timer(self, item: "NotificationItem") -> None:
        if item.timer_id is not None:
            return
        timer_manager = getattr(self.window, "timer_manager", None)
        if timer_manager is None:
            return
        item.timer_id = timer_manager.set_timer(
            lambda it=item: self._close_item(it), int(item.duration * 1000)
        )

    def _stop_timer(self, item: "NotificationItem") -> None:
        if item.timer_id is None:
            return
        timer_manager = getattr(self.window, "timer_manager", None)
        if timer_manager is not None:
            timer_manager.kill_timer(item.timer_id)
        item.timer_id = None

    # ==================== 生命周期 ====================

    def on_dispose(self) -> None:
        view = self._view
        if view is None:
            return
        # 先停掉自动关闭定时器（不触发 on_close 用户回调）
        for item in list(view.items):
            self._stop_timer(item)
        view.on_item_removed = None
        self.dispose(view)
        self._view = None


__all__ = ["NotificationService"]
