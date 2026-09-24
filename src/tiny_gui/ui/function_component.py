"""
函数组件（SolidJS 风格：组件函数 = setup，只执行一次）

- @component 把 ``fn(props) -> Component`` 包装为工厂：``LabeledCounter(label=..., initial=...)``
- Props 惰性求值：值为响应式 getter 时每次读取重新求值（父→子响应式透传，父 fn 不重跑）
- FunctionComponent 在 on_mount 中执行 fn（owner 树已建立，fn 内 create_effect 归属组件
  生命周期），fn 的返回值作为唯一 child（layout 约束透传，不承担布局）
- 重挂载：保留 fn + Props 引用，再次 mount 重建子树
"""

import functools
import inspect
from typing import Any, Callable, Dict, List

from ..core.logger import logger
from ..core.reactive import is_reactive
from .core import Component


class Props:
    """函数组件属性容器：惰性解析响应式值

    - 响应式 getter：每次读取重新求值（返回当前值）
    - 普通 callable：warning 后原样返回（对齐 Show.when 的告警先例）
    - 静态值：直接返回
    - children：子插槽（通常为 builder thunk），可通过 ``props.children`` 调用构建
    """

    def __init__(self, values: Dict[str, Any], children: Any = None):
        object.__setattr__(self, "_values", dict(values))
        object.__setattr__(self, "children", children)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        values = object.__getattribute__(self, "_values")
        if name not in values:
            raise AttributeError(f"Props 中不存在 {name!r}；可用属性: {sorted(values)}")
        value = values[name]
        if is_reactive(value):
            return value()
        if callable(value):
            logger.warning(
                "Props.%s 是普通 callable（无响应式标记），将原样返回且不会随信号更新。"
                "响应式值请传 create_signal/create_memo 的 getter",
                name,
            )
            return value
        return value

    def get(self, name: str, default: Any = None) -> Any:
        """读取属性（缺失时返回默认值，不抛 AttributeError）"""
        values = object.__getattribute__(self, "_values")
        if name not in values:
            return default
        value = values[name]
        if is_reactive(value):
            return value()
        return value

    def __contains__(self, name: str) -> bool:
        return name in object.__getattribute__(self, "_values")

    def __repr__(self) -> str:
        return f"Props({sorted(object.__getattribute__(self, '_values').keys())})"


class FunctionComponent(Component):
    """函数组件宿主：on_mount 执行 fn（setup），结果作为唯一 child

    用户不直接构造，使用 ``@component`` 装饰器工厂创建。
    """

    def __init__(self, fn: Callable[[Props], Component], props: Props, key=None):
        super().__init__(key=key)
        self._fn = fn
        self._props = props
        # _current_children 最多只持有一个元素（fn 返回单个 Component）
        self._current_children: List[Component] = []

    @property
    def props(self) -> Props:
        return self._props

    @property
    def fn(self) -> Callable[[Props], Component]:
        return self._fn

    def on_mount(self):
        # on_mount 在组件生命周期 owner 上下文中执行（见 Component.mount）：
        # fn 内 create_effect / on_cleanup 自动归属组件生命周期
        self._build()

    def _build(self):
        result = self._fn(self._props)
        if not isinstance(result, Component):
            raise ValueError(
                f"函数组件 {getattr(self._fn, '__name__', self._fn)!r} 必须返回 Component 实例，"
                f"实际返回: {type(result).__name__}"
            )
        result.parent = self
        if self._is_mounted and hasattr(result, "mount"):
            result.mount()
        self._current_children.append(result)
        self._children.append(result)
        self.request_layout()

    def _destroy_child(self):
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()
        self.request_layout()

    def unmount(self):
        self._destroy_child()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # 函数组件不承担布局职责：直接把父约束透传给 fn 返回的组件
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


def component(fn: Callable[[Props], Component]) -> Callable[..., FunctionComponent]:
    """装饰器：把 ``fn(props) -> Component`` 包装为函数组件工厂

    使用示例：
        @component
        def LabeledCounter(props):
            # fn 只执行一次（setup）；props.label 每次读取重新求值
            count, set_count = create_signal(props.initial or 0)
            return Row(children=[
                Text(text=create_memo(lambda: f"{props.label}: {count()}")),
                Button(text="+", on_click=lambda: set_count.update(lambda c: c + 1)),
            ])

        root = LabeledCounter(label="计数", initial=5)  # 工厂调用，返回 Component

    约定：
    - 工厂只接受关键字参数（props）；保留参数 ``key`` 传给宿主组件
    - ``children`` 为子插槽：传 builder thunk（fn 内调用），
      也可直接传 Component（内部包装为 thunk）
    - fn 必须返回 Component 实例，否则运行时报 ValueError
    """
    if not callable(fn):
        raise TypeError(f"@component 需要可调用对象，收到 {type(fn).__name__}")
    try:
        if len(inspect.signature(fn).parameters) < 1:
            raise TypeError("@component 装饰的函数必须接收 props 参数：fn(props) -> Component")
    except (TypeError, ValueError):
        pass  # 签名不可探测时按可调用处理

    @functools.wraps(fn)
    def factory(*args: Any, **kwargs: Any) -> FunctionComponent:
        if args:
            raise TypeError("函数组件工厂只接受关键字参数（props）")
        values = dict(kwargs)
        key = values.pop("key", None)
        children = values.pop("children", None)
        if isinstance(children, Component):
            child_component = children
            children = lambda: child_component  # noqa: E731 便捷：直接传 Component 时包装为 thunk
        props = Props(values, children=children)
        return FunctionComponent(fn, props, key=key)

    return factory


__all__ = ["Props", "FunctionComponent", "component"]
