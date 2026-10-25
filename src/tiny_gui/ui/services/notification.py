"""Notification 服务（O3.2）

``window.notification`` 是 per-window facade：懒创建一个 ``Notification``
**视图组件**（挂在 ``"notification"`` 命名层）。``notify(...)`` 是常用入口，
``add_item`` / ``close`` / ``items`` 提供底层操作；``max_count`` / 自动关闭
语义沿用 ``Notification`` 组件（0.7 行为不变）。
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
        self.view.add_item(item)

    def close(self, item: "NotificationItem") -> bool:
        """按条目对象关闭通知；返回是否命中。"""
        view = self._view
        if view is None:
            return False
        for index, current in enumerate(view.items):
            if current is item:
                view.remove_item(index)
                return True
        return False

    def clear(self) -> None:
        """关闭全部通知。"""
        view = self._view
        if view is None:
            return
        while view.items:
            view.remove_item(0)

    @property
    def items(self) -> List["NotificationItem"]:
        return list(self._view.items) if self._view is not None else []

    # ==================== 生命周期 ====================

    def on_dispose(self) -> None:
        view = self._view
        if view is None:
            return
        # 先停掉自动关闭定时器（不触发 on_close 用户回调）
        timer_manager = getattr(self.window, "timer_manager", None)
        for item in list(view.items):
            if item.timer_id is not None and timer_manager is not None:
                timer_manager.kill_timer(item.timer_id)
            item.timer_id = None
        self.dispose(view)
        self._view = None


__all__ = ["NotificationService"]
