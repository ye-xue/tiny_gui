"""Message 服务（O3.2）

``window.message`` 是 per-window facade：懒创建一个 ``Message`` **视图组件**
（挂在 ``"message"`` 命名层），后续只增删消息条目。业务代码不再需要
``window.add_child(message)``；队列 / ``max_count`` / ``duration`` / 手动关闭
语义沿用 ``Message`` 组件（0.7 行为不变）。
"""

from typing import TYPE_CHECKING, List, Optional, Union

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
        return self.view.show(content, type=type, duration=duration, closable=closable)

    def success(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.view.success(content, duration=duration, closable=closable)

    def warning(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.view.warning(content, duration=duration, closable=closable)

    def error(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.view.error(content, duration=duration, closable=closable)

    def info(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        return self.view.info(content, duration=duration, closable=closable)

    def close_message(self, message_id: int) -> None:
        """手动关闭指定消息（不存在时静默）。"""
        if self._view is not None:
            self._view.close_message(message_id)

    # ==================== 只读查询（测试/调试） ====================

    @property
    def active_messages(self) -> List["MessageItem"]:
        return list(self._view.active_messages) if self._view is not None else []

    @property
    def pending_messages(self) -> List["MessageItem"]:
        return list(self._view.pending_messages) if self._view is not None else []

    # ==================== 生命周期 ====================

    def on_dispose(self) -> None:
        view = self._view
        if view is None:
            return
        # 先停掉全部自动关闭定时器（避免窗口销毁后回调访问已卸载视图）
        for msg in list(view.active_messages) + list(view.pending_messages):
            view._stop_auto_close_timer(msg)
        self.dispose(view)
        self._view = None


__all__ = ["MessageService"]
