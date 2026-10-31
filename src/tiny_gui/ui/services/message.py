"""Message 服务（O3.2 / C1b）

``window.message`` 是 per-window facade：

- 服务持有 id 计数、``max_count`` / ``duration`` / ``default_closable`` 配置、
  等待队列与自动关闭定时器；``duration`` 单位为**秒**，``0`` 表示不自动关闭；
- ``close()`` 接受消息 id 或 ``MessageItem``，``close_message(id)`` 是它的
  按 id 兼容入口；
- ``show(..., on_close=...)`` 在条目退出动画结束（或等待队列条目被移除）时
  回调一次；
- ``Message`` 视图只负责条目渲染、布局与进出场动画
  （``append_item`` / ``remove_item`` / ``clear``）。
"""

from typing import TYPE_CHECKING, Callable, List, Optional, Union

from ..enums import MessageType
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..feedback._items import MessageItem
    from ..feedback.message import Message


class MessageService(OverlayService["Message"]):
    """全局消息服务（window 级，跨页面）。"""

    default_layer = "message"

    def __init__(self, window):
        super().__init__(window)
        self._view: Optional["Message"] = None
        self._active: List["MessageItem"] = []
        self._pending: List["MessageItem"] = []
        self._message_id_counter = 0

        # 服务级配置（duration 单位为秒；默认 3 秒，0 = 不自动关闭）
        self.max_count = 5
        self.duration = 3.0
        self.default_closable = False

    # ==================== 视图 ====================

    @property
    def view(self) -> "Message":
        """消息视图组件（懒创建并采用到 ``"message"`` 层）。"""
        return self._ensure_view()

    def _create_view(self) -> "Message":
        from ..feedback.message import Message

        view = Message()
        view.on_item_removed = self._on_item_removed
        return view

    # ==================== 消息 API ====================

    def show(
        self,
        content: str,
        type: Union[MessageType, str] = MessageType.INFO,
        duration: Optional[float] = None,
        closable: Optional[bool] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> int:
        """显示一条消息，返回消息 id。

        ``duration`` 单位为秒；``None`` 使用服务配置，``0`` 表示不自动关闭。
        ``on_close`` 在消息真正移除（退出动画结束 / 等待队列条目被移除）时回调一次。
        """
        from ..feedback._items import MessageItem

        self._ensure_view()
        self._message_id_counter += 1
        item = MessageItem(
            content,
            type=type,
            duration=duration if duration is not None else self.duration,
            closable=closable if closable is not None else self.default_closable,
            on_close=on_close,
            id=self._message_id_counter,
        )

        if self.max_count == 0 or len(self._active) < self.max_count:
            self._activate(item)
        else:
            self._pending.append(item)
        return self._message_id_counter

    def success(
        self,
        content: str,
        duration: Optional[float] = None,
        closable: Optional[bool] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> int:
        return self.show(content, type=MessageType.SUCCESS, duration=duration, closable=closable, on_close=on_close)

    def warning(
        self,
        content: str,
        duration: Optional[float] = None,
        closable: Optional[bool] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> int:
        return self.show(content, type=MessageType.WARNING, duration=duration, closable=closable, on_close=on_close)

    def error(
        self,
        content: str,
        duration: Optional[float] = None,
        closable: Optional[bool] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> int:
        return self.show(content, type=MessageType.ERROR, duration=duration, closable=closable, on_close=on_close)

    def info(
        self,
        content: str,
        duration: Optional[float] = None,
        closable: Optional[bool] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> int:
        return self.show(content, type=MessageType.INFO, duration=duration, closable=closable, on_close=on_close)

    def close(self, target: Union[int, "MessageItem"]) -> bool:
        """关闭指定消息（``MessageItem`` 或 id）；返回是否命中。

        活跃条目走退出动画，动画结束后真正移除并触发 ``on_close``；
        等待队列条目立即移除并触发 ``on_close``。
        """
        item = self._find_message(target)
        if item is None:
            return False

        if item in self._pending:
            self._pending.remove(item)
            item.notify_close()
            return True

        self._stop_timer(item)
        view = self._view
        if view is not None and item in view.items:
            view.close_item(item)
        else:
            self._active.remove(item)
            item.notify_close()
            self._promote_pending()
        return True

    def close_message(self, message_id: int) -> bool:
        """按 id 关闭指定消息（``close`` 的兼容入口；不存在时静默）。"""
        return self.close(message_id)

    def clear(self) -> None:
        """关闭全部消息（包含等待队列）。"""
        active = list(self._active)
        pending = list(self._pending)
        # 先清服务侧账本：on_close 回调中新 show 的消息属于下一批，不被本次 clear 吞掉
        self._active.clear()
        self._pending.clear()
        for item in active:
            self._stop_timer(item)

        view = self._view
        if view is not None:
            view.clear()
        else:
            for item in active:
                item.notify_close()

        for item in pending:
            item.notify_close()

    # ==================== 只读查询（测试/调试） ====================

    @property
    def active_messages(self) -> List["MessageItem"]:
        return list(self._active)

    @property
    def pending_messages(self) -> List["MessageItem"]:
        return list(self._pending)

    # ==================== 内部策略 ====================

    def _find_message(self, target: Union[int, "MessageItem"]) -> Optional["MessageItem"]:
        items = self._active + self._pending
        if isinstance(target, int):
            for item in items:
                if item.id == target:
                    return item
            return None
        for item in items:
            if item is target:
                return item
        return None

    def _activate(self, item: "MessageItem") -> None:
        self._active.append(item)
        self._ensure_view().append_item(item)
        if item.duration > 0:
            self._start_timer(item, int(item.duration * 1000))

    def _on_item_removed(self, item: "MessageItem") -> None:
        """视图在退出动画结束后回调：腾出名额并提升等待消息。"""
        if item in self._active:
            self._active.remove(item)
        self._promote_pending()

    def _promote_pending(self) -> None:
        while self._pending and (self.max_count == 0 or len(self._active) < self.max_count):
            self._activate(self._pending.pop(0))

    def _close_item(self, item: "MessageItem") -> None:
        if item not in self._active:
            return
        self._stop_timer(item)
        if self._view is not None:
            self._view.close_item(item)

    # ==================== 生命周期 ====================

    def on_dispose(self) -> None:
        for item in list(self._active) + list(self._pending):
            self._stop_timer(item)
        self._active.clear()
        self._pending.clear()

        view = self._view
        if view is None:
            return
        view.on_item_removed = None
        self.dispose(view)
        self._view = None


__all__ = ["MessageService"]
