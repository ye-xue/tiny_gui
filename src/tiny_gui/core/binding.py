"""
独立的数据绑定层 — 桥接响应式数据与组件属性

设计原则：
- 组件完全不感知响应式系统（无需 import reactive）
- bind() 是唯一公开 API，负责创建/管理 effect 订阅
- 返回 cleanup 函数，由调用方决定生命周期
"""

from typing import Any, Callable, Optional

from .reactive import create_effect, is_reactive


def _get_original_setter(component: Any, prop_name: str) -> Optional[Callable]:
    for cls in type(component).__mro__:
        attr = cls.__dict__.get(prop_name)
        if isinstance(attr, property) and attr.fset is not None:
            original = getattr(attr.fset, "_original_fset", None)
            return original if original else attr.fset
    return None


def bind(component: Any, **kwargs) -> Callable[[], None]:
    cleanups: list = []

    for prop_name, getter in kwargs.items():
        if not is_reactive(getter):
            setattr(component, prop_name, getter)
            continue

        original_fset = _get_original_setter(component, prop_name)
        if original_fset is not None:
            original_fset(component, getter())
        else:
            setattr(component, prop_name, getter())

        def make_update(name: str, g: Callable[[], Any], fset):
            def update():
                if fset:
                    fset(component, g())
                else:
                    setattr(component, name, g())

            return update

        cleanup = create_effect(make_update(prop_name, getter, original_fset))
        cleanups.append(cleanup)

    def unbind():
        for c in cleanups:
            c()

    return unbind
