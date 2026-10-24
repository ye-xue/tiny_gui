"""浮层宿主层（OverlayManager / BaseLayer / OverlayLayer）

窗口内容模型（C 方案）：
- ``Window`` 仍是平台/框架根组件（hwnd、渲染器、事件循环、焦点、动画等）；
- ``OverlayManager`` 是 Window 唯一的直接子组件（``Window._children == [manager]``）；
- 内容区统一收敛到 ``BaseLayer``（多子组件）；
- 每个浮层条目独占一个 ``OverlayLayer``（单子组件），层序 = z 序 = 栈序。
"""

from .overlay_manager import BaseLayer, OverlayLayer, OverlayManager
from .placement import OverlayPlacement, OverlaySide, resolve_overlay_position

__all__ = [
    "BaseLayer",
    "OverlayLayer",
    "OverlayManager",
    "OverlayPlacement",
    "OverlaySide",
    "resolve_overlay_position",
]
