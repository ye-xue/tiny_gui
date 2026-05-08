"""
响应式控制流组件

提供类似 Vue v-if/v-for 的功能，但基于 Tiny GUI 的响应式系统。
这些组件会订阅响应式状态，当条件或数据变化时自动更新渲染结果。

注意：控制流组件直接实例化使用。
"""

from typing import Callable, List, Any, Optional, Union
from ..ui.core import Component, BoxConstraints
from ..core.reactive import create_effect, is_reactive
import copy


class Show(Component):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。
    当条件变化时，会自动添加/移除子组件。
    
    支持两种用法：
    1. 普通布尔值：Show(when=True, child=Text(...))
    2. 响应式信号：Show(when=count_signal, child=Text(...))  # Signal getter
    
    注意：不支持普通 lambda，只支持真正的响应式值（Signal/Computed getter）

    使用示例：
        # 普通值
        Show(when=True, child=Text(text="始终显示"))
        
        # 响应式值
        show_details, set_show = create_signal(False)
        Show(
            when=show_details,  # 直接传入 Signal getter
            children=[
                Text(text="详细信息")
            ]
        )
    """

    def __init__(self, when: Union[bool, Callable[[], bool]] = None, child: Component = None, children: List[Component] = None):
        super().__init__()
        self.when = when
        self.children_template = []
        if child:
            self.children_template.append(child)
        if children:
            self.children_template.extend(children)
        self._current_children = []
        self._cleanup_fn = None
        self._is_reactive = False

        # 不在 __init__ 中设置订阅，等到 mount 时再设置
        # 这样可以确保 parent 链已经建立

    def _setup_subscription(self):
        """设置响应式订阅（只响应真正的响应式值）"""
        # 检查 when 是否是响应式值（Signal/Computed getter）
        if callable(self.when) and is_reactive(self.when):
            self._is_reactive = True
            
            def update_visibility():
                should_show = self.when()

                if should_show and not self._current_children:
                    # 条件变为 true，创建子组件
                    self._create_children()
                elif not should_show and self._current_children:
                    # 条件变为 false，销毁子组件
                    self._destroy_children()

            # 创建 effect 订阅
            self._cleanup_fn = create_effect(update_visibility)
        else:
            # 普通布尔值或非响应式 callable，直接判断
            self._is_reactive = False
            
            # 如果是 callable 但不是响应式的，调用它获取值
            if callable(self.when):
                should_show = bool(self.when())
            else:
                should_show = bool(self.when)
            
            if should_show:
                self._create_children()

    def _create_children(self):
        """创建子组件"""
        # 深拷贝模板以创建新的组件实例
        for template in self.children_template:
            # 使用 deepcopy 创建独立的组件实例
            try:
                child = copy.deepcopy(template)
            except:
                import traceback
                print(f"[For] 组件 deepcopy 失败，回退到共享同一实例（可能导致状态冲突）")
                traceback.print_exc()
                child = template

            # 设置 parent
            child.parent = self

            # 如果已经挂载，则挂载新创建的子组件
            if self._is_mounted and hasattr(child, 'mount'):
                child.mount()

            self._current_children.append(child)
            self._children.append(child)

        # 标记布局为脏
        self.request_layout()  # ← 已包含 _trigger_repaint()

    def _destroy_children(self):
        """销毁子组件"""
        for child in self._current_children:
            if hasattr(child, 'unmount'):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()

        # 标记布局为脏
        self.request_layout()  # ← 已包含 _trigger_repaint()

    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先调用父类的 mount
        super().mount()

        # 然后设置响应式订阅（无论 when 是什么值都要调用）
        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
        super().unmount()

    @property
    def virtual_children(self):
        """返回当前显示的子组件"""
        return self._current_children

    def layout(self, constraints):
        """布局子组件"""
        if not self._current_children:
            return constraints.constrain(0, 0)
            
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
            
        for child in self._current_children:
            if child.visible:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=constraints.max_width - 2 * self.padding,
                    min_height=0,
                    max_height=float('inf')
                )
                child_width, child_height = child.layout(child_constraints)
                    
                # 确保尺寸不是 inf
                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
                if child_height == float('inf'):
                    child_height = 100
                    
                child_sizes.append((child_width, child_height))
                total_children_height += child_height
                max_child_width = max(max_child_width, child_width)
            
        # 计算总高度（包括间距）
        total_height = total_children_height + self.spacing * (len(self._current_children) - 1) + 2 * self.padding
            
        # 第二步：放置子组件
        current_y = self.padding
        for i, child in enumerate(self._current_children):
            if child.visible:
                child_width, child_height = child_sizes[i]
                child_x = self.padding
                    
                child.set_bounds_internal(child_x, current_y, child_width, child_height)
                current_y += child_height + self.spacing
            
        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        """渲染子组件"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理

        # 渲染所有可见的子组件
        for child in self._current_children:
            if child.visible:
                # 保存原始位置
                orig_x, orig_y = child.x, child.y
                # 设置相对于 Show 组件的位置
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                # 渲染子组件
                child.render(context)
                # 恢复原始位置
                child.x, child.y = orig_x, orig_y


