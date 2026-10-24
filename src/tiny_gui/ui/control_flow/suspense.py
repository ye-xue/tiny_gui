"""
Suspense 异步边界组件

子树内存在 pending resource → 销毁子组件、显示 fallback；
全部完成 → 重建子组件（对齐 SolidJS Suspense 的 pending 注册表语义）。
"""

from typing import Callable, List, Optional

from ...core.reactive import Owner
from ...core.resource import suspense_scope
from ..core import Component
from ._base import _SingleChildControlFlow


class Suspense(_SingleChildControlFlow):
    """
    异步数据边界组件

    子树内读取的 resource 处于 pending 时，切换到 `fallback`；
    全部完成后重新构建并显示 `child`。

    协作机制（pending 注册表，D6）：
    - resource 读取时沿 Suspense 边界栈注册到**最近**边界；
    - 边界维护 pending 资源集合，集合 空 ⇄ 非空 翻转时切换 fallback/child；
    - 嵌套 Suspense 各自处理自己的 pending（内层优先，外层不受内层影响）。

    child / fallback 均为 builder thunk（返回单个 Component）；Suspense 是控制流
    组件，不承担布局职责，layout 直接透传父约束。

    使用示例：
        data, controls = create_resource(fetch_todos)

        Suspense(
            fallback=lambda: Spinner(),
            child=lambda: TodoList(data),
        )
    """

    _fallback: Optional[Callable[[], Component]]

    @property
    def child(self):
        return self._child_builder

    @child.setter
    def child(self, value):
        self._child_builder = value
        if self._is_mounted:
            self._rebuild()

    @property
    def fallback(self):
        return self._fallback

    @fallback.setter
    def fallback(self, value):
        if value is not None and not callable(value):
            raise TypeError(
                "Suspense 的 fallback 必须是返回 Component 的 builder 函数（thunk），"
                f"收到 {type(value).__name__}"
            )
        self._fallback = value
        if self._is_mounted and self._pending_resources:
            self._show_fallback()

    def __init__(
        self,
        child: Optional[Callable[[], Component]] = None,
        fallback: Optional[Callable[[], Component]] = None,
        key=None,
    ):
        """
        Args:
            child: 业务子树构造函数（无参 thunk，返回**单个** Component）
            fallback: pending 期间显示的占位构造函数（无参 thunk；
                      默认 None = pending 期间整体隐藏）
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._child_builder = child
        self._fallback = fallback
        self._current_children: List[Component] = []
        # 当前子树（child / fallback）的 owner：builder 内创建的 resource 等
        # 随子树切换销毁（ADR 0001）
        self._child_owner: Optional[Owner] = None
        self._pending_resources: set = set()
        self._showing: Optional[str] = None  # "child" / "fallback" / None
        self._building = False

    # ---------------- resource 边界协议 ----------------

    def _on_resource_state_changed(self, resource, pending: bool) -> None:
        """resource pending 状态变化回调（由 Resource 调用）"""
        if not self._is_mounted:
            return
        if pending:
            self._pending_resources.add(resource)
        else:
            self._pending_resources.discard(resource)
        if self._building:
            return  # 构建期间不重入，构建结束后统一 _sync
        self._sync()

    def _sync(self) -> None:
        if self._pending_resources:
            if self._showing != "fallback":
                self._show_fallback()
        else:
            if self._showing != "child":
                self._rebuild()

    # ---------------- 子树构建 ----------------

    def _rebuild(self) -> None:
        """重建业务子树（清空 pending 集合，构建期间重新注册）"""
        self._building = True
        try:
            self._pending_resources.clear()
            self._destroy_child()
            self._build_child()
        finally:
            self._building = False
        # 构建期间读取的 pending 资源已注册；若仍 pending 则切 fallback
        if self._pending_resources:
            self._show_fallback()

    def _build_child(self) -> None:
        if self._child_builder is None:
            self._showing = None
            self.visible = False
            return

        owner = self._create_subtree_owner()
        try:
            with suspense_scope(self):
                child = self._run_builder(self._child_builder, _owner=owner)
        except Exception:
            self._release_subtree_owner(owner)
            raise

        if not isinstance(child, Component):
            self._release_subtree_owner(owner)
            raise TypeError(
                f"Suspense 的 child 必须返回 Component 实例，实际返回: {type(child).__name__}"
            )
        self._attach_child(child, "child", owner)

    def _show_fallback(self) -> None:
        # _building 守卫：fallback 子树挂载期间读取的 resource 注册到 pending
        # 集合后直接返回（避免 _sync 重入 _show_fallback 造成半构建状态）
        self._building = True
        try:
            self._destroy_child()
            if self._fallback is None:
                self._showing = None
                self.visible = False
                return
            owner = self._create_subtree_owner()
            try:
                child = self._run_builder(self._fallback, _owner=owner)
            except Exception:
                self._release_subtree_owner(owner)
                raise
            if not isinstance(child, Component):
                self._release_subtree_owner(owner)
                raise TypeError(
                    f"Suspense 的 fallback 必须返回 Component 实例，实际返回: {type(child).__name__}"
                )
            self._attach_child(child, "fallback", owner)
        finally:
            self._building = False

    def _attach_child(self, child: Component, showing: str, owner: Optional[Owner] = None) -> None:
        child.parent = self
        # 在 suspense 边界作用域内挂载：子树组件 on_mount / 首次构建期间
        # 读取的 resource 也注册到本边界（不限于 builder 直接构造期）
        with suspense_scope(self):
            self._mount_child(child)
        self._current_children.append(child)
        self._children.append(child)
        self._child_owner = owner
        self._showing = showing
        self.visible = True
        self.request_layout()

    def _destroy_child(self) -> None:
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()
        self._release_subtree_owner(self._child_owner)
        self._child_owner = None
        self.request_layout()

    # ---------------- 生命周期 ----------------

    def mount(self):
        super().mount()
        self._rebuild()

    def unmount(self):
        self._destroy_child()
        self._pending_resources.clear()
        self._showing = None
        super().unmount()

