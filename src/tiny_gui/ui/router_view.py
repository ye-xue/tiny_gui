"""
路由视图组件 - 用于在窗口中显示当前路由的页面

支持嵌套路由：每个 RouterView 根据在嵌套链中的深度渲染对应层级的匹配路由。
组件无需在构造函数中接收 router 参数，可通过 self.get_router() 按需获取。
"""

from typing import Any, Optional, Tuple
from ..core import Router, RouteRecord
from .core import Component, BoxConstraints
from .layouts import Column


class RouterView(Component):
    """
    路由视图组件

    根据当前路由动态渲染对应的页面组件。支持嵌套路由。
    需要配合 Router 使用。

    使用示例：
        router = Router()
        router.add_route('/home', HomePage)
        router.add_route('/user/:id', UserPage, children=[
            RouteConfig(path='profile', component=UserProfilePage),
            RouteConfig(path='settings', component=UserSettingsPage),
        ])

        # 顶层路由视图
        router_view = RouterView(router)

        # UserPage 内部嵌套 RouterView（不需要传 router，自动继承）
        class UserPage(Column):
            def __init__(self, **kwargs):
                self.child_view = RouterView()
                super().__init__(children=[
                    Text(text="用户页"),
                    self.child_view,  # 深度为 1，渲染子路由
                ])

        # 注册导航回调
        def on_navigate(route_record):
            router_view.update_route(route_record)

        router.on_navigate(on_navigate)

    """

    def __init__(self, router=None, renderer=None, key=None):
        """
        创建路由视图

        Args:
            router: Router 实例。顶层 RouterView 需要显式传入；
                    嵌套的 RouterView 可省略，自动从父 RouterView 继承
            renderer: 渲染器
            key: 组件标识键
        """
        super().__init__(key=key, renderer=renderer)
        self._router = router  # None 表示从父 RouterView 继承
        self.current_component = None
        self.current_route = None
        self._events_registered = False

    # ---- router 获取 ----

    def get_router(self):
        """
        获取路由器：显式设置 > 从父 RouterView 继承

        Returns:
            Router 实例，如果找不到则返回 None
        """
        if self._router is not None:
            return self._router
        node = self.parent
        while node:
            if isinstance(node, RouterView):
                return node.get_router()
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

    def update_route(self, route_record: RouteRecord = None):
        """
        接收导航通知，根据深度选择对应的匹配记录来更新内部组件

        Args:
            route_record: 导航回调传入的记录（保留参数兼容性；实际使用 _get_matched_record）
        """
        self._sync_record()
        self.request_layout()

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

        if self.current_route is record:
            return  # 已同步

        self.current_route = record
        self._rebuild_component_internal(record)

    def _clear_component_internal(self):
        """清除当前组件（内部方法，不触发 request_layout）"""
        old = self.current_component
        self.current_component = None
        self.current_route = None
        if old is not None and isinstance(old, Component):
            old.unmount()

    def _rebuild_component_internal(self, record: RouteRecord):
        """根据匹配记录重建内部组件（内部方法，不触发 request_layout）"""
        old_component = self.current_component

        component_class = record.config.component if record.config else None
        if component_class:
            merged_params, merged_query = self._get_merged_params()
            self.current_component = self._create_component(component_class, record, merged_params, merged_query)
        else:
            self.current_component = None

        # 卸载旧组件
        if old_component is not None and isinstance(old_component, Component) and old_component is not self.current_component:
            old_component.unmount()

        # 连接新组件到组件树
        if self.current_component and isinstance(self.current_component, Component):
            self.current_component.parent = self

        # 注册事件
        wm = self.get_window_manager()
        if wm and self.current_component:
            self._register_component_events(self.current_component, wm)

    def _get_merged_params(self):
        """
        合并匹配链中所有路由记录的参数

        子路由组件需要访问父路由的参数（如 /user/:id 中的 id），
        类似 Vue Router 的 $route.params 行为。

        Returns:
            (merged_params, merged_query) 元组
        """
        merged_params = {}
        merged_query = {}
        router = self.get_router()
        if router:
            for matched_record in router.get_matched_routes():
                merged_params.update(matched_record.params)
                merged_query.update(matched_record.query)
        return merged_params, merged_query

    def _create_component(self, component_class, record: RouteRecord,
                          merged_params: dict = None, merged_query: dict = None):
        """创建组件实例"""

        # 函数 / 工厂
        if callable(component_class) and not isinstance(component_class, type):
            try:
                import inspect
                sig = inspect.signature(component_class)
                params_dict = {**record.params, **record.query}
                if merged_params:
                    for k, v in merged_params.items():
                        if k in sig.parameters and k not in params_dict:
                            params_dict[k] = v
                if merged_query:
                    for k, v in merged_query.items():
                        if k in sig.parameters and k not in params_dict:
                            params_dict[k] = v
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
                sig = inspect.signature(component_class.__init__)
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

                return component_class(**params_dict)
            except Exception:
                import traceback
                print(f"[RouterView] 使用参数创建组件 {component_class} 失败，尝试无参构造")
                traceback.print_exc()
                try:
                    return component_class()
                except Exception:
                    import traceback
                    print(f"[RouterView] Failed to create component {component_class}")
                    traceback.print_exc()
                    return None

        # 已是实例
        return component_class

    # ---- 事件注册 ----

    def _register_component_events(self, component, window_manager):
        """递归注册组件事件"""
        if hasattr(component, 'register_events') and callable(getattr(component, 'register_events')):
            component.register_events(window_manager)

        if hasattr(component, 'children'):
            for child in component.children:
                self._register_component_events(child, window_manager)

    # ---- 布局 ----

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局当前路由组件"""
        self._sync_record()

        if self.current_component and isinstance(self.current_component, Component):
            child_w, child_h = self.current_component.layout(constraints)
            self.current_component.set_bounds_internal(0, 0, child_w, child_h)
            self.width, self.height = constraints.constrain(child_w, child_h)
        else:
            self.width, self.height = constraints.constrain(0, 0)

        return (self.width, self.height)

    # ---- 渲染 ----

    def render(self, context):
        """渲染当前路由的组件"""
        if not hasattr(self, '_events_registered') or not self._events_registered:
            wm = self.get_window_manager()
            if wm and self.current_component:
                self._register_component_events(self.current_component, wm)
                self._events_registered = True

        if self.current_component:
            if isinstance(self.current_component, Component):
                self.current_component.render(context)
            else:
                if hasattr(self.current_component, 'render'):
                    rendered = self.current_component.render()
                    if isinstance(rendered, Component):
                        rendered.offset_x = self.offset_x
                        rendered.offset_y = self.offset_y
                        rendered.width = self.width
                        rendered.height = self.height
                        rendered.render(context)

    # ---- 尺寸 ----

    def get_preferred_size(self):
        """获取首选大小"""
        if self.current_component and isinstance(self.current_component, Component):
            return self.current_component.get_preferred_size()
        return (800, 600)