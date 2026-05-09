"""
独立的数据绑定层 — 桥接响应式数据与组件属性

设计原则：
- 组件完全不感知响应式系统（无需 import reactive）
- bind() 是唯一公开 API，负责创建/管理 effect 订阅
- 返回 cleanup 函数，由调用方决定生命周期
"""

from typing import Callable, Any
from .reactive import create_effect, is_reactive


def bind(component: Any, **kwargs) -> Callable[[], None]:
    """
    将 Signal / Computed 绑定到组件属性，返回 cleanup 函数。

    组件不需要导入任何响应式模块——只需要定义普通的 @property.setter。

    用法：
        count, set_count = create_signal(0)
        text_comp = Text(text="loading...")

        cleanup = bind(text_comp, text=count)
        set_count(5)   # text_comp.text 自动变为 5
        cleanup()      # 停止绑定

    也支持一次性绑定多个属性：
        bind(comp, text=signal_a, font_size=signal_b)

    Args:
        component: 任意带有可写属性的对象（通常是 Component 子类实例）
        **kwargs: 属性名 → Signal/Computed getter 或静态值

    Returns:
        unbind() 函数，调用后停止所有绑定
    """
    cleanups: list = []

    for prop_name, getter in kwargs.items():
        if not is_reactive(getter):
            setattr(component, prop_name, getter)
            continue

        setattr(component, prop_name, getter())

        def make_update(name: str, g: Callable[[], Any]):
            def update():
                setattr(component, name, g())

            return update

        cleanup = create_effect(make_update(prop_name, getter))
        cleanups.append(cleanup)

    def unbind():
        for c in cleanups:
            c()

    return unbind
