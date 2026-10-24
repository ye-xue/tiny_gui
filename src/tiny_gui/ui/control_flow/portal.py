"""
Portal 浮层挂载组件

把 child 提升为所属 Window 的浮层（语义层级 layer），
对齐 Flutter Portal / SolidJS Portal：子树脱离原父容器的布局/裁剪，
由窗口浮层宿主按栈序绘制在内容之上。

生命周期（对齐 ContentStack 契约，§13）：
- mount 时入栈（入栈即入窗口树并挂载），unmount 时出栈并销毁 child（销毁权随组件树）
- child 变化 / layer 变化时重新入栈
"""

from typing import Optional

from ..core import Component


class Portal(Component):
    """
    浮层挂载组件

    child 渲染进 Window 浮层宿主（content_stack 记录的顺序），Portal 自身
    不参与布局（尺寸 0×0，不绘制）。适用于把子树提升到全局浮层（不受父容器
    裁剪/滚动影响）。

    使用示例：
        Portal(
            child=Modal(...),
            layer="modal",
        )
    """

    _child: Optional[Component]
    _layer: str

    @property
    def child(self):
        return self._child

    @child.setter
    def child(self, value):
        if self._child is value:
            return
        if self._is_mounted:
            # 先出栈/销毁旧 child，再入栈新 child
            self._pop(destroy=True)
            self._child = value
            self._push()
        else:
            self._child = value

    @property
    def layer(self):
        return self._layer

    @layer.setter
    def layer(self, value):
        if self._layer == value:
            return
        self._layer = value
        if self._is_mounted:
            # 层级变化：出栈后重新入栈（不销毁 child）
            self._pop(destroy=False)
            self._push()

    def __init__(
        self,
        child: Optional[Component] = None,
        layer: str = "modal",
        key=None,
    ):
        """
        Args:
            child: 要挂载到浮层的组件（None = 不入栈）
            layer: 浮层语义层级（"modal" / "tooltip" / "notification" 等，
                   决定默认 opaque 事件穿透行为）
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._child = None
        self._layer = layer
        self._pushed = False

        # property 参数走 setter
        self.child = child

    def _push(self) -> None:
        if self._child is None or self._pushed:
            return
        if not isinstance(self._child, Component):
            raise TypeError(
                f"Portal 的 child 必须是 Component 实例，收到 {type(self._child).__name__}"
            )
        window = self.get_root_window()
        if window is None or not hasattr(window, "content_stack"):
            raise RuntimeError("Portal 必须挂载在 Window 组件树中（找不到 content_stack）")

        # 入栈即挂载（ContentStack 契约）：浮层组件成为窗口根下的真实子组件，
        # 布局/命中/卸载由组件树统一负责；Portal 只负责转交与 context 作用域。
        self._run_builder(
            lambda: window.content_stack.push(
                self._child, layer_name=self._layer, owner=self
            )
        )
        self._pushed = True

    def _pop(self, destroy: bool) -> None:
        if not self._pushed:
            return
        window = self.get_root_window()
        if window is not None and hasattr(window, "content_stack"):
            if destroy:
                window.content_stack.dispose(self._child)
            else:
                window.content_stack.pop(self._child)
        self._pushed = False
        if destroy and self._child is not None:
            if self._child.parent is not None and getattr(self._child, "_is_mounted", False):
                # 非 stack-only（组件树其他位置拥有）时由所有者卸载；这里兜底
                self._child.unmount()

    def _rebuild(self) -> None:
        self._pop(destroy=True)
        self._push()

    def mount(self):
        super().mount()
        self._push()

    def unmount(self):
        self._pop(destroy=True)
        super().unmount()

    # Portal 自身不参与布局与绘制（child 在浮层栈中绘制）
    def layout(self, constraints):
        return constraints.constrain(0, 0)

    def render(self, context):
        return


__all__ = ["Portal"]
