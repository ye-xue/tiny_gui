"""
ErrorBoundary 错误边界组件

子树内 effect / 控制流 builder 抛异常 → 销毁子组件、显示 fallback(e)；
支持 reset() 恢复重建（对齐 SolidJS ErrorBoundary 的边界语义）。
"""

from typing import Callable, List, Optional, cast

from ...core.logger import logger
from ...core.reactive import Owner, create_owner, create_signal, owner_scope
from ..core import Component


class ErrorBoundary(Component):
    """
    错误边界组件

    捕获范围（对齐 SolidJS ErrorBoundary）：
    - 子树内 effect 抛出的异常（owner 链 error_handler 路由）
    - 控制流 / 边界 child builder 构造期间抛出的异常
    不捕获用户事件回调中的异常（on_click 等由业务自行处理）。

    异常状态自身也是信号（`boundary.error()`），可通过 `reset()` 清除错误并
    重建子树。

    使用示例：
        boundary = ErrorBoundary(
            fallback=lambda e: Text(text=f"出错: {e}"),
            child=lambda: TodoList(data),
        )
        ...
        boundary.reset()  # 恢复：清空错误并重建 child
    """

    _fallback: Optional[Callable[[BaseException], Component]]
    _boundary_owner: Optional[Owner]

    @property
    def child(self):
        return self._child_builder

    @child.setter
    def child(self, value):
        self._child_builder = value
        if self._is_mounted:
            self._rebuild_child()

    @property
    def fallback(self):
        return self._fallback

    @fallback.setter
    def fallback(self, value):
        if value is not None and not callable(value):
            raise TypeError(
                "ErrorBoundary 的 fallback 必须是接收异常的 builder 函数，"
                f"收到 {type(value).__name__}"
            )
        self._fallback = value
        if self._is_mounted and self._error_getter() is not None:
            self._show_fallback()

    @property
    def error(self):
        """异常信号 getter（无错误时为 None）"""
        return self._error_getter

    def __init__(
        self,
        child: Optional[Callable[[], Component]] = None,
        fallback: Optional[Callable[[BaseException], Component]] = None,
        key=None,
    ):
        """
        Args:
            child: 业务子树构造函数（无参 thunk，返回**单个** Component）
            fallback: 错误构造函数，接收异常对象并返回**单个** Component；
                      默认 None = 出错时整体隐藏
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._child_builder = child
        self._fallback = fallback
        self._current_children: List[Component] = []
        self._boundary_owner = None
        self._showing: Optional[str] = None  # "child" / "fallback" / None
        self._building = False
        self._error_getter, self._set_error = create_signal(cast(Optional[BaseException], None))

    def reset(self) -> None:
        """清除错误状态并重建 child（恢复语义）"""
        if self._error_getter() is None:
            return
        self._set_error(None)
        if self._is_mounted:
            self._rebuild_child()

    # ---------------- 错误路由 ----------------

    def _handle_error(self, exc: BaseException) -> None:
        """owner 链 error_handler：子树 effect 异常时切换 fallback"""
        logger.debug("ErrorBoundary caught: %s", exc)
        self._set_error(exc)
        if not self._is_mounted:
            return
        if self._building:
            return  # 构建期间由 _rebuild_child 统一处理，避免重入
        self._show_fallback()

    # ---------------- 子树构建 ----------------

    def _rebuild_child(self) -> None:
        """（重）建业务子树：新建边界 owner 并绑定 error_handler"""
        self._destroy_child()
        if self._child_builder is None:
            self._showing = None
            self.visible = False
            return

        self._building = True
        child: Optional[Component] = None
        try:
            owner = create_owner()
            owner.error_handler = self._handle_error
            self._boundary_owner = owner
            with owner_scope(owner):
                child = self._child_builder()
        except Exception as exc:
            # builder 构造期间异常（控制流 builder 等）
            self._set_error(exc)
            logger.debug("ErrorBoundary caught during build: %s", exc)
        finally:
            self._building = False

        if self._error_getter() is not None:
            if child is not None and hasattr(child, "unmount"):
                child.unmount()  # 未附加的成功构造物需清理订阅
            self._show_fallback()
            return

        if not isinstance(child, Component):
            raise TypeError(
                f"ErrorBoundary 的 child 必须返回 Component 实例，实际返回: {type(child).__name__}"
            )
        self._attach_child(child, "child")

    def _show_fallback(self) -> None:
        self._destroy_child()
        if self._fallback is None:
            self._showing = None
            self.visible = False
            return
        exc = self._error_getter()
        if exc is None:
            # 防御：无错误状态不应展示 fallback
            self._showing = None
            self.visible = False
            return
        child = self._fallback(exc)
        if not isinstance(child, Component):
            raise TypeError(
                f"ErrorBoundary 的 fallback 必须返回 Component 实例，实际返回: {type(child).__name__}"
            )
        self._attach_child(child, "fallback")

    def _attach_child(self, child: Component, showing: str) -> None:
        child.parent = self
        if self._is_mounted and hasattr(child, "mount"):
            child.mount()
        self._current_children.append(child)
        self._children.append(child)
        self._showing = showing
        self.visible = True
        self.request_layout()

    def _destroy_child(self) -> None:
        # 边界 owner 销毁：级联清理子树内 effect（含 error_handler 挂载点）
        if self._boundary_owner is not None:
            self._boundary_owner.dispose()
            self._boundary_owner = None
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()
        self.request_layout()

    # ---------------- 生命周期 ----------------

    def mount(self):
        super().mount()
        # 已处于错误状态（如构造后立即 mount）时直接显示 fallback
        if self._error_getter() is not None:
            self._show_fallback()
        else:
            self._rebuild_child()

    def unmount(self):
        self._destroy_child()
        self._showing = None
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # 控制流组件：不承担布局职责，直接透传父约束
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
