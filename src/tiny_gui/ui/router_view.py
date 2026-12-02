"""
路由视图组件 - 用于在窗口中显示当前路由的页面

支持嵌套路由：每个 RouterView 根据在嵌套链中的深度渲染对应层级的匹配路由。
组件无需在构造函数中接收 router 参数，可通过 self.get_router() 按需获取。
"""

from typing import Any, Dict, Optional, Tuple, cast

from ..core import Router, RouteRecord
from ..core.logger import logger
from .core import BoxConstraints, Component


class RouterView(Component):
    """
    路由视图组件

    根据当前路由动态渲染对应的页面组件。支持嵌套路由。
    需要配合 Router 使用。Router 通过 Window(router=...) 注册，
    RouterView 自动沿父链获取，无需手动传入。

    声明式用法（自动绑定，无需手动 on_navigate）：
        router = Router(
            routes=[
                {'path': '/', 'component': HomePage},
                {'path': '/about', 'component': AboutPage},
            ],
            initial='/',
        )

        window = Window(
            title="路由示例",
            child=RouterView(),
            router=router,
        )
        window.run()

    命令式用法（手动绑定，向后兼容）：
        router = Router()
        router.add_route('/home', HomePage)

        router_view = RouterView()
        def on_navigate(route_record):
            router_view.update_route(route_record)
        router.on_navigate(on_navigate)

        window = Window(child=router_view, router=router)
        window.run()

    嵌套路由：
        class UserPage(Column):
            def __init__(self, **kwargs):
                self.child_view = RouterView()
                super().__init__(children=[
                    Text(text="用户页"),
                    self.child_view,  # 深度为 1，渲染子路由
                ])
    """

    def __init__(self, default_route: Optional[str] = None, key=None):
        """
        创建路由视图

        Args:
            default_route: 默认路由路径，创建后自动导航到此路径
            key: 组件标识键
        """
        super().__init__(key=key)
        self._router: Optional[Router] = None  # 不再通过构造参数设置，沿父链自动获取
        self._default_route = default_route
        self.current_component: Optional[Component] = None
        self.current_route: Optional[RouteRecord] = None
        self._auto_bound = False  # 是否已自动绑定 router 回调

    def on_mount(self):
        """挂载后尽早绑定 router 导航回调（layout 中保留一次幂等兜底）。"""
        super().on_mount()
        self._auto_bind_router()

    def on_unmount(self):
        """卸载时注销 router 回调，避免浮层/页面反复挂载后回调泄漏。"""
        if self._auto_bound:
            router = self.get_router()
            if router is not None:
                router.off_navigate(self._on_router_navigate)
            self._auto_bound = False
        super().on_unmount()

    # ---- router 获取 ----

    def get_router(self) -> Optional[Router]:
        """
        获取路由器：沿父链查找 RouterView 或 Window

        查找顺序：
        1. 自身 _router（构造时传入）
        2. 父链中的 RouterView（嵌套路由继承）
        3. 父链中的 Window（从窗口获取，类似 Vue 的 provide/inject）

        Returns:
            Router 实例，如果找不到则返回 None
        """
        if self._router is not None:
            return self._router
        node = self.parent
        while node:
            if isinstance(node, RouterView):
                return node.get_router()
            node_router = getattr(node, "_router", None)
            if node_router is not None:
                return cast(Router, node_router)
            node = node.parent
        return None

    # ---- 深度计算 ----

    def _get_depth(self) -> int:
        """
        计算当前 RouterView 在嵌套链中的深度

        顶层 RouterView 深度为 0，其子组件中的 RouterView 深度为 1，以此类推。

        Returns:
            深度值
        """
        depth = 0
        node = self.parent
        while node:
            if isinstance(node, RouterView):
                depth += 1
            node = node.parent
        return depth

    # ---- 路由记录选择 ----

    def _get_matched_record(self) -> Optional[RouteRecord]:
        """
        获取当前深度对应的匹配路由记录

        Returns:
            匹配的记录，如果当前深度没有匹配项则返回 None
        """
        router = self.get_router()
        if not router:
            return None
        matched = router.get_matched_routes()
        depth = self._get_depth()
        if depth < len(matched):
            return matched[depth]
        return None

    # ---- 子组件 ----

    @property
    def virtual_children(self) -> list:
        """
        虚拟子组件：当前路由的组件

        Returns:
            包含 current_component 的列表（如果存在）
        """
        if self.current_component and isinstance(self.current_component, Component):
            return [self.current_component]
        return []

    # ---- 导航更新 ----

    def update_route(self, route_record: Optional[RouteRecord] = None):
        """
        接收导航通知，根据深度选择对应的匹配记录来更新内部组件

        Args:
            route_record: 导航回调传入的记录（保留参数兼容性；实际使用 _get_matched_record）
        """
        self._sync_record()
        self.request_layout()

    # ---- 焦点处理（F-INFRA-11） ----
    #
    # 路由切换会卸载旧页面：历史实现只在卸载链路里被动清空焦点（``_detach_from_window``），
    # 键盘用户随之失去焦点。这里在替换前后主动处理：
    # - 切换前焦点在旧页面内 → 先清空（不依赖卸载副作用）；
    # - 新页面挂载后 → 把焦点移到新页面第一个可聚焦组件（树序 = Tab 序）；
    # - 新页面无可聚焦件 / 切换前焦点不在旧页面内 → 保持既有行为不变。

    def _focus_manager(self):
        """当前窗口的 ``FocusManager``（未挂载 / 无窗口时 None）。"""
        window = self.get_root_window()
        return getattr(window, "focus_manager", None) if window is not None else None

    @staticmethod
    def _is_in_subtree(component, root) -> bool:
        """``component`` 是否位于 ``root`` 子树内（沿逻辑父链，含浮层声明归属）。"""
        if component is None or root is None:
            return False
        node = component
        while node is not None:
            if node is root:
                return True
            node = getattr(node, "logical_parent", None)
        return False

    def _focus_is_inside(self, root) -> bool:
        """当前焦点是否位于 ``root`` 子树内。"""
        manager = self._focus_manager()
        if manager is None or root is None:
            return False
        return self._is_in_subtree(manager.get_focused(), root)

    def _release_focus_from(self, root) -> bool:
        """焦点在 ``root`` 子树内时主动清空；返回是否发生了清空。"""
        if not self._focus_is_inside(root):
            return False
        manager = self._focus_manager()
        if manager is not None:
            manager.clear_focus()
        return True

    def _focus_first_in(self, root) -> bool:
        """把焦点移到 ``root`` 子树内第一个可聚焦组件（无候选时保持清空）。"""
        manager = self._focus_manager()
        if manager is None or root is None:
            return False
        for component in manager.focus_order():
            if not self._is_in_subtree(component, root):
                continue
            manager.request_focus(component)
            if manager.get_focused() is component:
                return True
        return False

    def _sync_record(self):
        """
        同步当前深度对应的匹配记录。如果已变化，重建内部组件。

        供顶层 RouterView 的 update_route 和嵌套 RouterView 的 layout 使用。
        嵌套 RouterView 不直接接收 update_route 调用，而是通过 layout 惰性同步。
        """
        record = self._get_matched_record()

        if record is None:
            if self.current_component is not None:
                self._clear_component_internal()
            return

        # 基于内容比较：路径、参数、查询、组件类都相同时跳过重建
        if self.current_route is not None and self._is_same_route(self.current_route, record):
            return

        self.current_route = record
        self._rebuild_component_internal(record)

    @staticmethod
    def _is_same_route(old_record: RouteRecord, new_record: RouteRecord) -> bool:
        """比较两个路由记录是否相同（路径、参数、查询、组件类）"""
        if old_record.path != new_record.path:
            return False
        if old_record.params != new_record.params:
            return False
        if old_record.query != new_record.query:
            return False
        old_comp = old_record.config.component if old_record.config else None
        new_comp = new_record.config.component if new_record.config else None
        if old_comp is not new_comp:
            return False
        return True

    def _clear_component_internal(self):
        """清除当前组件（内部方法，不触发 request_layout）"""
        old = self.current_component
        # 焦点主动处理（F-INFRA-11）：焦点在旧页面内时先清空，不依赖卸载副作用。
        self._release_focus_from(old)
        self.current_component = None
        self.current_route = None
        if old is not None and isinstance(old, Component):
            if old in self._children:
                # remove_child 负责 unmount + 清 parent；绕过树直接 unmount
                # 会留下 parent 悬挂的孤儿组件。
                self.remove_child(old)
            elif getattr(old, "_is_mounted", False):
                old.unmount()

    def _rebuild_component_internal(self, record: RouteRecord):
        """根据匹配记录重建内部组件（内部方法，不触发 request_layout）。"""
        old_component = self.current_component
        # 切换前先记录焦点是否落在被替换的旧页面内，并主动清空（F-INFRA-11）。
        focus_was_inside = self._release_focus_from(old_component)

        component_class = record.config.component if record.config else None
        if component_class:
            merged_params, merged_query = self._get_merged_params()
            # builder 语义：在组件 context 作用域内构建，路由页内的
            # use_context 才能读到上层 Provider（P1 / §23）。
            self.current_component = self._run_builder(
                lambda: self._create_component(
                    component_class, record, merged_params, merged_query
                )
            )
        else:
            self.current_component = None

        # 卸载旧组件（走组件树：unmount + 解除 parent）
        if (
            old_component is not None
            and isinstance(old_component, Component)
            and old_component is not self.current_component
        ):
            if old_component in self._children:
                self.remove_child(old_component)
            elif getattr(old_component, "_is_mounted", False):
                old_component.unmount()

        # 连接新组件到组件树：add_child 负责挂载并在生效 context 作用域内
        # 执行 mount（旧实现只赋 parent 不入 _children，命中/布局/绘制各写一份）
        new_component = self.current_component
        if isinstance(new_component, Component) and new_component not in self._children:
            self.add_child(new_component)

        # 焦点恢复（F-INFRA-11）：切换前焦点在旧页面内 → 新页面挂载后移到第一个
        # 可聚焦组件；新页面无可聚焦件则保持清空。无焦点 / 焦点在页面外不改变行为。
        if focus_was_inside:
            self._focus_first_in(new_component)

    def _get_merged_params(self):
        """
        合并匹配链中所有路由记录的参数

        子路由组件需要访问父路由的参数（如 /user/:id 中的 id），
        类似 Vue Router 的 $route.params 行为。

        Returns:
            (merged_params, merged_query) 元组
        """
        merged_params: Dict[str, Any] = {}
        merged_query: Dict[str, Any] = {}
        router = self.get_router()
        if router:
            for matched_record in router.get_matched_routes():
                merged_params.update(matched_record.params)
                merged_query.update(matched_record.query)
        return merged_params, merged_query

    def _create_component(
        self, component_class, record: RouteRecord, merged_params: Optional[dict] = None, merged_query: Optional[dict] = None
    ):
        """创建组件实例"""
        router = self.get_router()

        # 函数 / 工厂
        if callable(component_class) and not isinstance(component_class, type):
            try:
                import inspect

                sig = inspect.signature(component_class)
                params_dict: Dict[str, Any] = {**record.params, **record.query}
                if merged_params:
                    for k, v in merged_params.items():
                        if k in sig.parameters and k not in params_dict:
                            params_dict[k] = v
                if merged_query:
                    for k, v in merged_query.items():
                        if k in sig.parameters and k not in params_dict:
                            params_dict[k] = v
                # 注入 router 参数
                if router and "router" in sig.parameters and "router" not in params_dict:
                    params_dict["router"] = router
                return component_class(**params_dict)
            except TypeError:
                try:
                    return component_class()
                except TypeError:
                    return None

        # 类
        if isinstance(component_class, type):
            import inspect

            try:
                sig = inspect.signature(component_class.__init__)  # type: ignore[misc]
                params_dict = {}

                for param_name, param_value in record.params.items():
                    if param_name in sig.parameters:
                        params_dict[param_name] = param_value

                for param_name, param_value in record.query.items():
                    if param_name in sig.parameters:
                        params_dict[param_name] = param_value

                if merged_params:
                    for param_name, param_value in merged_params.items():
                        if param_name in sig.parameters and param_name not in params_dict:
                            params_dict[param_name] = param_value

                if merged_query:
                    for param_name, param_value in merged_query.items():
                        if param_name in sig.parameters and param_name not in params_dict:
                            params_dict[param_name] = param_value

                # 注入 router 参数
                if router and "router" in sig.parameters and "router" not in params_dict:
                    params_dict["router"] = router

                return component_class(**params_dict)
            except Exception:
                logger.warning("[RouterView] 使用参数创建组件 %s 失败，尝试无参构造", component_class, exc_info=True)
                try:
                    return component_class()
                except Exception:
                    logger.error("[RouterView] 无参创建组件 %s 失败", component_class, exc_info=True)
                    return None

        # 已是实例
        return component_class

    # ---- 事件注册 ----

    def _auto_bind_router(self):
        """
        自动绑定 router 的 on_navigate 回调（仅顶层 RouterView 执行一次）

        绑定后，router 导航时会自动调用 update_route，
        无需用户手动注册 router.on_navigate(callback)。
        仅对深度为 0 的顶层 RouterView 执行绑定。
        """
        if self._auto_bound:
            return
        router = self.get_router()
        if not router:
            return
        # 仅顶层 RouterView 绑定，嵌套 RouterView 通过 layout 惰性同步
        if self._get_depth() == 0:
            router.on_navigate(self._on_router_navigate)
            self._auto_bound = True

    def _on_router_navigate(self, route_record: RouteRecord):
        """router on_navigate 回调，触发同步和重布局"""
        self._sync_record()
        self.request_layout()

    # ---- 布局 ----

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局当前路由组件"""
        # 自动绑定 router 回调（首次 layout 时执行）
        self._auto_bind_router()

        # 初始导航：优先使用 Router.initial，其次使用 default_route
        if self.current_route is None:
            router = self.get_router()
            if router:
                initial_path = None
                if router._initial and not router._initial_navigated:
                    initial_path = router._initial
                    router._initial_navigated = True
                elif self._default_route:
                    initial_path = self._default_route
                    self._default_route = None

                if initial_path:
                    # 直接执行导航，push 会触发 on_navigate 回调，
                    # 回调中 _sync_record 会设置 current_route，
                    # 然后本函数继续执行正常的布局逻辑
                    router.push(initial_path)

        self._sync_record()

        child: Optional[Component] = None
        if isinstance(self.current_component, Component):
            child = self.current_component

        if child is not None:
            child_w, child_h = child.layout(constraints)
            child.set_bounds_internal(0, 0, child_w, child_h)
            self.width, self.height = constraints.constrain(child_w, child_h)
        else:
            self.width, self.height = constraints.constrain(0, 0)

        return (self.width, self.height)

    # ---- 渲染 ----

    def render(self, context):
        """渲染当前路由的组件"""
        if self.current_component and isinstance(self.current_component, Component):
            self.current_component.paint(context)

    # ---- 尺寸 ----

    def get_preferred_size(self):
        """获取首选大小（无路由组件时返回 (0, 0) 表示自适应，由父约束决定）"""
        if self.current_component and isinstance(self.current_component, Component):
            return self.current_component.get_preferred_size()
        return (0, 0)
