"""
控制流组件 - 支持循环和条件渲染
提供声明式的UI控制流，类似Flutter的ListView.builder和条件渲染
支持响应式数据（ReactiveValue）
"""

from typing import Callable, List, Optional, Any, Union
from .core import Component, BoxConstraints
from ..core.reactive import ReactiveValue


class ForEach(Component):
    """
    循环渲染组件
    
    根据数据列表动态生成子组件，类似于 Flutter 的 ListView.builder。
    支持响应式数据（ReactiveValue），当数据变化时自动重建UI。
    
    使用示例：
        # 普通列表
        items = ["苹果", "香蕉", "橙子"]
        ForEach(
            data=items,
            builder=lambda item, index: Text(text=f"{index + 1}. {item}")
        )
        
        # 响应式列表（推荐）
        items = ReactiveValue(["苹果", "香蕉"])
        ForEach(
            data=items,
            builder=lambda item, index: Text(text=item)
        )
        # 当 items.value = ["西瓜", "葡萄"] 时，UI自动更新
        
        # 带key的用法（推荐用于性能优化）
        ForEach(
            data=users,
            key_builder=lambda user: user.id,
            builder=lambda user, index: UserCard(user=user)
        )
    """
    
    def __init__(
        self,
        data: Union[List[Any], ReactiveValue],
        builder: Callable[[Any, int], Component],
        key_builder: Optional[Callable[[Any], Any]] = None,
        spacing: int = None,
        padding: int = None,
        # 基类参数
        renderer=None
    ):
        from ..theme import DesignTokens
        
        # 先初始化内部变量（使用object.__setattr__绕过property）
        object.__setattr__(self, '_cached_components', [])
        object.__setattr__(self, '_cached_keys', [])
        object.__setattr__(self, '_data_source', None)  # 保存响应式数据引用
        
        super().__init__(renderer=renderer, padding=padding or DesignTokens.spacing.SPACING_2, spacing=spacing or DesignTokens.spacing.SPACING_2)
        
        self.builder = builder
        self.key_builder = key_builder
        
        # 设置数据源
        self._setup_data(data)
        
        # 首次构建
        self._rebuild()
    
    def _setup_data(self, data: Union[List[Any], ReactiveValue]):
        """
        设置数据源，支持普通列表和响应式数据
        
        Args:
            data: 数据列表或ReactiveValue
        """
        if isinstance(data, ReactiveValue):
            # 响应式数据
            self._data_source = data
            self._current_data = data.value
            
            # 订阅变化
            def on_data_changed(new_value):
                self._current_data = new_value
                self._rebuild()
                self.mark_layout_dirty()
            
            data.subscribe(on_data_changed)
        else:
            # 普通列表
            self._data_source = None
            self._current_data = data
    
    @property
    def data(self) -> List[Any]:
        """获取当前数据（兼容属性）"""
        return self._current_data
    
    def _rebuild(self):
        """重新构建子组件列表"""
        self._cached_components.clear()
        self._cached_keys.clear()
        
        for index, item in enumerate(self._current_data):
            # 构建组件
            component = self.builder(item, index)
            
            # 设置parent关系
            component.parent = self
            
            # 计算key
            if self.key_builder:
                key = self.key_builder(item)
            else:
                key = index
            
            self._cached_components.append(component)
            self._cached_keys.append(key)
    
    def update_data(self, new_data: Union[List[Any], ReactiveValue]):
        """
        更新数据并重建组件
        
        Args:
            new_data: 新的数据列表或ReactiveValue
        """
        # 如果之前订阅了响应式数据，先取消订阅
        if self._data_source and isinstance(self._data_source, ReactiveValue):
            # 注意：这里简化处理，实际应该保存回调引用以便取消订阅
            pass
        
        # 设置新数据
        self._setup_data(new_data)
        self._rebuild()
        self.mark_layout_dirty()
    
    @property
    def children(self) -> List[Component]:
        """返回当前构建的子组件列表"""
        return self._cached_components
    
    @children.setter
    def children(self, value):
        """允许设置，但会警告"""
        # 不阻止设置，但打印警告
        import warnings
        warnings.warn("Setting children directly on ForEach is not recommended. Use update_data() instead.")
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        if not self._cached_components:
            return (0, 0)
        
        total_width = 0
        total_height = 0
        
        for child in self._cached_components:
            child_size = child.get_preferred_size(constraints)
            total_width = max(total_width, child_size[0])
            total_height += child_size[1] + self.spacing
        
        # 减去最后一个元素的间距
        if self._cached_components:
            total_height -= self.spacing
        
        # 加上padding
        total_width += 2 * self.padding
        total_height += 2 * self.padding
        
        return (total_width, total_height)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        if not self._cached_components:
            return (0, 0)
        
        current_y = self.padding
        max_width = 0
        
        available_constraints = BoxConstraints(
            max_width=max(0, constraints.max_width - 2 * self.padding),
            max_height=constraints.max_height
        )
        
        for child in self._cached_components:
            child_size = child.layout(available_constraints)
            
            # 居中放置
            child_x = self.padding + (constraints.max_width - 2 * self.padding - child_size[0]) // 2
            child_y = current_y
            
            child.x = child_x
            child.y = child_y
            child.width = child_size[0]
            child.height = child_size[1]
            
            max_width = max(max_width, child_size[0])
            current_y += child_size[1] + self.spacing
        
        # 减去最后一个元素的间距
        if self._cached_components:
            current_y -= self.spacing
        
        final_width = max_width + 2 * self.padding
        final_height = current_y + self.padding
        
        self.width = final_width
        self.height = final_height
        
        return (final_width, final_height)
    
    def render(self, context):
        """渲染所有子组件"""
        for child in self._cached_components:
            if hasattr(child, 'visible') and not child.visible:
                continue
            
            child.render(context)


