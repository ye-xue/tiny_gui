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


class NotificationService(OverlayService["Notification"]):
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

    def _create_view(self) -> "Notification":
        from ..feedback.notification import Notification

        view = Notification()
        view.on_item_removed = self._on_item_removed
        return view

    # ==================== 通知 API ====================

    def open(
        self,
        title: str = "",
        description: str = "",
        *,
        type: Union[MessageType, str] = MessageType.INFO,
        duration: float = 4.5,
        on_close=None,
    ) -> "NotificationItem":
        """打开一条通知（默认 4.5 秒后自动关闭；duration=0 常驻）。"""
        from ..feedback.notification import NotificationItem

        item = NotificationItem(
            title=title,
            description=description,
            type=type,
            duration=duration,
            on_close=on_close,
        )
        self.add_item(item)
        return item

    def success(
        self,
        title: str,
        description: str = "",
        *,
        duration: float = 4.5,
        on_close=None,
    ) -> "NotificationItem":
        """成功通知（与 ``open`` 共用队列 / 上限 / 自动关闭策略）。"""
        return self.open(
            title=title,
            description=description,
            type=MessageType.SUCCESS,
            duration=duration,
            on_close=on_close,
        )

    def info(
        self,
        title: str,
        description: str = "",
        *,
        duration: float = 4.5,
        on_close=None,
    ) -> "NotificationItem":
        """信息通知（与 ``open`` 共用队列 / 上限 / 自动关闭策略）。"""
        return self.open(
            title=title,
            description=description,
            type=MessageType.INFO,
            duration=duration,
            on_close=on_close,
        )

    def warning(
        self,
        title: str,
        description: str = "",
        *,
        duration: float = 4.5,
        on_close=None,
    ) -> "NotificationItem":
        """警告通知（与 ``open`` 共用队列 / 上限 / 自动关闭策略）。"""
        return self.open(
            title=title,
            description=description,
            type=MessageType.WARNING,
            duration=duration,
            on_close=on_close,
        )

    def error(
        self,
        title: str,
        description: str = "",
        *,
        duration: float = 4.5,
        on_close=None,
    ) -> "NotificationItem":
        """错误通知（与 ``open`` 共用队列 / 上限 / 自动关闭策略）。"""
        return self.open(
            title=title,
            description=description,
            type=MessageType.ERROR,
            duration=duration,
            on_close=on_close,
        )

    def add_item(self, item: "NotificationItem") -> None:
        view = self.view
        view.add_item(item)
        if item.duration > 0:
            self._start_timer(item, int(item.duration * 1000))
        self._trim_to_limit()

    def destroy(self, item: Optional["NotificationItem"] = None) -> bool:
        """关闭指定条目；无参数清空全部。返回是否命中。"""
        view = self._view
        if view is None:
            return False
        if item is None:
            had_any = bool(view.items)
            while view.items:
                self._remove_at(0)
            return had_any
        for index, current in enumerate(view.items):
            if current is item:
                self._remove_at(index)
                return True
        return False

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
