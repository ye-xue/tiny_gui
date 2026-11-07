"""交互式锚定面板基类（Select / Picker 等下拉浮层）。

与 ``_AnchoredBubbleBase``（Tooltip / Popover 的被动气泡）互补：
- 面板参与命中与焦点，内容由子类构建；
- 统一 open / close / dispose 生命周期（宿主显式管理，不使用默认层）；
- 放置描述（锚点、方向、间距、边缘翻转/夹取、等宽）在此集中构造。
"""

from typing import Callable, Optional, Tuple, Union

from ..core import Component
from .component import OverlayComponent
from .placement import OverlayPlacement, OverlaySide


class AnchoredPanel(OverlayComponent):
    """锚定在触发组件上的交互面板基类。"""

    # 由宿主显式 adopt/release，不使用默认层
    default_layer = None

    def __init__(
        self,
        owner: Component,
        *,
        anchor: Optional[Component] = None,
        anchor_rect_provider: Optional[Callable[[], Optional[Tuple[float, float, float, float]]]] = None,
        preferred_side: Union[OverlaySide, str] = OverlaySide.BOTTOM,
        gap: float = 4.0,
        margin: float = 4.0,
        match_anchor_width: bool = False,
        cross_axis_align: str = "start",
        dismiss_on_outside_click: bool = True,
        consume_outside_press: bool = False,
        **kwargs,
    ):
        if anchor is None and anchor_rect_provider is None:
            raise ValueError("AnchoredPanel requires anchor or anchor_rect_provider")
        super().__init__(**kwargs)
        self._owner = owner
        side = OverlaySide.coerce(preferred_side)
        offset = (float(gap), 0.0) if side in (OverlaySide.LEFT, OverlaySide.RIGHT) else (0.0, float(gap))
        self.overlay_placement = OverlayPlacement(
            anchor=anchor,
            anchor_rect_provider=anchor_rect_provider,
            preferred_side=side,
            offset=offset,
            margin=float(margin),
            match_anchor_width=match_anchor_width,
            cross_axis_align=cross_axis_align,
        )
        self.overlay_dismiss_on_outside_click = dismiss_on_outside_click
        self.overlay_consume_outside_press = consume_outside_press

    @property
    def is_open(self) -> bool:
        return self.visible

    def open_panel(self) -> None:
        """采用到所有者窗口的 ``popover`` 层（幂等，显示即置顶）。"""
        root = self._owner.get_root_window()
        if root is None:
            return
        root.overlay_host.adopt(
            self,
            layer="popover",
            owner=self._owner,
            placement=self.overlay_placement,
            dismiss_on_outside_click=self.overlay_dismiss_on_outside_click,
            consume_outside_press=self.overlay_consume_outside_press,
        )

    def close(self) -> None:
        """隐藏并出层（保留实例，可再次 open）。"""
        root = self._owner.get_root_window()
        if root is None:
            return
        root.overlay_host.release(self)

    def dispose_panel(self) -> None:
        """销毁面板（卸载并进入终态）。"""
        root = self._owner.get_root_window()
        if root is None:
            return
        root.overlay_host.dispose(self)


__all__ = ["AnchoredPanel"]
