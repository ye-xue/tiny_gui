"""Dialog 服务（O3.4）

``window.dialog`` 是 per-window 的简单确认/提示 facade：

- ``confirm`` / ``info`` / ``alert``：创建单组件 ``Dialog``（modal 层）并返回
  ``OverlayHandle``，结果通过 ``on_confirm`` / ``on_cancel`` / ``on_close`` 回调；
- 与自定义 ``Dialog`` 组件共用同一 ``"modal"`` 命名层与 z 序；
- ``owner`` 默认 Window（跨页面）；页面级浮层传 ``owner=page``，页面卸载即销毁；
- 只支持 title / content / 按钮等简单字段；复杂内容请直接用 ``Dialog`` 组件。

不引入 asyncio / Future：需要"等待结果"时用回调。
"""

from typing import TYPE_CHECKING, Callable, List, Optional

from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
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
        )

    def alert(
        self,
        content: str = "",
        *,
        title: str = "提示",
        on_confirm: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        owner=None,
    ) -> "OverlayHandle":
        """告警提示（单按钮，``alert`` 是 ``info`` 的语义别名）。"""
        return self.info(
            content,
            title=title,
            on_confirm=on_confirm,
            on_close=on_close,
            confirm_text="知道了",
            owner=owner,
        )

    # ==================== 内部 ====================

    def _show(
        self,
        dialog_type: str,
        *,
        title: str,
        content: str,
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
    ) -> "OverlayHandle":
        if self._disposed:
            raise RuntimeError("DialogService is disposed; window is closing or closed")
        from ..feedback._overlay_base import schedule_overlay_destroy
        from ..feedback.dialog import Dialog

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
            type=dialog_type,
            confirm_text=confirm_text,
            cancel_text=cancel_text,
            on_confirm=on_confirm,
            on_cancel=on_cancel,
            on_close=_wrapped_close,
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
