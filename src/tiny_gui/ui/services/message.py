"""Message 服务（O3.2 / C1b）

``window.message`` 是 per-window facade：

- 服务持有 id 计数、``max_count`` / ``duration`` / ``default_closable`` 配置、
  等待队列与自动关闭定时器；
- ``Message`` 视图只负责条目渲染、布局与进出场动画
  （``append_item`` / ``remove_item`` / ``clear``）。
"""

from typing import TYPE_CHECKING, List, Optional, Union

from ...core.logger import logger
from ..enums import MessageType
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..feedback._items import MessageItem
    from ..feedback.message import Message


class MessageService(OverlayService):
    """全局消息服务（window 级，跨页面）。"""

    default_layer = "message"

    def __init__(self, window):
        super().__init__(window)
        self._view: Optional["Message"] = None
        self._active: List["MessageItem"] = []
        self._pending: List["MessageItem"] = []
        self._message_id_counter = 0

        # 服务级配置（缺省值与 0.7 Message 组件一致）
        self.max_count = 5
        self.duration = 3000
        self.default_closable = False

    # ==================== 视图 ====================

    @property
    def view(self) -> "Message":
        """消息视图组件（懒创建并采用到 ``"message"`` 层）。"""
        return self._ensure_view()

    def _ensure_view(self) -> "Message":
        if self._disposed:
            raise RuntimeError("MessageService is disposed; window is closing or closed")
        if self._view is None:
            from ..feedback.message import Message

            view = Message()
            view.on_item_removed = self._on_item_removed
            self.adopt(view, layer=self.default_layer)
            self._view = view
        return self._view

    # ==================== 消息 API ====================

    def show(
        self,
        content: str,
        type: Union[MessageType, str] = MessageType.INFO,
        duration: Optional[int] = None,
        closable: Optional[bool] = None,
    ) -> int:
        """显示一条消息，返回消息 id。"""
        from ..feedback._items import MessageItem

        self._ensure_view()
        self._message_id_counter += 1
        item = MessageItem(
            content,
            type=type,
            duration=duration if duration is not None else self.duration,
            closable=closable if closable is not None else self.default_closable,
            id=self._message_id_counter,
        )

        if self.max_count == 0 or len(self._active) < self.max_count:
            self._activate(item)
        else:
            self._pending.append(item)
        return self._message_id_counter

    def success(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.show(content, type=MessageType.SUCCESS, duration=duration, closable=closable)

    def warning(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.show(content, type=MessageType.WARNING, duration=duration, closable=closable)

    def error(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.show(content, type=MessageType.ERROR, duration=duration, closable=closable)

    def info(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.show(content, type=MessageType.INFO, duration=duration, closable=closable)

    def close_message(self, message_id: int) -> None:
        """手动关闭指定消息（不存在时静默）。"""
        for item in self._active:
            if item.id == message_id:
                self._stop_timer(item)
                view = self._view
                if view is not None:
                    view.close_item(item)
                return

        for item in self._pending:
            if item.id == message_id:
                self._pending.remove(item)
                return

    def clear(self) -> None:
        """关闭全部消息（包含等待队列）。"""
        for item in list(self._active):
            self._stop_timer(item)
        self._active.clear()
        self._pending.clear()
        if self._view is not None:
            self._view.clear()

    # ==================== 只读查询（测试/调试） ====================

    @property
    def active_messages(self) -> List["MessageItem"]:
        return list(self._active)

    @property
    def pending_messages(self) -> List["MessageItem"]:
        return list(self._pending)

    # ==================== 内部策略 ====================

    def _activate(self, item: "MessageItem") -> None:
        self._active.append(item)
        self._ensure_view().append_item(item)
        self._start_timer(item)

    def _on_item_removed(self, item: "MessageItem") -> None:
        """视图在退出动画结束后回调：腾出名额并提升等待消息。"""
        if item in self._active:
            self._active.remove(item)
        self._promote_pending()

    def _promote_pending(self) -> None:
        while self._pending and (self.max_count == 0 or len(self._active) < self.max_count):
            self._activate(self._pending.pop(0))

    def _start_timer(self, item: "MessageItem") -> None:
        if item.timer_id is not None:
            return
        timer_manager = getattr(self.window, "timer_manager", None)
        if timer_manager is None:
            logger.warning("MessageService: 窗口未提供 timer_manager，消息不会自动关闭")
            return
        item.timer_id = timer_manager.set_timer(lambda it=item: self._close_item(it), item.duration)

    def _close_item(self, item: "MessageItem") -> None:
        if item not in self._active:
            return
        self._stop_timer(item)
        if self._view is not None:
            self._view.close_item(item)

    def _stop_timer(self, item: "MessageItem") -> None:
        if item.timer_id is None:
            return
        timer_manager = getattr(self.window, "timer_manager", None)
        if timer_manager is not None:
            timer_manager.kill_timer(item.timer_id)
        item.timer_id = None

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
