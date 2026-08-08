"""浮层组件基类

统一 Modal/Dialog/Drawer/Message/Notification/Fullscreen 等浮层组件的共性：

1. **OverlayStack 自动注册/注销**：通过 ``_overlay_layer_name`` 类属性声明语义层级，
   ``on_mount``/``on_unmount`` 自动注册/注销到所属 Window 的 OverlayStack。
2. **show/hide/close/toggle/is_open 语义**：基于基类 ``visible`` 属性，
   提供 show/hide/close/toggle/is_open 标准方法 + ``_on_show``/``_on_hide`` 扩展钩子。
3. **visible 代理**：直接复用 ``Component.visible``（``_visible`` + ``request_layout``）。
   子类如需代理到内部子组件状态（如 Dialog → Modal），重写 ``visible`` getter/setter。

设计动机：
- 消除各浮层组件中重复的 on_mount/on_unmount 注册逻辑
- 统一 visible 代理模式，避免 §13 文档中 ``hasattr``/``_root_window`` 防御式检查
  （``request_layout``/``request_repaint`` 已有 ``_is_mounted`` 守卫）
- 为 Message/Notification 等列表式浮层提供 OverlayStack 注册能力

子类配置：
- ``_overlay_layer_name``: 语义层级名称（None 表示不注册到 OverlayStack，
  如 Dialog 通过内部 Modal 间接注册、Drawer 作为普通子组件渲染）

子类扩展：
- ``_on_show()``: 显示时调用（如触发 on_open 回调）
- ``_on_hide()``: 隐藏时调用（如触发 on_close 回调）

子类可重写：
- ``visible`` getter/setter：代理到内部子组件状态（如 Dialog → Modal）
- ``show()`` / ``hide()``：自定义显示/隐藏逻辑（如 Dialog 代理到 Modal，
  Message 重写 show() 为"显示一条消息"）
"""

from typing import Optional

from ..core import Component


class _FullScreenHitTestMixin:
    """整屏浮层命中测试 mixin。

    Modal / Fullscreen 等"可见时拦截整屏点击"的浮层组件共用：
    子组件优先命中，回退自身（遮罩层拦截穿透）。

    要求宿主类提供 ``visible``（Modal 为基类 ``_visible``，
    Fullscreen 代理到 ``_active``，两者语义等价）。
    """

    def find_component_at(self, x: float, y: float):
        if not self.visible:
            return None

        if self._child and self._child in self._children:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self


class _OverlayComponentBase(Component):
    """浮层组件基类

    参考 Flutter Overlay + OverlayEntry 模式，统一浮层组件的生命周期管理。
    不重写 ``visible`` property，直接复用 ``Component.visible``。
    """

    _overlay_layer_name: Optional[str] = None

    def on_mount(self):
        super().on_mount()
        self._register_overlay()

    def on_unmount(self):
        self._unregister_overlay()
        super().on_unmount()

    def _register_overlay(self):
        """注册到所属 Window 的 OverlayStack。"""
        if self._overlay_layer_name is None:
            return
        root = self.get_root_window()
        if root is not None:
            root.overlay_stack.push(self, layer_name=self._overlay_layer_name)

    def _unregister_overlay(self):
        """从所属 Window 的 OverlayStack 注销。"""
        if self._overlay_layer_name is None:
            return
        root = self.get_root_window()
        if root is not None:
            root.overlay_stack.pop(self)

    def show(self):
        """显示浮层。

        幂等：已显示时调用无效果。
        触发 ``_on_show`` 钩子（子类可重写以触发 on_open 等回调）。
        """
        if self.visible:
            return
        self.visible = True
        self._on_show()

    def hide(self):
        """隐藏浮层。

        幂等：已隐藏时调用无效果。
        触发 ``_on_hide`` 钩子（子类可重写以触发 on_close 等回调）。
        """
        if not self.visible:
            return
        self.visible = False
        self._on_hide()

    def close(self):
        """关闭浮层（语义等于 hide）。"""
        self.hide()

    def toggle(self):
        """切换显示/隐藏状态。"""
        if self.visible:
            self.hide()
        else:
            self.show()

    def is_open(self) -> bool:
        """是否处于打开状态。"""
        return self.visible

    def _on_show(self):
        """子类扩展钩子：显示时调用（默认空实现）。"""
        pass

    def _on_hide(self):
        """子类扩展钩子：隐藏时调用（默认空实现）。"""
        pass
