"""
Dynamic 类型响应式切换组件

component 变化时卸载旧子树、构建新子树（SolidJS Dynamic 语义）；
props dict 透传构造参数（值可为响应式 getter，由目标组件自动绑定）。
"""

from typing import Any, Callable, Dict, List, Optional

from ..core import Component


class Dynamic(Component):
    """
    类型响应式切换组件

    - component：Component 类或工厂函数（``@component`` 工厂）；可为响应式 getter
    - props：传给 component 的构造参数 dict（浅拷贝存储）
    - component / props 变化时重建子树；component 为 None 时整体隐藏

    使用示例：
        selected, set_selected = create_signal("home")
        components = {"home": HomePage, "about": AboutPage}

        Dynamic(
            component=create_memo(lambda: components[selected()]),
            props={"title": "页面"},
        )
    """

    _component: Optional[Callable[..., Component]]
    _props: Dict[str, Any]

    @property
    def component(self):
        return self._component

    @component.setter
    def component(self, value):
        if self._component is value:
            return
        self._component = value
        if self._is_mounted:
            self._rebuild()

    @property
    def props(self) -> Dict[str, Any]:
        return self._props

    @props.setter
    def props(self, value: Dict[str, Any]):
        normalized = dict(value) if value else {}
        if self._props == normalized:
            return
        self._props = normalized
        if self._is_mounted:
            self._rebuild()

    def __init__(
        self,
        component: Optional[Callable[..., Component]] = None,
        props: Optional[Dict[str, Any]] = None,
        key=None,
    ):
        """
        Args:
            component: Component 类或工厂函数（None = 隐藏）；支持响应式 getter
            props: 构造参数 dict（值可为响应式 getter）
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._component = None
        self._props = {}
        self._current_children: List[Component] = []

        # property 参数走 setter
        self.props = props if props is not None else {}
        self.component = component

    def _rebuild(self):
        self._destroy_child()
        factory = self.component
        if factory is None:
            self.visible = False
            return
        if not callable(factory):
            raise TypeError(
                f"Dynamic 的 component 必须是 Component 类或工厂函数，收到 {type(factory).__name__}"
            )

        child = factory(**self.props)
        if not isinstance(child, Component):
            raise ValueError(
                f"Dynamic 的 component 构造结果必须是 Component 实例，实际返回: {type(child).__name__}"
            )

        child.parent = self
        if self._is_mounted and hasattr(child, "mount"):
            child.mount()
        self._current_children.append(child)
        self._children.append(child)
        self.visible = True
        self.request_layout()

    def _destroy_child(self):
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()
        self.request_layout()

    def mount(self):
        super().mount()
        self._rebuild()

    def unmount(self):
        self._destroy_child()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # 控制流组件：直接透传父约束（最多一个子组件）
        if not self._current_children:
            return constraints.constrain(0, 0)

        child = self._current_children[0]
        if not child.visible:
            return constraints.constrain(0, 0)

        child_w, child_h = child.layout(constraints)

        if child_w == float("inf"):
            child_w = int(constraints.max_width) if constraints.max_width != float("inf") else 100
        if child_h == float("inf"):
            child_h = 100

        child.set_bounds_internal(0, 0, child_w, child_h)

        return constraints.constrain(child_w, child_h)

    def render(self, context):
        for child in self._current_children:
            child.paint(context)


__all__ = ["Dynamic"]
