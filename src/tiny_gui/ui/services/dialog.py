"""Dialog 服务（O3.4）

``window.dialog`` 是 per-window 的命令式对话框 facade：

- ``confirm`` / ``info`` / ``alert`` / ``success`` / ``warning`` / ``error``：
  创建单组件 ``Dialog``（modal 层）并返回 ``OverlayHandle``，结果通过
  ``on_confirm`` / ``on_cancel`` / ``on_close`` 回调；
- ``create(child, ...)``：自定义内容对话框，``child`` 优先于 ``content``；
- 其余 ``Dialog`` 构造参数（``dialog_width`` / ``close_on_click_mask`` 等）
  经 ``**dialog_kwargs`` 原样透传；
- 与自定义 ``Dialog`` 组件共用同一 ``"modal"`` 命名层与 z 序；
- ``owner`` 默认 Window（跨页面）；页面级浮层传 ``owner=page``，页面卸载即销毁。

不引入 asyncio / Future：需要"等待结果"时用回调。
"""

from typing import TYPE_CHECKING, Callable, List, Optional

from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..core import Component
    from ..feedback.dialog import Dialog
    from ..overlay import OverlayHandle


class DialogService(OverlayService):
    """window 级简单对话框服务。"""

    default_layer = "modal"

    def __init__(self, window):
        super().__init__(window)
        self._dialogs: List["Dialog"] = []

    # ==================== 公共 API ====================

    def confirm(
        self,
        content: str = "",
        *,
        title: str = "确认",
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """确认框（确认/取消双按钮）。"""
        return self._show(
            "confirm",
            title=title,
            content=content,
            on_confirm=on_confirm,
            on_cancel=on_cancel,
            on_close=on_close,
            confirm_text=confirm_text,
            cancel_text=cancel_text,
            owner=owner,
            **dialog_kwargs,
        )

    def info(
        self,
        content: str = "",
        *,
        title: str = "提示",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """提示框（单按钮）。"""
        return self._show(
            "info",
            title=title,
            content=content,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text=confirm_text,
            owner=owner,
            **dialog_kwargs,
        )

    def alert(
        self,
        content: str = "",
        *,
        title: str = "提示",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """告警提示（单按钮，``alert`` 是 ``info`` 的语义别名）。"""
        return self.info(
            content,
            title=title,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text="知道了",
            owner=owner,
            **dialog_kwargs,
        )

    def success(
        self,
        content: str = "",
        *,
        title: str = "成功",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """成功提示框（单按钮）。"""
        return self._show(
            "success",
            title=title,
            content=content,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text=confirm_text,
            owner=owner,
            **dialog_kwargs,
        )

    def warning(
        self,
        content: str = "",
        *,
        title: str = "警告",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """警告提示框（单按钮）。"""
        return self._show(
            "warning",
            title=title,
            content=content,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text=confirm_text,
            owner=owner,
            **dialog_kwargs,
        )

    def error(
        self,
        content: str = "",
        *,
        title: str = "错误",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """错误提示框（单按钮）。"""
        return self._show(
            "error",
            title=title,
            content=content,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text=confirm_text,
            owner=owner,
            **dialog_kwargs,
        )

    def create(
        self,
        child: "Component",
        *,
        title: str = "",
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """自定义内容对话框（``child`` 优先于 ``content``）。"""
        return self._show(
            "info",
            title=title,
            content="",
            child=child,
            on_confirm=on_confirm,
            on_cancel=on_cancel,
            on_close=on_close,
            confirm_text=confirm_text,
            cancel_text=cancel_text,
            owner=owner,
            **dialog_kwargs,
        )

    # ==================== 内部 ====================

    def _show(
        self,
        dialog_type: str,
        *,
        title: str,
        content: str = "",
        child: Optional["Component"] = None,
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        if self._disposed:
            raise RuntimeError("DialogService is disposed; window is closing or closed")
        from ..feedback.dialog import Dialog
        from ..overlay.component import schedule_overlay_destroy

        service = self

        def _wrapped_close() -> None:
            if on_close is not None:
                on_close()
            service._forget(dialog)
            schedule_overlay_destroy(self.window, dialog)

        dialog = Dialog(
            layer=self.default_layer,
            title=title,
            content=content,
            child=child,
            type=dialog_type,
            confirm_text=confirm_text,
            cancel_text=cancel_text,
            on_confirm=on_confirm,
            on_cancel=on_cancel,
            on_close=_wrapped_close,
            **dialog_kwargs,
        )
        self._dialogs.append(dialog)
        return self.adopt(dialog, layer=self.default_layer, owner=owner)

    def _forget(self, dialog: "Dialog") -> None:
        try:
            self._dialogs.remove(dialog)
        except ValueError:
            pass

    def on_dispose(self) -> None:
        for dialog in list(self._dialogs):
            self.dispose(dialog)
        self._dialogs.clear()


__all__ = ["DialogService"]
