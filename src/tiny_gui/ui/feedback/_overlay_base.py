"""兼容 re-export：浮层组件基类已迁至 ``ui/overlay/component.py``（A8）

生产代码请从 ``tiny_gui.ui.overlay.component``（或公共面
``tiny_gui.ui.OverlayComponent``）导入；本模块只保留旧路径兼容，
后续版本移除。
"""

from ..overlay.component import (
    COMMAND_DESTROY_DELAY_MS,
    OverlayComponent,
    _AnimatedOverlayBase,
    destroy_component_from_window,
    resolve_command_window,
    schedule_overlay_destroy,
)

__all__ = [
    "COMMAND_DESTROY_DELAY_MS",
    "OverlayComponent",
    "_AnimatedOverlayBase",
    "destroy_component_from_window",
    "resolve_command_window",
    "schedule_overlay_destroy",
]
