"""Portal 浮层挂载组件（0.7 兼容名，实现 = ``Overlay``）

O4.4 起 ``Portal`` 是 :class:`~tiny_gui.ui.overlay.overlay.Overlay` 的兼容别名：
把 child 采用到所属宿主的命名层（``layer="modal"`` 默认），生命周期、context
作用域、child/layer 变化重入全部由 ``Overlay`` 统一实现——不再有手工
``content_stack.push/pop`` 与 ``_pushed`` 状态机。

新代码请直接使用 ``Overlay``；Portal 在 0.8 迁移指南（O5.4）中说明替换路径。
"""

from typing import Optional

from ..core import Component
from ..overlay.overlay import Overlay


class Portal(Overlay):
    """0.7 兼容入口：声明式把 child 提升为浮层（委托 ``Overlay``）。"""

    def __init__(
        self,
        child: Optional[Component] = None,
        layer: Optional[str] = "modal",
        key=None,
        **kwargs,
    ):
        super().__init__(child=child, layer=layer, key=key, **kwargs)

    # ==================== 0.7 兼容内部状态/方法（只读或薄委托） ====================

    @property
    def _pushed(self) -> bool:
        """兼容只读属性：child 是否已采用到宿主层（等价 ``Overlay._adopted``）。"""
        return bool(self._adopted)

    def _push(self) -> None:
        self._attach_current()

    def _pop(self, destroy: bool = True) -> None:
        self._release_current(dispose=destroy)

    def _rebuild(self) -> None:
        self._on_layer_changed()


__all__ = ["Portal"]
