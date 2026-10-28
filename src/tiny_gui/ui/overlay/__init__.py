"""浮层宿主层（OverlayHost / BaseLayer / OverlayLayer / Overlay / 句柄）

窗口内容模型（O5，ADR 0004）：

- ``Window`` 是平台/框架根组件（hwnd、渲染器、事件循环、焦点、动画等）；
- ``OverlayHost`` 是 Window 唯一的直接子组件（``Window._children == [host]``），
  公开、可配置、可嵌套；
- 内容区收敛到 ``BaseLayer``（多子组件）；
- 宿主持有有序**命名层** ``OverlayLayer``（``loading`` / ``modal`` / ``message`` /
  ``notification`` / ``popover`` / ``tooltip`` / ``fullscreen``），层顺序 = z 序；
  层内子节点顺序 = 层内 z 序；一个层一个视觉组 token；
- ``Overlay`` 是声明式包装器，``OverlayHandle`` 是命令式句柄；
- 0.7 的浮层栈 / 宿主管理器公开面已删除，只保留宿主组件与句柄。
"""

from ._defaults import LAYER_BARRIER_DEFAULTS
from .component import OverlayComponent
from .handle import OverlayHandle
from .host import (
    DEFAULT_LAYERS,
    LAYER_ALIASES,
    BaseLayer,
    OverlayHost,
    OverlayLayer,
)
from .overlay import Overlay
from .placement import OverlayPlacement, OverlaySide, resolve_overlay_position

__all__ = [
    "BaseLayer",
    "DEFAULT_LAYERS",
    "LAYER_ALIASES",
    "LAYER_BARRIER_DEFAULTS",
    "Overlay",
    "OverlayComponent",
    "OverlayHandle",
    "OverlayHost",
    "OverlayLayer",
    "OverlayPlacement",
    "OverlaySide",
    "resolve_overlay_position",
]
