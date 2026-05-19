"""
路由视图组件 - 用于在窗口中显示当前路由的页面
"""

from typing import Any, Optional, Tuple
from ..core import Router, RouteRecord
from .core import Component, BoxConstraints
from .layouts import Column


class RouterView(Component):
    """
    路由视图组件
    
    根据当前路由动态渲染对应的页面组件。
    需要配合Router使用。
    
    使用示例：
        router = Router()
        router.add_route('/home', HomePage)
        router.add_route('/user/:id', UserProfilePage)
        
        # 创建路由视图
        router_view = RouterView(router)
        
        # 注册路由回调，更新视图
        def on_navigate(route_record):
            router_view.update_route(route_record)
        
        router.on_navigate(on_navigate)
    """
    
    def __init__(self, router: Router, renderer=None, key=None):
        super().__init__(key=key, renderer=renderer)
        self.router = router
        self.current_component = None
        self.current_route = None
    
    @property
    def virtual_children(self) -> list:
        """
        虚拟子组件：当前路由的组件
        
        Returns:
            包含current_component的列表（如果存在）
        """
        if self.current_component and isinstance(self.current_component, Component):
            return [self.current_component]
        return []
    
    def update_route(self, route_record: RouteRecord):
        """
        更新当前路由
        
        Args:
            route_record: 新的路由记录
        """
        self.current_route = route_record
        
        # ✅ 保存旧组件引用（用于生命周期管理）
        old_component = self.current_component
        
        # 获取组件（可能是类、函数或实例）
        component_class = route_record.config.component if route_record.config else None
        
        if component_class:
            # 检查是否是函数
            if callable(component_class) and not isinstance(component_class, type):
                # 是函数，直接调用
                try:
                    # 将params和query合并
                    import inspect
                    sig = inspect.signature(component_class)
                    params_dict = {**route_record.params, **route_record.query}
                    
                    # 添加router参数
                    if 'router' in sig.parameters:
                        params_dict['router'] = self.router
                    
                    self.current_component = component_class(**params_dict)
                except TypeError:
                    try:
                        self.current_component = component_class(router=self.router)
                    except TypeError:
                        self.current_component = component_class()
            elif isinstance(component_class, type):
                # 是类，创建实例
                import inspect
                
                try:
                    # 检查构造函数签名
                    sig = inspect.signature(component_class.__init__)
                    params_dict = {}
                    
                    # 添加 router 参数
                    if 'router' in sig.parameters:
                        params_dict['router'] = self.router
                    
                    # 添加路由参数（如 id 等）
                    for param_name, param_value in route_record.params.items():
                        if param_name in sig.parameters:
                            params_dict[param_name] = param_value
                    
                    # 尝试使用所有参数创建实例
                    self.current_component = component_class(**params_dict)
                except Exception:
                    import traceback
                    print(f"[RouterView] 使用参数创建组件 {component_class} 失败，尝试无参构造")
                    traceback.print_exc()
                    # 如果失败，尝试只传递 router
                    try:
                        self.current_component = component_class(router=self.router)
                    except Exception:
                        import traceback
                        print(f"[RouterView] 传递 router 创建组件 {component_class} 失败，尝试无参构造")
                        traceback.print_exc()
                        # 最后尝试无参构造
                        try:
                            self.current_component = component_class()
                        except Exception:
                            import traceback
                            print(f"[RouterView] Failed to create component {component_class}")
                            traceback.print_exc()
                            self.current_component = None
            else:
                # 已经是实例
                self.current_component = component_class
        else:
            self.current_component = None
        
        # ✅ 卸载旧组件（生命周期管理）
        if old_component is not None and isinstance(old_component, Component):
            old_component.unmount()
        
        # ✅ 将新组件连接到组件树：设置parent引用
        if self.current_component and isinstance(self.current_component, Component):
            self.current_component.parent = self
        
        # ✅ 重新注册新组件的事件（all_children已包含virtual_children）
        wm = self.get_window_manager()
        if wm and self.current_component:
            self._register_component_events(self.current_component, wm)
        
        # ✅ 标记需要重新布局 and 重新渲染
        self.request_layout()  # ← 已包含 _trigger_repaint()
    
    def _register_component_events(self, component, window_manager):
        """递归注册组件事件"""
        if hasattr(component, 'register_events') and callable(getattr(component, 'register_events')):
            component.register_events(window_manager)
        
        # 递归处理子组件
        if hasattr(component, 'children'):
            for child in component.children:
                self._register_component_events(child, window_manager)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局当前路由组件"""
        self.width = max(constraints.min_width, min(constraints.max_width, constraints.max_width))
        self.height = max(constraints.min_height, min(constraints.max_height, constraints.max_height))
        
        if self.current_component and isinstance(self.current_component, Component):
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=self.width,
                min_height=0,
                max_height=self.height,
            )
            child_w, child_h = self.current_component.layout(child_constraints)
            # ✅ 设置当前组件的边界，使其在RouterView内的相对位置为(0,0)
            self.current_component.set_bounds_internal(0, 0, child_w, child_h)
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染当前路由的组件"""
        # ✅ 首次渲染时注册事件（如果之前没有注册）
        if not hasattr(self, '_events_registered') or not self._events_registered:
            wm = self.get_window_manager()
            if wm and self.current_component:
                self._register_component_events(self.current_component, wm)
                self._events_registered = True
        
        if self.current_component:
            # 如果当前组件是Component类型，直接渲染
            if isinstance(self.current_component, Component):
                # 更新绝对坐标
                orig_x, orig_y = self.current_component.x, self.current_component.y
                self.current_component._absolute_x = self._absolute_x + orig_x
                self.current_component._absolute_y = self._absolute_y + orig_y
                self.current_component._absolute_dirty = False
                self.current_component.x = self.current_component._absolute_x
                self.current_component.y = self.current_component._absolute_y
                self.current_component.render(context)
                self.current_component.x = orig_x
                self.current_component.y = orig_y
            else:
                # 如果是其他类型（比如有render方法的类），调用其render方法
                if hasattr(self.current_component, 'render'):
                    rendered = self.current_component.render()
                    if isinstance(rendered, Component):
                        rendered.x = self.x
                        rendered.y = self.y
                        rendered.width = self.width
                        rendered.height = self.height
                        rendered.render(context)
        else:
            # 没有组件时显示空白
            pass
    
    def get_preferred_size(self):
        """获取首选大小"""
        if self.current_component and isinstance(self.current_component, Component):
            return self.current_component.get_preferred_size()
        return (800, 600)