class Switch(Component):
    """
    多分支条件渲染组件 - 类似 Vue 的 v-if/v-elif/v-else

    根据多个条件选择一个分支显示。
    
    支持两种用法：
    1. 普通布尔值：(True, [Text(...)])
    2. 响应式信号：(status_signal, [Text(...)])  # Signal getter
    
    注意：不支持普通 lambda，只支持真正的响应式值（Signal/Computed getter）

    使用示例：
        # 普通值
        Switch(
            cases=[
                (True, [Text(text="始终显示")]),
            ]
        )
        
        # 响应式值
        status, set_status = create_signal('loading')
        Switch(
            cases=[
                (lambda: status() == 'loading', [Text(text="加载中...")]),  # ❌ 不推荐
                (status, [Text(text="加载中...")]),  # ✅ 推荐：直接传入 Signal
                (None, [Text(text="正常内容")]),  # else 分支
            ]
        )
    """

    def __init__(self, cases: List[tuple] = None):
        """
        Args:
            cases: 列表，每个元素是 (condition, children_list) 元组
                   condition 可以是：
                   - bool: 普通布尔值
                   - callable: Signal/Computed getter（响应式）
                   - None: else 分支
        """
        super().__init__()
        self.cases = cases or []
        self._current_children = []
        self._cleanup_fn = None
        self._is_reactive = False

        # ✅ 不在 __init__ 中设置订阅，等到 mount 时再设置

    def _setup_subscription(self):
        """设置响应式订阅（只响应真正的响应式值）"""
        # 检查是否有任何条件是响应式的
        has_reactive = False
        for condition, _ in self.cases:
            if callable(condition) and is_reactive(condition):
                has_reactive = True
                break
        
        if has_reactive:
            self._is_reactive = True
            
            def update_branch():
                # 找到第一个满足条件的分支
                matched_children = None
                for condition, children in self.cases:
                    # 处理不同类型的条件
                    if condition is None:
                        # else 分支
                        matched_children = children
                        break
                    elif callable(condition):
                        # callable: 调用获取值
                        if condition():
                            matched_children = children
                            break
                    else:
                        # 普通布尔值
                        if condition:
                            matched_children = children
                            break

                # 如果分支变化，更新子组件
                if matched_children != self._current_children:
                    self._destroy_children()
                    if matched_children:
                        self._create_children(matched_children)

            self._cleanup_fn = create_effect(update_branch)
            update_branch()
        else:
            # 没有响应式条件，直接判断一次
            self._is_reactive = False
            
            # 找到第一个满足条件的分支
            matched_children = None
            for condition, children in self.cases:
                if condition is None:
                    matched_children = children
                    break
                elif callable(condition):
                    if condition():
                        matched_children = children
                        break
                else:
                    if condition:
                        matched_children = children
                        break
            
            if matched_children:
                self._create_children(matched_children)

    def _create_children(self, children):
        """创建子组件"""
        if isinstance(children, Component):
            children = [children]
        for child in children:
            # ✅ 设置 parent
            child.parent = self
            
            # 如果已经挂载，则挂载新创建的子组件
            if self._is_mounted and hasattr(child, 'mount'):
                child.mount()
            
            self._current_children.append(child)
            self._children.append(child)

        self.request_layout()  # ← 已包含 _trigger_repaint()

    def _destroy_children(self):
        """销毁子组件"""
        for child in self._current_children:
            if hasattr(child, 'unmount'):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()
        self.request_layout()  # ← 已包含 _trigger_repaint()

    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先调用父类的 mount
        super().mount()
        
        # 然后设置响应式订阅（无论 cases 是什么值都要调用）
        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        """布局子组件"""
        if not self._current_children:
            return constraints.constrain(0, 0)
            
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
            
        for child in self._current_children:
            if child.visible:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=constraints.max_width - 2 * self.padding,
                    min_height=0,
                    max_height=float('inf')
                )
                child_width, child_height = child.layout(child_constraints)
                    
                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
                if child_height == float('inf'):
                    child_height = 100
                    
                child_sizes.append((child_width, child_height))
                total_children_height += child_height
                max_child_width = max(max_child_width, child_width)
            
        total_height = total_children_height + self.spacing * (len(self._current_children) - 1) + 2 * self.padding
            
        # 第二步：放置子组件
        current_y = self.padding
        for i, child in enumerate(self._current_children):
            if child.visible:
                child_width, child_height = child_sizes[i]
                child_x = self.padding
                child.set_bounds_internal(child_x, current_y, child_width, child_height)
                current_y += child_height + self.spacing
            
        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        """渲染子组件"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理

        for child in self._current_children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y


class ForEach(Component):
    """
    列表渲染组件 - 类似 Vue 的 v-for

    根据响应式列表动态渲染子组件。
    支持 key 函数用于优化（未来可以实现 diff 算法）。
    
    支持两种用法：
    1. 普通列表：ForEach(each=["A", "B"], render=lambda item: Text(text=item))
    2. 响应式信号：ForEach(each=items_signal, render=lambda item: Text(text=item))
    
    注意：each 参数只支持真正的响应式值（Signal/Computed getter），不支持普通 lambda

    使用示例：
        # 普通列表
        ForEach(
            each=["Apple", "Banana"],
            render=lambda item: Text(text=item)
        )
        
        # 响应式列表
        items, set_items = create_signal(["Apple", "Banana"])
        ForEach(
            each=items,  # 直接传入 Signal getter
            render=lambda item: Text(text=item),
            key=lambda item: item  # 可选，用于优化
        )
    """

    def __init__(self,
                 each: Union[List[Any], Callable[[], List[Any]]] = None,
                 render: Callable[[Any], Component] = None,
                 key: Callable[[Any], Any] = None,
                 ):
        super().__init__()
        self.each = each
        self._render_fn = render  # 使用 _render_fn 避免与方法名冲突
        self.key = key
        self._item_map = {}  # key -> component
        self._cleanup_fn = None
        self._is_reactive = False

        # 不在 __init__ 中设置订阅，等到 mount 时再设置
        # 这样可以确保 parent 链已经建立

    def _setup_subscription(self):
        """设置响应式订阅（只响应真正的响应式值）"""
        # 检查 each 是否是响应式值
        if callable(self.each) and is_reactive(self.each):
            self._is_reactive = True
            
            def update_list():
                items = self.each()

                # 创建新的 key 到组件的映射
                new_item_map = {}
                new_children = []

                for item in items:
                    # 生成 key
                    item_key = self.key(item) if self.key else id(item)

                    # 检查是否已存在
                    if item_key in self._item_map:
                        # 复用现有组件
                        child = self._item_map[item_key]
                    else:
                        # 创建新组件
                        child = self._render_fn(item)
                        # ✅ 设置 parent
                        child.parent = self
                        if hasattr(child, 'mount'):
                            child.mount()

                    new_item_map[item_key] = child
                    new_children.append(child)

                # 清理不再需要的组件
                old_keys = set(self._item_map.keys())
                new_keys = set(new_item_map.keys())
                removed_keys = old_keys - new_keys

                for key in removed_keys:
                    child = self._item_map[key]
                    if hasattr(child, 'unmount'):
                        child.unmount()
                    if child in self._children:
                        self._children.remove(child)

                # 更新状态
                self._item_map = new_item_map
                self._children = new_children

                self.request_layout()  # ← 已包含 _trigger_repaint()

            self._cleanup_fn = create_effect(update_list)
            update_list()
        else:
            # 普通列表，直接渲染一次
            self._is_reactive = False
            
            if self.each and self._render_fn:
                items = self.each() if callable(self.each) else self.each
                
                # 创建新的 key 到组件的映射
                new_item_map = {}
                new_children = []

                for item in items:
                    # 生成 key
                    item_key = self.key(item) if self.key else id(item)

                    # 创建新组件
                    child = self._render_fn(item)
                    # ✅ 设置 parent
                    child.parent = self
                    if hasattr(child, 'mount'):
                        child.mount()

                    new_item_map[item_key] = child
                    new_children.append(child)

                # 更新状态
                self._item_map = new_item_map
                self._children = new_children

                self.request_layout()  # ← 已包含 _trigger_repaint()

    def unmount(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()

        # 清理所有子组件
        for child in self._item_map.values():
            if hasattr(child, 'unmount'):
                child.unmount()

        self._item_map.clear()
        self._children.clear()
        super().unmount()
    
    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先调用父类的 mount
        super().mount()
        
        # 然后设置响应式订阅（无论 each 是什么值都要调用）
        if self.each and self._render_fn and not self._cleanup_fn:
            self._setup_subscription()

    @property
    def virtual_children(self):
        return list(self._item_map.values())

    def layout(self, constraints):
        """布局子组件"""
        children = list(self._item_map.values())
        if not children:
            return constraints.constrain(0, 0)
            
        # 第一步：测量所有子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
            
        for child in children:
            if child.visible:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=constraints.max_width - 2 * self.padding,
                    min_height=0,
                    max_height=float('inf')
                )
                child_width, child_height = child.layout(child_constraints)
                    
                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
                if child_height == float('inf'):
                    child_height = 100
                    
                child_sizes.append((child_width, child_height))
                total_children_height += child_height
                max_child_width = max(max_child_width, child_width)
            
        total_height = total_children_height + self.spacing * (len(children) - 1) + 2 * self.padding
            
        # 第二步：放置子组件
        current_y = self.padding
        for i, child in enumerate(children):
            if child.visible:
                child_width, child_height = child_sizes[i]
                child_x = self.padding
                child.set_bounds_internal(child_x, current_y, child_width, child_height)
                current_y += child_height + self.spacing
            
        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        """渲染子组件"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理

        children = list(self._item_map.values())
        for child in children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y


