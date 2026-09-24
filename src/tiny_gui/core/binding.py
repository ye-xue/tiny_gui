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
        # 声明式属性（ui/attributes.py 的 ReactiveAttr）：绑定 effect 经
        # ``_raw_setter`` 协议写入解析后的值（不重复响应式判断/绑定清理）。
        # 通过方法名鸭子类型识别，避免 core → ui 反向依赖。
        raw_setter: Optional[Callable[..., Any]] = getattr(attr, "_raw_setter", None)
        if raw_setter is not None:
            return raw_setter
    return None


def bind(target: Any, **kwargs) -> Callable[[], None]:
    cleanups: list = []

    for prop_name, getter in kwargs.items():
        if not is_reactive(getter):
            setattr(target, prop_name, getter)
            continue

        original_fset = _get_original_setter(target, prop_name)

        def make_update(name: str, g: Callable[[], Any], fset):
            def update():
                if fset:
                    fset(target, g())
                else:
                    setattr(target, name, g())

            return update

        # detached=True：绑定 effect 不注册为外层 owner 的 child。否则外层
        # effect（如 For 的 each 绑定）重跑时的级联清理会销毁被复用
        # 子组件的订阅，产生"可见但永不更新"的僵尸组件。
        # 初始值同步由 effect 首次执行完成（创建即执行一次），不做额外
        # 预赋值——避免副作用 setter 被连续执行两遍，也避免在 bind 发生于
        # 外层 effect 内部时给其添加假依赖。
        cleanup = create_effect(make_update(prop_name, getter, original_fset), detached=True)
        cleanups.append(cleanup)

    def unbind():
        for c in cleanups:
            c()

    return unbind
