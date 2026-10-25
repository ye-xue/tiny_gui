"""窗口级服务（O3.1+）

服务是 per-window facade：``window.message`` / ``notification`` / ``loading`` /
``dialog``（O3.2–O3.5）。服务创建的消息/对话框仍是宿主层里的普通组件，
不引入第二棵树、不使用模块级单例。
"""

from .base import OverlayService, WindowServices
from .loading import LoadingService
from .message import MessageService
from .notification import NotificationService

__all__ = [
    "LoadingService",
    "MessageService",
    "NotificationService",
    "OverlayService",
    "WindowServices",
]
