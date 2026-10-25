"""浮层宿主层（OverlayHost / BaseLayer / OverlayLayer / OverlayPlacement）

窗口内容模型（O1.2，ADR 0004）：

- ``Window`` 是平台/框架根组件（hwnd、渲染器、事件循环、焦点、动画等）；
- ``OverlayHost`` 是 Window 唯一的直接子组件（``Window._children == [host]``），
  公开、可配置、可嵌套；
- 内容区收敛到 ``BaseLayer``（多子组件）；
- 宿主持有有序**命名层** ``OverlayLayer``（``loading`` / ``modal`` / ``message`` /
  ``notification`` / ``popover`` / ``tooltip`` 等），层顺序 = z 序；层内子节点顺序 =
  层内 z 序；一个层一个视觉组 token；
- ``OverlayManager`` 是 0.7 兼容别名（O5.1 删除），Window 不再直接使用。
"""

from .handle import OverlayHandle
from .host import (
    DEFAULT_LAYERS,
    LAYER_BAND_ORDER,
    LAYER_BARRIER_DEFAULTS,
    BaseLayer,
    OverlayHost,
    OverlayLayer,
)
from .overlay import Overlay
from .placement import OverlayPlacement, OverlaySide, resolve_overlay_position

#: 0.7 兼容别名（O5.1 删除）
OverlayManager = OverlayHost

__all__ = [
    "BaseLayer",
    "DEFAULT_LAYERS",
    "LAYER_BAND_ORDER",
    "LAYER_BARRIER_DEFAULTS",
    "Overlay",
    "OverlayHandle",
    "OverlayHost",
    "OverlayLayer",
    "OverlayManager",
    "OverlayPlacement",
    "OverlaySide",
    "resolve_overlay_position",
]
