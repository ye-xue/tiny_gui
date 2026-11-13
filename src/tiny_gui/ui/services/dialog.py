"""Modal 服务（O3.4）

``window.modal`` 是 per-window 的命令式对话框 facade：

- ``confirm`` / ``info`` / ``alert`` / ``success`` / ``warning`` / ``error``：
  创建单组件 ``Modal``（modal 层）并返回 ``OverlayHandle``，结果通过
  ``on_ok`` / ``on_cancel`` / ``after_open_change`` 回调；
- ``create(child, ...)``：自定义内容对话框，``child`` 优先于 ``content``；
- 其余 ``Modal`` 构造参数（``dialog_width`` / ``close_on_click_mask`` 等）
  经 ``**dialog_kwargs`` 原样透传；
- 与自定义 ``Modal`` 组件共用同一 ``"modal"`` 命名层与 z 序；
- ``owner`` 默认 Window（跨页面）；页面级浮层传 ``owner=page``，页面卸载即销毁。

不引入 asyncio / Future：需要"等待结果"时用回调。
"""

from typing import TYPE_CHECKING, Callable, List, Optional

from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..core import Component
    from ..feedback.dialog import Modal
    from ..overlay import OverlayHandle


class ModalService(OverlayService):
    """window 级完整模态服务。"""

    default_layer = "modal"

    def __init__(self, window):
        super().__init__(window)
        self._modals: List["Modal"] = []

    # ==================== 公共 API ====================

    def confirm(
        self,
        content: str = "",
        *,
        title: str = "确认",
        on_ok: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """确认框（确认/取消双按钮）。"""
        return self._show(
            "confirm",
            title=title,
            content=content,
            on_ok=on_ok,
            on_cancel=on_cancel,
            after_open_change=after_open_change,
            ok_text=ok_text,
            cancel_text=cancel_text,
            owner=owner,
            **dialog_kwargs,
        )

    def info(
        self,
        content: str = "",
        *,
        title: str = "提示",
        on_ok: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """提示框（单按钮）。"""
        return self._show(
            "info",
            title=title,
            content=content,
            on_ok=on_ok,
            after_open_change=after_open_change,
            ok_text=ok_text,
            owner=owner,
            **dialog_kwargs,
        )

    def success(
        self,
        content: str = "",
        *,
        title: str = "成功",
        on_ok: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """成功提示框（单按钮）。"""
        return self._show(
            "success",
            title=title,
            content=content,
            on_ok=on_ok,
            after_open_change=after_open_change,
            ok_text=ok_text,
            owner=owner,
            **dialog_kwargs,
        )

    def warning(
        self,
        content: str = "",
        *,
        title: str = "警告",
        on_ok: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """警告提示框（单按钮）。"""
        return self._show(
            "warning",
            title=title,
            content=content,
            on_ok=on_ok,
            after_open_change=after_open_change,
            ok_text=ok_text,
            owner=owner,
            **dialog_kwargs,
        )

    def error(
        self,
        content: str = "",
        *,
        title: str = "错误",
        on_ok: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        """错误提示框（单按钮）。"""
        return self._show(
            "error",
            title=title,
            content=content,
            on_ok=on_ok,
            after_open_change=after_open_change,
            ok_text=ok_text,
            owner=owner,
            **dialog_kwargs,
        )

    def create(
        self,
        child: "Component",
        *,
        title: str = "",
        on_ok: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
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
            on_ok=on_ok,
            on_cancel=on_cancel,
            after_open_change=after_open_change,
            ok_text=ok_text,
            cancel_text=cancel_text,
            owner=owner,
            **dialog_kwargs,
        )

    # ==================== 内部 ====================

    def _show(
        self,
        modal_type: str,
        *,
        title: str,
        content: str = "",
        child: Optional["Component"] = None,
        on_ok: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        after_open_change: Optional[Callable] = None,
        ok_text: str = "确定",
        cancel_text: str = "取消",
        owner=None,
        **dialog_kwargs,
    ) -> "OverlayHandle":
        if self._disposed:
            raise RuntimeError("ModalService is disposed; window is closing or closed")
        from ..feedback.dialog import Modal
        from ..overlay.component import schedule_overlay_destroy

        service = self

        def _wrapped_after_open_change(is_open: bool) -> None:
            if is_open:
                return
            if after_open_change is not None:
                after_open_change(False)
            service._forget(modal)
            schedule_overlay_destroy(self.window, modal)

        modal = Modal(
            layer=self.default_layer,
            title=title,
            content=content,
            child=child,
            type=modal_type,
            ok_text=ok_text,
            cancel_text=cancel_text,
            on_ok=on_ok,
            on_cancel=on_cancel,
            after_open_change=_wrapped_after_open_change,
            **dialog_kwargs,
        )
        self._modals.append(modal)
        return self.adopt(modal, layer=self.default_layer, owner=owner)

    def _forget(self, dialog: "Modal") -> None:
        try:
            self._modals.remove(dialog)
        except ValueError:
            pass

    def on_dispose(self) -> None:
        for dialog in list(self._modals):
            self.dispose(dialog)
        self._modals.clear()


__all__ = ["ModalService"]
