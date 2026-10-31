"""Modal 服务（裸模态命令式入口）

``window.modal`` 是 per-window 的裸模态 facade：

- ``show(child=...)``：每次新建 ``Modal``（modal 层）并返回 ``OverlayHandle``；
- 内容完全由 ``child`` 决定，无对话框外壳（标题栏/按钮）；
- 关闭后延迟自动销毁（``COMMAND_DESTROY_DELAY_MS``），覆盖退出动画；
- ``owner`` 默认 Window；页面级浮层传 ``owner=page``，页面卸载即销毁。
"""

from typing import TYPE_CHECKING, Callable, List, Optional

from ...core import Color
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..core import Component
    from ..feedback.modal import Modal
    from ..overlay import OverlayHandle


class ModalService(OverlayService):
    """window 级裸模态服务。"""

    default_layer = "modal"

    def __init__(self, window):
        super().__init__(window)
        self._modals: List["Modal"] = []

    def show(
        self,
        child: Optional["Component"] = None,
        *,
        close_on_click: bool = False,
        mask_color: Optional[Color] = None,
        mask_opacity: Optional[float] = None,
        on_close: Optional[Callable] = None,
        owner=None,
        **kwargs,
    ) -> "OverlayHandle":
        """显示裸模态遮罩（无对话框外壳，内容由 ``child`` 决定）。

        Args:
            child: 模态内容组件（居中显示）
            close_on_click: 点击遮罩是否关闭
            mask_color: 遮罩颜色（None 时使用主题 bg_mask）
            mask_opacity: 遮罩透明度（None 使用默认值 0.5）
            on_close: 关闭回调（在延迟自动销毁前执行）
            owner: 生命周期所有者（默认 Window）
            **kwargs: 其余 Modal 构造参数（``on_open`` / ``on_click_mask`` 等）

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        if self._disposed:
            raise RuntimeError("ModalService is disposed; window is closing or closed")
        from ..feedback.modal import Modal
        from ..overlay.component import schedule_overlay_destroy

        service = self

        def _wrapped_close() -> None:
            if on_close is not None:
                on_close()
            service._forget(modal)
            schedule_overlay_destroy(self.window, modal)

        modal = Modal(
            child=child,
            close_on_click=close_on_click,
            mask_color=mask_color,
            mask_opacity=mask_opacity,
            on_close=_wrapped_close,
            **kwargs,
        )
        self._modals.append(modal)
        return self.adopt(modal, layer=self.default_layer, owner=owner)

    def _forget(self, modal: "Modal") -> None:
        try:
            self._modals.remove(modal)
        except ValueError:
            pass

    def on_dispose(self) -> None:
        for modal in list(self._modals):
            self.dispose(modal)
        self._modals.clear()


__all__ = ["ModalService"]