class Conditional(Component):
    """
    条件渲染组件
    
    根据条件决定是否渲染子组件，类似于React的条件渲染。
    支持响应式数据（ReactiveValue），当条件变化时自动更新UI。
    
    使用示例：
        # 普通条件
        Conditional(
            condition=is_logged_in,
            child=Text(text="欢迎回来！")
        )
        
        # 响应式条件（推荐）
        is_logged_in = ReactiveValue(False)
        login_view = Conditional(
            condition=is_logged_in,
            child=Text(text="欢迎回来！"),
            else_child=Text(text="请登录")
        )
        # 当 is_logged_in.value = True 时，UI自动切换
        
        # 多条件分支
        Conditional(
            condition=user_role == 'admin',
            child=AdminPanel(),
            else_child=Conditional(
                condition=user_role == 'user',
                child=UserPanel(),
                else_child=GuestPanel()
            )
        )
    """
    
    def __init__(
        self,
        condition: Union[bool, ReactiveValue],
        child: Component = None,
        else_child: Component = None,
        # 基类参数
        renderer=None,
        padding: int = 0,
        spacing: int = 0
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self._child = child
        self._else_child = else_child
        self._condition_source = None  # 保存响应式条件引用
        
        # 设置条件
        self._setup_condition(condition)
        
        # 设置parent关系
        if self._child:
            self._child.parent = self
        if self._else_child:
            self._else_child.parent = self
    
    def _setup_condition(self, condition: Union[bool, ReactiveValue]):
        """
        设置条件，支持普通布尔值和响应式数据
        
        Args:
            condition: 布尔值或ReactiveValue
        """
        if isinstance(condition, ReactiveValue):
            # 响应式条件
            self._condition_source = condition
            self.condition = condition.value
            
            # 订阅变化
            def on_condition_changed(new_value):
                self.condition = new_value
                self.mark_layout_dirty()
            
            condition.subscribe(on_condition_changed)
        else:
            # 普通布尔值
            self._condition_source = None
            self.condition = condition
    
    @property
    def active_child(self) -> Optional[Component]:
        """获取当前应该显示的子组件"""
        return self._child if self.condition else self._else_child
    
    def update_condition(self, new_condition: Union[bool, ReactiveValue]):
        """
        更新条件并触发重绘
        
        Args:
            new_condition: 新的条件值或ReactiveValue
        """
        # 如果之前订阅了响应式条件，先取消订阅（简化处理）
        if self._condition_source and isinstance(self._condition_source, ReactiveValue):
            pass
        
        # 设置新条件
        self._setup_condition(new_condition)
        self.mark_layout_dirty()
    
    def update_children(self, child: Component = None, else_child: Component = None):
        """
        更新子组件
        
        Args:
            child: 条件为True时显示的组件
            else_child: 条件为False时显示的组件
        """
        self._child = child
        self._else_child = else_child
        
        if self._child:
            self._child.parent = self
        if self._else_child:
            self._else_child.parent = self
        
        self.mark_layout_dirty()
    
    @property
    def children(self) -> List[Component]:
        """返回当前激活的子组件"""
        active = self.active_child
        return [active] if active else []
    
    @children.setter
    def children(self, value):
        """允许设置，但会警告"""
        import warnings
        warnings.warn("Setting children directly on Conditional is not recommended. Use update_children() instead.")
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        active = self.active_child
        if not active:
            return (0, 0)
        
        return active.get_preferred_size(constraints)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        active = self.active_child
        if not active:
            return (0, 0)
        
        size = active.layout(constraints)
        
        active.x = self.padding
        active.y = self.padding
        active.width = size[0]
        active.height = size[1]
        
        self.width = size[0] + 2 * self.padding
        self.height = size[1] + 2 * self.padding
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染当前激活的子组件"""
        active = self.active_child
        if active:
            if hasattr(active, 'visible') and not active.visible:
                return
            
            active.render(context)


class SwitchCase(Component):
    """
    多分支条件渲染组件
    
    类似于switch-case语句，根据值匹配不同的组件。
    支持响应式数据（ReactiveValue），当值变化时自动更新UI。
    
    使用示例：
        # 普通值
        SwitchCase(
            value=user_status,
            cases={
                'active': Text(text="账户正常"),
                'inactive': Text(text="账户未激活"),
            },
            default=Text(text="未知状态")
        )
        
        # 响应式值（推荐）
        user_status = ReactiveValue('active')
        status_view = SwitchCase(
            value=user_status,
            cases={
                'active': Text(text="账户正常"),
                'inactive': Text(text="账户未激活"),
            }
        )
        # 当 user_status.value = 'inactive' 时，UI自动切换
    """
    
    def __init__(
        self,
        value: Union[Any, ReactiveValue],
        cases: dict,
        default: Component = None,
        # 基类参数
        renderer=None,
        padding: int = 0,
        spacing: int = 0
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.cases = cases
        self._default = default
        self._value_source = None  # 保存响应式值引用
        
        # 设置值
        self._setup_value(value)
        
        # 设置parent关系
        for case_component in cases.values():
            case_component.parent = self
        if self._default:
            self._default.parent = self
    
    def _setup_value(self, value: Union[Any, ReactiveValue]):
        """
        设置值，支持普通值和响应式数据
        
        Args:
            value: 任意值或ReactiveValue
        """
        if isinstance(value, ReactiveValue):
            # 响应式值
            self._value_source = value
            self.value = value.value
            
            # 订阅变化
            def on_value_changed(new_value):
                self.value = new_value
                self.mark_layout_dirty()
            
            value.subscribe(on_value_changed)
        else:
            # 普通值
            self._value_source = None
            self.value = value
    
    @property
    def active_child(self) -> Optional[Component]:
        """获取当前匹配的组件"""
        return self.cases.get(self.value, self._default)
    
    def update_value(self, new_value: Union[Any, ReactiveValue]):
        """
        更新值并触发重绘
        
        Args:
            new_value: 新的值或ReactiveValue
        """
        # 如果之前订阅了响应式值，先取消订阅（简化处理）
        if self._value_source and isinstance(self._value_source, ReactiveValue):
            pass
        
        # 设置新值
        self._setup_value(new_value)
        self.mark_layout_dirty()
    
    def update_cases(self, cases: dict, default: Component = None):
        """
        更新case映射
        
        Args:
            cases: 新的case映射字典
            default: 默认组件
        """
        self.cases = cases
        self._default = default
        
        for case_component in cases.values():
            case_component.parent = self
        if self._default:
            self._default.parent = self
        
        self.mark_layout_dirty()
    
    @property
    def children(self) -> List[Component]:
        """返回当前激活的子组件"""
        active = self.active_child
        return [active] if active else []
    
    @children.setter
    def children(self, value):
        """允许设置，但会警告"""
        import warnings
        warnings.warn("Setting children directly on SwitchCase is not recommended. Use update_cases() instead.")
    
    def get_preferred_size(self, constraints: BoxConstraints) -> tuple:
        """计算首选尺寸"""
        active = self.active_child
        if not active:
            return (0, 0)
        
        return active.get_preferred_size(constraints)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局子组件"""
        active = self.active_child
        if not active:
            return (0, 0)
        
        size = active.layout(constraints)
        
        active.x = self.padding
        active.y = self.padding
        active.width = size[0]
        active.height = size[1]
        
        self.width = size[0] + 2 * self.padding
        self.height = size[1] + 2 * self.padding
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染当前匹配的组件"""
        active = self.active_child
        if active:
            if hasattr(active, 'visible') and not active.visible:
                return
            
            active.render(context)
