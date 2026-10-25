"""兼容模块：0.7 的 ``OverlayManager`` 名称（O1.2 起由 ``OverlayHost`` 实现）

真实实现已迁移到 :mod:`tiny_gui.ui.overlay.host`：

- ``OverlayHost`` 是公开的宿主组件（窗口内容根，可配置、可嵌套）；
- ``BaseLayer`` / ``OverlayLayer`` 保留名称，供分层渲染与过渡期测试使用；
- ``OverlayManager`` 只是 ``OverlayHost`` 的兼容别名，**新代码不得使用**，
  O5.1 删除本模块与别名。
"""

from .host import BaseLayer, OverlayHost, OverlayLayer

#: 0.7 兼容别名（O5.1 删除）
OverlayManager = OverlayHost

__all__ = ["BaseLayer", "OverlayLayer", "OverlayManager"]