class Visible(Component):
    """
    可见性控制组件 - 类似 Vue 的 v-show
    
    根据条件动态显示/隐藏子组件，但不会销毁/重建组件。
    组件始终保持挂载状态，只是改变 visible 属性。
    
    与 Show (v-if) 的区别：
    - Show: 条件为 false 时销毁组件，true 时重新创建（完整生命周期）
    - Visible: 组件始终存在，只切换 visible 属性（无生命周期变化）
    
    支持两种用法：
    1. 普通布尔值：Visible(when=True, child=Text(...))
    2. 响应式信号：Visible(when=count_signal, child=Text(...))  # Signal getter
    
    注意：不支持普通 lambda，只支持真正的响应式值（Signal/Computed getter）
    
    使用示例：
        # 普通值
        Visible(when=True, child=Text(text="始终显示"))
        
        # 响应式值
        show_details, set_show = create_signal(False)
        Visible(
            when=show_details,  # 直接传入 Signal getter
            children=[
                Text(text="详细信息")  # 这个组件只会创建一次
            ]
        )
    """
    
    def __init__(self, when: Union[bool, Callable[[], bool]] = None, child: Component = None, children: List[Component] = None):
        super().__init__()
        self.when = when
        self._is_reactive = False
        
        # 设置子组件
        if child:
            self._children.append(child)
        if children:
            self._children.extend(children)
        
        # 初始化所有子组件的 visible 状态
        for child in self._children:
            child.visible = False
        
        self._cleanup_fn = None
    
    def _setup_subscription(self):
        """设置响应式订阅（只响应真正的响应式值）"""
        # 检查 when 是否是响应式值（Signal/Computed getter）
        if callable(self.when) and is_reactive(self.when):
            self._is_reactive = True
            
            def update_visibility():
                should_show = self.when()
                
                # 只修改 visible 属性，不销毁/重建组件
                for child in self._children:
                    child.visible = should_show
                
                # 标记布局为脏，触发重绘
                self.request_layout()  # ← 已包含 _trigger_repaint()
            
            # 创建 effect 订阅
            self._cleanup_fn = create_effect(update_visibility)
        else:
            # 普通布尔值或非响应式 callable，直接设置
            self._is_reactive = False
            
            # 如果是 callable 但不是响应式的，调用它获取值
            if callable(self.when):
                should_show = bool(self.when())
            else:
                should_show = bool(self.when)
            
            # 设置所有子组件的 visible 属性
            for child in self._children:
                child.visible = should_show
    
    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先挂载所有子组件
        for child in self._children:
            child.parent = self
            if hasattr(child, 'mount'):
                child.mount()
        
        # 然后设置响应式订阅（无论 when 是什么值都要调用）
        if not self._cleanup_fn:
            self._setup_subscription()
    
    def unmount(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()
        
        # 卸载所有子组件
        for child in self._children:
            if hasattr(child, 'unmount'):
                child.unmount()
        
        super().unmount()
    
    @property
    def virtual_children(self):
        """返回所有子组件（无论是否可见）"""
        return self._children
    
    def layout(self, constraints):
        """布局子组件（只布局可见的子组件）"""
        visible_children = [child for child in self._children if child.visible]
        
        if not visible_children:
            return constraints.constrain(0, 0)
        
        # 第一步：测量所有可见子组件
        child_sizes = []
        total_children_height = 0
        max_child_width = 0
        
        for child in visible_children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width - 2 * self.padding,
                min_height=0,
                max_height=float('inf')
            )
            child_width, child_height = child.layout(child_constraints)
            
            if child_width == float('inf'):
                child_width = int(constraints.max_width - 2 * self.padding) if constraints.max_width != float('inf') else 100
            if child_height == float('inf'):
                child_height = 100
            
            child_sizes.append((child_width, child_height))
            total_children_height += child_height
            max_child_width = max(max_child_width, child_width)
        
        # 计算总高度（包括间距）
        total_height = total_children_height + self.spacing * (len(visible_children) - 1) + 2 * self.padding
        
        # 第二步：放置子组件
        current_y = self.padding
        for i, child in enumerate(visible_children):
            child_width, child_height = child_sizes[i]
            child_x = self.padding
            
            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            current_y += child_height + self.spacing
        
        return constraints.constrain(max_child_width + 2 * self.padding, total_height)
    
    def render(self, context):
        """渲染子组件（只渲染可见的子组件）"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理
        
        # 只渲染可见的子组件
        for child in self._children:
            if child.visible:
                # 保存原始位置
                orig_x, orig_y = child.x, child.y
                # 设置相对于 Visible 组件的位置
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                # 渲染子组件
                child.render(context)
                # 恢复原始位置
                child.x, child.y = orig_x, orig_y


# 导出
__all__ = ['Show', 'Switch', 'ForEach', 'Visible']
