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
from dataclasses import dataclass, field


@dataclass
class RouteConfig:
    """路由配置"""
    path: str  # 路由路径，如 '/home', '/user/:id'
    component: Any  # 组件类或组件实例
    name: str = ""  # 路由名称（可选）
    meta: Dict[str, Any] = field(default_factory=dict)  # 元数据
    before_enter: Optional[Callable] = None  # 进入前守卫
    before_leave: Optional[Callable] = None  # 离开前守卫


@dataclass
class RouteRecord:
    """路由记录（匹配后的路由）"""
    path: str  # 实际路径
    params: Dict[str, str] = field(default_factory=dict)  # 路由参数
    query: Dict[str, str] = field(default_factory=dict)  # 查询参数
    config: Optional[RouteConfig] = None  # 路由配置


class Router:
    """
    路由器 - 管理页面导航
    
    使用示例：
        router = Router()
        
        # 注册路由
        router.add_route('/home', HomePage)
        router.add_route('/user/:id', UserProfilePage)
        
        # 导航
        router.push('/home')
        router.push('/user/123')
        
        # 带查询参数
        router.push('/search?q=keyword')
    """
    
    def __init__(self):
        self._routes: Dict[str, RouteConfig] = {}  # 路径 -> 配置
        self._named_routes: Dict[str, RouteConfig] = {}  # 名称 -> 配置
        self._current_route: Optional[RouteRecord] = None
        self._history: List[RouteRecord] = []  # 历史记录
        self._on_navigate: Optional[Callable] = None  # 导航回调
    
    def add_route(self, path: str, component: Any, name: str = "", 
                  meta: Dict[str, Any] = None,
                  before_enter: Optional[Callable] = None,
                  before_leave: Optional[Callable] = None):
        """
        添加路由
        
        Args:
            path: 路由路径，支持参数如 '/user/:id'
            component: 组件类或组件工厂函数
            name: 路由名称（可选，用于命名路由）
            meta: 元数据
            before_enter: 进入前守卫函数
            before_leave: 离开前守卫函数
        """
        config = RouteConfig(
            path=path,
            component=component,
            name=name,
            meta=meta or {},
            before_enter=before_enter,
            before_leave=before_leave
        )
        
        self._routes[path] = config
        
        if name:
            self._named_routes[name] = config
    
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
        
        # 匹配路由
        route_record = self._match_route(path_part, parsed_query)
        
        if not route_record:
            logger.warning("[Router] Warning: No match for path '%s'", path_part)
            return False
        
        # 执行离开前守卫
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, route_record):
                    return False
        
        # 执行进入前守卫
        if route_record.config and route_record.config.before_enter:
            if not route_record.config.before_enter(route_record, self._current_route):
                return False
        
        # 保存当前路由到历史
        if self._current_route:
            self._history.append(self._current_route)
        
        # 更新当前路由
        self._current_route = route_record
        
        # 触发导航回调
        if self._on_navigate:
            self._on_navigate(route_record)
        
        logger.debug("[Router] Navigated to: %s", path)
        return True
    
    def back(self):
        """返回上一页"""
        if not self._history:
            logger.debug("[Router] No history to go back")
            return False
        
        previous_route = self._history.pop()
        
        # 执行离开前守卫
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, previous_route):
                    return False
        
        # 执行进入前守卫
        if previous_route.config and previous_route.config.before_enter:
            if not previous_route.config.before_enter(previous_route, self._current_route):
                return False
        
        self._current_route = previous_route
        
        if self._on_navigate:
            self._on_navigate(self._current_route)
        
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
        route_record = self._match_route(path_part, parsed_query)
        
        if not route_record:
            logger.warning("[Router] Warning: No match for path '%s'", path_part)
            return False
        
        # 执行守卫
        if self._current_route and self._current_route.config:
            before_leave = self._current_route.config.before_leave
            if before_leave:
                if not before_leave(self._current_route, route_record):
                    return False
        
        if route_record.config and route_record.config.before_enter:
            if not route_record.config.before_enter(route_record, self._current_route):
                return False
        
        # 直接替换，不添加到历史
        self._current_route = route_record
        
        if self._on_navigate:
            self._on_navigate(route_record)
        
        logger.debug("[Router] Replaced to: %s", path)
        return True
    
    def get_current_route(self) -> Optional[RouteRecord]:
        """获取当前路由"""
        return self._current_route
    
    def get_current_component(self) -> Optional[Any]:
        """获取当前路由的组件"""
        if self._current_route and self._current_route.config:
            return self._current_route.config.component
        return None
    
    def on_navigate(self, callback: Callable[[RouteRecord], None]):
        """
        注册导航回调
        
        Args:
            callback: 导航时调用的回调函数，接收RouteRecord参数
        """
        self._on_navigate = callback
    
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
    
    def _match_route(self, path: str, query: Dict[str, str]) -> Optional[RouteRecord]:
        """
        匹配路由
        
        Args:
            path: 路径
            query: 查询参数
            
        Returns:
            匹配的路由记录，未匹配返回None
        """
        # 精确匹配
        if path in self._routes:
            config = self._routes[path]
            return RouteRecord(
                path=path,
                params={},
                query=query,
                config=config
            )
        
        # 参数化路由匹配（如 /user/:id）
        for route_path, config in self._routes.items():
            params = self._match_parametric_route(route_path, path)
            if params is not None:
                return RouteRecord(
                    path=path,
                    params=params,
                    query=query,
                    config=config
                )
        
        return None
    
    def _match_parametric_route(self, pattern: str, path: str) -> Optional[Dict[str, str]]:
        """
        匹配参数化路由
        
        Args:
            pattern: 路由模式，如 '/user/:id'
            path: 实际路径，如 '/user/123'
            
        Returns:
            参数字典，未匹配返回None
        """
        pattern_parts = pattern.strip('/').split('/')
        path_parts = path.strip('/').split('/')
        
        if len(pattern_parts) != len(path_parts):
            return None
        
        params = {}
        for pattern_part, path_part in zip(pattern_parts, path_parts):
            if pattern_part.startswith(':'):
                # 参数部分
                param_name = pattern_part[1:]
                params[param_name] = path_part
            elif pattern_part != path_part:
                # 不匹配
                return None
        
        return params
    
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
