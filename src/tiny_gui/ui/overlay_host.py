"""浮层宿主协议（0.7 兼容，O5.1 删除）

``Window`` 不再是浮层宿主：O1.2 起由独立组件 ``OverlayHost`` 承载
（``src/tiny_gui/ui/overlay/host.py``）。本模块只保留：

- ``OverlayHost`` Protocol（0.7 的类型约定；O5.1 删除）；
- 新 ``OverlayHandle`` 的再导出（实现已迁移到 ``ui/overlay/handle.py``）。

新代码请从 ``tiny_gui.ui.overlay`` 导入 ``OverlayHost`` / ``OverlayHandle``。
"""

from typing import Any, Optional, Protocol, Tuple, runtime_checkable

from .core import Component
from .overlay.handle import OverlayHandle

__all__ = ["OverlayHandle", "OverlayHost"]


@runtime_checkable
class OverlayHost(Protocol):
    """0.7 窗口浮层宿主协议（历史兼容；O5.1 删除）。

    目标模型见 ADR 0004：宿主是可配置、可嵌套的 ``OverlayHost`` 组件，
    ``Window`` 只提供能力与动作。
    """

    content_stack: Any

    def show_overlay(
        self,
        component: Component,
        *,
        layer: str = "modal",
        barrier: Optional[bool] = None,
        index: Optional[int] = None,
        owner: Optional[Component] = None,
    ) -> OverlayHandle:
        """显示浮层并返回句柄（owner 卸载时级联销毁，默认归宿主窗口）"""
        ...

    def hide_overlay(self, component: Component) -> None:
        """隐藏浮层（出栈但保留实例）"""
        ...

    def dispose_overlay(self, component: Component) -> None:
        """销毁浮层（出栈并从组件树移除）"""
        ...

    @property
    def overlays(self) -> Tuple[Component, ...]:
        """当前浮层（从底到顶）"""
        ...
