import logging

logger = logging.getLogger('tiny_gui')
"""
路由系统 - 页面导航管理

提供类似Web应用的路由功能，支持：
- 页面注册和导航
- 路由参数传递
- 路由守卫
- 历史记录管理
"""

from typing import Dict, Callable, Any, Optional, List


class RouteConfig:
    """路由配置"""

    def __init__(self, path: str, component: Any, name: str = "",
                 meta: Dict[str, Any] = None,
                 before_enter: Optional[Callable] = None,
                 before_leave: Optional[Callable] = None,
                 children: List['RouteConfig'] = None):
        self.path = path  # 路由路径，如 '/home', '/user/:id'
        self.component = component  # 组件类或组件实例
        self.name = name  # 路由名称（可选）
        self.meta = meta if meta is not None else {}  # 元数据
        self.before_enter = before_enter  # 进入前守卫
        self.before_leave = before_leave  # 离开前守卫
        self.children = children if children is not None else []  # 子路由


class RouteRecord:
    """路由记录（匹配后的路由）"""

    def __init__(self, path: str, params: Dict[str, str] = None,
                 query: Dict[str, str] = None,
                 config: Optional[RouteConfig] = None,
                 children: List['RouteRecord'] = None):
        self.path = path  # 实际完整路径
        self.params = params if params is not None else {}  # 路由参数
        self.query = query if query is not None else {}  # 查询参数
        self.config = config  # 路由配置
        self.children = children if children is not None else []  # 子路由匹配记录


