"""Drawer 服务（抽屉命令式入口）

``window.drawer`` 是 per-window 的抽屉 facade：

- ``open(child=...)``：每次新建 ``Drawer`` 并采用到 ``modal`` 层，返回
  ``OverlayHandle``；关闭后延迟自动销毁；
- 使用 ``modal`` band（barrier + focus trap）：遮罩点击默认关闭，
  ``close_on_mask=False`` 时点击外部被消费而非穿透；
- 声明式 ``Drawer(...).show()` 用法不受影响（``Drawer.default_layer`` 仍为 None）。
"""

from typing import TYPE_CHECKING, Callable, List, Optional, Union

from ..enums import DrawerDirection
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ..core import Component
    from ..feedback.drawer import Drawer
    from ..overlay import OverlayHandle


class DrawerService(OverlayService):
    """window 级抽屉服务（命令式打开 + 关闭后自动销毁）。"""

    default_layer = "modal"

    def __init__(self, window):
        super().__init__(window)
        self._drawers: List["Drawer"] = []

    def open(
        self,
        child: Optional["Component"] = None,
        *,
        title: str = "",
        direction: Union[DrawerDirection, str] = DrawerDirection.RIGHT,
        show_mask: bool = True,
        close_on_mask: bool = True,
        on_close: Optional[Callable] = None,
        owner=None,
        **kwargs,
    ) -> "OverlayHandle":
        """打开抽屉（每次调用新建实例，关闭后延迟自动销毁）。

        Args:
            child: 抽屉内容组件
            title: 标题文字
            direction: 滑出方向（left/right/top/bottom）
            show_mask: 是否显示遮罩
            close_on_mask: 点击遮罩是否关闭
            on_close: 关闭回调（在延迟自动销毁前执行）
            owner: 生命周期所有者（默认 Window）
            **kwargs: 其余 Drawer 构造参数（``on_open`` 等）

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        if self._disposed:
            raise RuntimeError("DrawerService is disposed; window is closing or closed")
        from ..feedback.drawer import Drawer
        from ..overlay.component import schedule_overlay_destroy

        service = self

        def _wrapped_close() -> None:
            if on_close is not None:
                on_close()
            service._forget(drawer)
            schedule_overlay_destroy(self.window, drawer)

        drawer = Drawer(
            title=title,
            child=child,
            direction=direction,
            show_mask=show_mask,
            close_on_mask=close_on_mask,
            on_close=_wrapped_close,
            **kwargs,
        )
        self._drawers.append(drawer)
        return self.adopt(drawer, layer=self.default_layer, owner=owner)

    def _forget(self, drawer: "Drawer") -> None:
        try:
            self._drawers.remove(drawer)
        except ValueError:
            pass

    def on_dispose(self) -> None:
        for drawer in list(self._drawers):
            self.dispose(drawer)
        self._drawers.clear()


__all__ = ["DrawerService"]
