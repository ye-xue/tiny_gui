"""
Solid 风格门面（SolidJS-style facade）

一站式导入入口：响应式原语 / store / 异步数据 / 组件范式 / 控制流 / widget 全量
re-export，并提供 ``render()`` 一行启动。

使用示例：
    from tiny_gui.solid import Button, Row, Text, component, create_memo, create_signal, render

    @component
    def Counter(props):
        count, set_count = create_signal(0)
        return Row(children=[
            Text(text=create_memo(lambda: f"count: {count()}")),
            Button(text="+1", on_click=lambda: set_count.update(lambda c: c + 1)),
        ])

    render(lambda: Counter(), title="Counter Demo")

导入约定（对齐 AGENTS.md §20）：
- 本模块只做 re-export，不引入新机制；值类型/原语来自 core，组件来自 ui
- 表单开关 Switch 与控制流 Switch 重名：本门面导出**控制流 Switch**，
  表单开关请从 ``tiny_gui.ui`` 导入（其 ``Switch`` 即表单开关）
"""

from typing import Any, Callable, List, Union

from .core import (
    BackgroundTask,
    batch,
    create_context,
    create_effect,
    create_memo,
    create_resource,
    create_root,
    create_selector,
    create_signal,
    create_store,
    is_reactive,
    on,
    on_cleanup,
    produce,
    reconcile,
    run_in_background,
    untrack,
    unwrap,
    use_context,
)
from .ui import Component, Window
from .ui import __all__ as _ui_all
from .ui.control_flow import (
    Dynamic,
    ErrorBoundary,
    For,
    Index,
    Match,
    Portal,
    Provider,
    Show,
    Suspense,
    Switch,
)
from .ui.function_component import FunctionComponent, Props, component

# ============================================================
# widget 全量 re-export（PEP 562 惰性转发）
# ============================================================
# 不直接 `from .ui import *`：ui 的 __all__ 与上方显式导入（如控制流 Switch）
# 在静态分析下会产生重名冲突。模块级 __getattr__ 惰性转发保持"全量可用"，
# 同时让显式导入（含类型信息）优先。


def __getattr__(name: str):
    if name in _ui_all:
        from . import ui as _ui_module

        value = getattr(_ui_module, name)
        globals()[name] = value  # 缓存，后续访问不再走 __getattr__
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# 导出清单以“对象”形式声明（ruff 据此识别导入被使用；__all__ 由对象名生成）
_CORE_EXPORTS: List[Any] = [
    # 响应式原语
    create_signal,
    create_memo,
    create_effect,
    create_root,
    on_cleanup,
    on,
    batch,
    untrack,
    is_reactive,
    # key 化选择（列表选中态 O(1) 更新）
    create_selector,
    # 上下文注入（跨层级依赖传递）
    create_context,
    use_context,
    # store
    create_store,
    produce,
    reconcile,
    unwrap,
    # 异步数据
    create_resource,
    # 后台任务
    run_in_background,
    BackgroundTask,
]

_CONTROL_FLOW_EXPORTS: List[Any] = [
    # 控制流
    Show,
    Switch,
    Match,
    For,
    Index,
    Dynamic,
    Portal,
    Provider,
    Suspense,
    ErrorBoundary,
]

_COMPONENT_EXPORTS: List[Any] = [
    # 组件范式
    component,
    FunctionComponent,
    Props,
]


def _dedup(names):
    seen = set()
    out = []
    for name in names:
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def render(
    root: Union[Component, Callable[[], Component]],
    *,
    title: str = "Tiny GUI",
    width: int = 800,
    height: int = 600,
    **window_kwargs: Any,
) -> int:
    """一行启动：创建 Window 并运行主循环（便利层，不引入新机制）

    Args:
        root: Component 实例或无参工厂（工厂在 Window 创建后调用一次，便于
              工厂内创建 resource 时已有事件循环可用）
        title / width / height: 窗口参数
        **window_kwargs: 其余 Window 构造参数（icon_path / on_ready 等）

    Returns:
        退出码（正常退出为 0）

    使用示例：
        render(lambda: Counter(), title="计数", width=600, height=400)

    注意：Window 先于 root 工厂创建（工厂内创建的 resource 需要事件循环调度），
    工厂返回的组件随后挂载为 Window 子组件。
    """
    if not isinstance(root, Component) and not callable(root):
        raise TypeError(
            f"render 的 root 必须是 Component 实例或无参工厂，收到 {type(root).__name__}"
        )
    window = Window(title=title, width=width, height=height, **window_kwargs)
    content = root() if callable(root) else root
    if not isinstance(content, Component):
        raise TypeError(
            f"render 的 root 工厂必须返回 Component 实例，收到 {type(content).__name__}"
        )
    window.add_child(content)
    window.run()
    return 0


__all__ = _dedup(
    [item.__name__ for item in (*_CORE_EXPORTS, *_CONTROL_FLOW_EXPORTS, *_COMPONENT_EXPORTS)]
    + ["render"]
    + list(_ui_all)
)