class Router:
    """
    路由器 - 管理页面导航
    
    声明式用法：
        router = Router(
            routes=[
                {'path': '/', 'component': HomePage, 'name': 'home'},
                {'path': '/about', 'component': AboutPage},
                {'path': '/user/:id', 'component': UserPage, 'children': [
                    {'path': 'profile', 'component': UserProfilePage},
                ]},
            ],
            initial='/',
            fallback=NotFoundPage,
        )
    
    命令式用法：
        router = Router()
        router.add_route('/home', HomePage)
        router.add_route('/user/:id', UserProfilePage)
        router.push('/home')
    """
    
    def __init__(self, routes: List[Any] = None, initial: str = None,
                 fallback: Any = None):
        """
        Args:
            routes: 路由配置列表，每项可以是：
                - RouteConfig 对象
                - (path, component) 元组
                - {'path': '...', 'component': ..., ...} 字典
            initial: 初始路由路径，首次布局时自动导航到此路径
            fallback: 404 回退组件类，当路由未匹配时使用
        """
        self._routes: Dict[str, RouteConfig] = {}  # 路径 -> 配置
        self._named_routes: Dict[str, RouteConfig] = {}  # 名称 -> 配置
        self._current_route: Optional[RouteRecord] = None
        self._matched_routes: List[RouteRecord] = []  # 嵌套匹配链（从根到叶）
        self._history: List[List[RouteRecord]] = []  # 历史记录（每项是完整匹配链）
        self._on_navigate_callbacks: List[Callable] = []  # 导航回调列表
        self._fallback_component: Optional[Any] = fallback  # 404 回退组件
        self._initial: Optional[str] = initial  # 初始路由
        self._initial_navigated: bool = False  # 是否已执行初始导航
        
        # 声明式路由注册
        if routes:
            for route in routes:
                self._add_route_from_config(route)
    
    def add_route(self, path: str, component: Any, name: str = "", 
                  meta: Dict[str, Any] = None,
                  before_enter: Optional[Callable] = None,
                  before_leave: Optional[Callable] = None,
                  children: List[Any] = None):
        """
        添加路由
        
        Args:
            path: 路由路径，支持参数如 '/user/:id'
            component: 组件类或组件工厂函数
            name: 路由名称（可选，用于命名路由）
            meta: 元数据
            before_enter: 进入前守卫函数
            before_leave: 离开前守卫函数
            children: 子路由列表，每项可以是：
                - RouteConfig 对象
                - (path, component) 元组
                - {'path': '...', 'component': ..., ...} 字典
        """
        normalized_children = [self._normalize_child(c) for c in (children or [])]
        
        config = RouteConfig(
            path=path,
            component=component,
            name=name,
            meta=meta or {},
            before_enter=before_enter,
            before_leave=before_leave,
            children=normalized_children,
        )
        
        self._routes[path] = config
        
        if name:
            self._named_routes[name] = config
    
    def _add_route_from_config(self, route: Any):
        """
        从声明式配置添加路由（支持 RouteConfig / 元组 / 字典）
        """
        if isinstance(route, RouteConfig):
            self._routes[route.path] = route
            if route.name:
                self._named_routes[route.name] = route
            return

        if isinstance(route, tuple) and len(route) >= 2:
            self.add_route(route[0], route[1])
            return

        if isinstance(route, dict):
            self.add_route(
                path=route.get('path', ''),
                component=route.get('component'),
                name=route.get('name', ''),
                meta=route.get('meta'),
                before_enter=route.get('before_enter'),
                before_leave=route.get('before_leave'),
                children=route.get('children'),
            )
            return

        raise TypeError(f"Invalid route format: {type(route)}")

    def navigate_initial(self) -> bool:
        """
        执行初始导航（仅执行一次）

        由 RouterView 在首次布局时调用，或由用户手动调用。
        如果设置了 initial 且尚未导航，则自动 push 到初始路由。

        Returns:
            是否执行了初始导航
        """
        if self._initial and not self._initial_navigated:
            self._initial_navigated = True
            return self.push(self._initial)
        return False

    @staticmethod
    def _normalize_child(child: Any) -> 'RouteConfig':
        """将子路由条目统一转换为 RouteConfig"""
        if isinstance(child, RouteConfig):
            return child
        if isinstance(child, tuple) and len(child) >= 2:
            return RouteConfig(path=child[0], component=child[1])
        if isinstance(child, dict):
            return RouteConfig(
                path=child.get('path', ''),
                component=child.get('component'),
                name=child.get('name', ''),
                meta=child.get('meta', {}),
                before_enter=child.get('before_enter'),
                before_leave=child.get('before_leave'),
                children=[Router._normalize_child(c) for c in child.get('children', [])],
            )
        raise TypeError(f"Invalid child route format: {type(child)}")
    
    def push(self, path: str, query: Dict[str, str] = None):
        """
        导航到指定路径
        
        Args:
            path: 目标路径，如 '/home' 或 '/user/123'
            query: 查询参数字典
        """
        # 解析路径和查询参数
        if '?' in path:
            path_part, query_string = path.split('?', 1)
            parsed_query = self._parse_query_string(query_string)
            if query:
                parsed_query.update(query)
        else:
            path_part = path
            parsed_query = query or {}
        
        # 匹配路由（嵌套匹配）
        matched_routes = self._match_routes(path_part, parsed_query)
        
        if not matched_routes:
            if self._fallback_component:
                matched_routes = [RouteRecord(
                    path=path_part,
                    params={},
                    query=parsed_query,
                    config=RouteConfig(path=path_part, component=self._fallback_component),
                )]
            else:
                logger.warning("[Router] Warning: No match for path '%s'", path_part)
                return False
        
        # 执行离开前守卫（最外层当前路由）
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, matched_routes[0]):
                    return False
        
        # 执行进入前守卫（匹配链中每个路由）
        for record in matched_routes:
            if record.config and record.config.before_enter:
                if not record.config.before_enter(record, self._current_route):
                    return False
        
        # 保存当前匹配链到历史
        if self._matched_routes:
            self._history.append(self._matched_routes)
        
        # 更新当前匹配链
        self._matched_routes = matched_routes
        self._current_route = matched_routes[-1]  # 最深层
        
        # 触发导航回调
        for callback in self._on_navigate_callbacks:
            callback(self._current_route)
        
        logger.debug("[Router] Navigated to: %s", path)
        return True
    
    def back(self):
        """返回上一页"""
        if not self._history:
            logger.debug("[Router] No history to go back")
            return False
        
        previous_matched = self._history.pop()
        
        # 执行离开前守卫
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, previous_matched[-1]):
                    return False
        
        # 执行进入前守卫
        for record in previous_matched:
            if record.config and record.config.before_enter:
                if not record.config.before_enter(record, self._current_route):
                    return False
        
        self._matched_routes = previous_matched
        self._current_route = previous_matched[-1]
        
        for callback in self._on_navigate_callbacks:
            callback(self._current_route)
        
        logger.debug("[Router] Go back")
        return True
    
    def replace(self, path: str, query: Dict[str, str] = None):
        """
        替换当前路由（不添加到历史）
        
        Args:
            path: 目标路径
            query: 查询参数
        """
        # 解析路径
        if '?' in path:
            path_part, query_string = path.split('?', 1)
            parsed_query = self._parse_query_string(query_string)
            if query:
                parsed_query.update(query)
        else:
            path_part = path
            parsed_query = query or {}
        
        # 匹配路由
        matched_routes = self._match_routes(path_part, parsed_query)
        
        if not matched_routes:
            if self._fallback_component:
                matched_routes = [RouteRecord(
                    path=path_part,
                    params={},
                    query=parsed_query,
                    config=RouteConfig(path=path_part, component=self._fallback_component),
                )]
            else:
                logger.warning("[Router] Warning: No match for path '%s'", path_part)
                return False
        
        # 执行守卫
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, matched_routes[0]):
                    return False
        
        for record in matched_routes:
            if record.config and record.config.before_enter:
                if not record.config.before_enter(record, self._current_route):
                    return False
        
        # 直接替换，不添加到历史
        self._matched_routes = matched_routes
        self._current_route = matched_routes[-1]
        
        for callback in self._on_navigate_callbacks:
            callback(self._current_route)
        
        logger.debug("[Router] Replaced to: %s", path)
        return True
    
    def get_current_route(self) -> Optional[RouteRecord]:
        """获取当前路由（最深层匹配）"""
        return self._current_route
    
    def get_matched_routes(self) -> List[RouteRecord]:
        """获取当前完整的嵌套匹配链（从根到叶）"""
        return self._matched_routes.copy()
    
    def get_current_component(self) -> Optional[Any]:
        """获取当前路由的组件"""
        if self._current_route and self._current_route.config:
            return self._current_route.config.component
        return None
    
    def on_navigate(self, callback: Callable[[RouteRecord], None]):
        """
        注册导航回调（支持多个回调）

        Args:
            callback: 导航时调用的回调函数，接收RouteRecord参数
        """
        self._on_navigate_callbacks.append(callback)
    
    def off_navigate(self, callback: Callable[[RouteRecord], None]):
        """
        移除导航回调

        Args:
            callback: 要移除的回调函数
        """
        if callback in self._on_navigate_callbacks:
            self._on_navigate_callbacks.remove(callback)
    
    def clear_history(self):
        """清空历史记录"""
        self._history.clear()
    
    def push_by_name(self, name: str, params: Dict[str, str] = None, query: Dict[str, str] = None):
        """
        通过路由名称导航
        
        Args:
            name: 路由名称
            params: 路由参数字典
            query: 查询参数字典
        """
        if name not in self._named_routes:
            logger.warning("[Router] Warning: No route named '%s'", name)
            return False
        
        config = self._named_routes[name]
        path = config.path
        
        # 替换参数化路由中的参数
        if params:
            for param_name, param_value in params.items():
                placeholder = f':{param_name}'
                if placeholder in path:
                    path = path.replace(placeholder, str(param_value))
        
        # 构建完整路径
        if query:
            query_string = '&'.join([f'{k}={v}' for k, v in query.items()])
            path = f"{path}?{query_string}"
        
        return self.push(path)
    
    def can_go_back(self) -> bool:
        """检查是否可以返回"""
        return len(self._history) > 0
    
    def set_fallback(self, fallback_component: Any):
        """
        设置默认回退组件（404页面）
        
        Args:
            fallback_component: 当路由未匹配时显示的组件
        """
        self._fallback_component = fallback_component
    
    def bind_active_key(self, component: Any, attr: str = 'active_key'):
        """
        绑定组件属性，使其自动跟随当前路由路径

        路由变化时自动将 component.attr 设置为当前路由路径。
        可用于 Menu、Tabs 等需要与路由同步激活状态的组件。

        用法：
            # Menu 同步（key 应与路由路径一致）
            router.bind_active_key(menu)

            # Tabs 同步
            router.bind_active_key(tabs)

            # 自定义属性名
            router.bind_active_key(breadcrumb, attr='current_path')

        Args:
            component: 目标组件
            attr: 要同步的属性名，默认 'active_key'
        """
        def _sync_active(route_record: RouteRecord):
            if route_record and hasattr(component, attr):
                setattr(component, attr, route_record.path)

        self.on_navigate(_sync_active)

        # 如果当前已有路由，立即同步
        if self._current_route and hasattr(component, attr):
            setattr(component, attr, self._current_route.path)
    
    def _match_routes(self, path: str, query: Dict[str, str]) -> List[RouteRecord]:
        """
        匹配路由（支持嵌套），返回从根到叶的匹配链
        
        Args:
            path: 完整路径，如 '/user/123/profile'
            query: 查询参数
            
        Returns:
            匹配链列表，如 [UserRecord, ProfileRecord]
        """
        segments = [s for s in path.strip('/').split('/') if s]
        return self._match_segments(segments, list(self._routes.values()), query, path)
    
    def _match_segments(
        self,
        segments: List[str],
        routes: List[RouteConfig],
        query: Dict[str, str],
        full_path: str,
    ) -> List[RouteRecord]:
        """
        递归匹配路径段
        
        Args:
            segments: 剩余待匹配的路径段
            routes: 当前层级的路由配置列表
            query: 查询参数
            full_path: 完整原始路径（用于记录）
            
        Returns:
            从当前层级到最深层的匹配链
        """
        for config in routes:
            # 将路由路径分割为段
            route_segments = [s for s in config.path.strip('/').split('/') if s]
            
            # 尝试从 segments 开头匹配 route_segments
            result = self._match_segment_list(segments, route_segments)
            if result is None:
                continue
            
            matched_count, params = result
            remaining = segments[matched_count:]
            
            record = RouteRecord(
                path=full_path,
                params=params,
                query=query,
                config=config,
            )
            
            # 如果还有剩余路径段且路由有子路由，继续递归
            if remaining:
                if config.children:
                    child_chain = self._match_segments(
                        remaining,
                        config.children,
                        query,
                        full_path,
                    )
                    if child_chain:
                        record.children = child_chain
                        return [record] + child_chain
                # 剩余路径段无法匹配（无子路由或子路由未匹配），跳过此路由
                continue
            
            record.children = []
            return [record]
        
        return []
    
    def _match_segment_list(
        self,
        path_segments: List[str],
        route_segments: List[str],
    ) -> Optional[tuple]:
        """
        尝试用 route_segments 匹配 path_segments 的开头部分
        
        Args:
            path_segments: 实际路径段
            route_segments: 路由模式段
            
        Returns:
            (匹配的段数, 参数字典) 或 None
        """
        if len(route_segments) > len(path_segments):
            return None
        
        params = {}
        for i, route_seg in enumerate(route_segments):
            path_seg = path_segments[i]
            if route_seg.startswith(':'):
                param_name = route_seg[1:]
                params[param_name] = path_seg
            elif route_seg != path_seg:
                return None
        
        return (len(route_segments), params)
    
    def _parse_query_string(self, query_string: str) -> Dict[str, str]:
        """
        解析查询字符串
        
        Args:
            query_string: 查询字符串，如 'key1=value1&key2=value2'
            
        Returns:
            查询参数字典
        """
        params = {}
        if not query_string:
            return params
        
        pairs = query_string.split('&')
        for pair in pairs:
            if '=' in pair:
                key, value = pair.split('=', 1)
                params[key] = value
            else:
                params[pair] = ''
        
        return params
    
    def __repr__(self):
        current_path = self._current_route.path if self._current_route else None
        return f"Router(routes={len(self._routes)}, current={current_path})"
