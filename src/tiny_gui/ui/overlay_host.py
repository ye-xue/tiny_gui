"""浮层宿主（OverlayHost）协议与浮层句柄

B 方案（OverlayHost）的公开契约：

- **宿主**：`Window` 承担 OverlayHost 角色——内容与浮层都是窗口组件树中的
  真实子组件；浮层参与布局、挂载/卸载、resize 通知与事件注册。
- **浮层栈**：`Window.content_stack` 只记录浮层顺序与 barrier，不保存内容条目。
- **句柄**：`show_overlay()` 返回 `OverlayHandle`，`close()` 隐藏复用，
  `dispose()` 销毁并卸载。

`OverlayHost` 是结构化协议（Protocol）：任何实现以下方法的窗口对象都可作为
浮层宿主；`Window` 无需显式继承即可满足。
"""

from typing import Any, Optional, Protocol, Tuple, runtime_checkable

from .core import Component


class OverlayHandle:
    """``OverlayHost.show_overlay`` 返回的浮层句柄。

    - ``close()``：隐藏浮层（出栈，实例保留，可再次 show）
    - ``dispose()``：销毁浮层（出栈并从组件树移除，触发 unmount）

    句柄不拥有组件；组件仍由窗口组件树/调用方持有。
    """

    def __init__(self, window: Any, component: Component):
        self._window = window
        self._component = component

    @property
    def component(self) -> Component:
        """句柄对应的浮层组件"""
        return self._component

    @property
    def is_open(self) -> bool:
        """浮层当前是否在栈中（可见/参与命中）"""
        return bool(self._window.content_stack.contains(self._component))

    def close(self) -> None:
        """隐藏浮层（不销毁）"""
        self._window.hide_overlay(self._component)

    def dispose(self) -> None:
        """销毁浮层（从窗口组件树移除）"""
        self._window.dispose_overlay(self._component)

    def __repr__(self) -> str:
        return f"OverlayHandle(component={type(self._component).__name__}, open={self.is_open})"


@runtime_checkable
class OverlayHost(Protocol):
    """窗口浮层宿主协议（`Window` 结构化实现）。

    浮层是宿主组件树中的真实子组件；宿主要负责：

    - 把栈外浮层挂到组件树并挂载（入栈即入树）
    - 出栈时隐藏保留实例、dispose 时移除并卸载
    - 布局/绘制/命中时按「内容区 → 浮层栈序」处理
    """

    content_stack: Any

    def show_overlay(
        self,
        component: Component,
        *,
        layer: str = "modal",
        barrier: Optional[bool] = None,
        index: Optional[int] = None,
    ) -> OverlayHandle:
        """显示浮层并返回句柄"""
        ...

    def hide_overlay(self, component: Component) -> None:
        """隐藏浮层（出栈但保留实例）"""
        ...

    def dispose_overlay(self, component: Component) -> None:
        """销毁浮层（出栈并从组件树移除）"""
        ...

    @property
    def overlays(self) -> Tuple[Component, ...]:
        """当前浮层（从底到顶）"""
        ...
