"""
响应式控制流组件

提供类似 Vue v-if/v-for 的功能，但基于 Tiny GUI 的响应式系统。
这些组件会订阅响应式状态，当条件或数据变化时自动更新渲染结果。

注意：控制流组件直接实例化使用，不需要 h() 包裹。
"""

from typing import Callable, List, Any, Optional
from ..ui.core import Component, BoxConstraints
from ..core.reactive import create_effect
import copy


class Show(Component):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。
    当条件变化时，会自动添加/移除子组件。

    使用示例：
        show_details, set_show = create_signal(False)

        Show(
            when=lambda: show_details(),
            children=[
                Text(text="详细信息")
            ]
        )
    """

    def __init__(self, when: Callable[[], bool] = None, child: Component = None, children: List[Component] = None):
        super().__init__()
        self.when = when
        self.children_template = []
        if child:
            self.children_template.append(child)
        if children:
            self.children_template.extend(children)
        self._current_children = []
        self._cleanup_fn = None

        # 不在 __init__ 中设置订阅，等到 mount 时再设置
        # 这样可以确保 parent 链已经建立

    def _setup_subscription(self):
        """设置响应式订阅"""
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

    def _create_children(self):
        """创建子组件"""
        # 深拷贝模板以创建新的组件实例
        for template in self.children_template:
            # 使用 deepcopy 创建独立的组件实例
            try:
                child = copy.deepcopy(template)
            except:
                # 如果无法深拷贝，直接使用原组件（可能导致问题）
                child = template

            # 设置 parent
            child.parent = self

            # 如果已经挂载，则挂载新创建的子组件
            if self._is_mounted and hasattr(child, 'mount'):
                child.mount()

            self._current_children.append(child)
            self.children.append(child)

        # 标记布局为脏
        self.mark_layout_dirty()
        self._trigger_repaint()

    def _destroy_children(self):
        """销毁子组件"""
        for child in self._current_children:
            if hasattr(child, 'cleanup'):
                child.cleanup()
            if child in self.children:
                self.children.remove(child)

        self._current_children.clear()

        # 标记布局为脏
        self.mark_layout_dirty()
        self._trigger_repaint()

    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先调用父类的 mount
        super().mount()

        # 然后设置响应式订阅
        if self.when and not self._cleanup_fn:
            self._setup_subscription()
        elif not self.when and not self._current_children:
            # 如果没有 when 条件，直接创建子组件
            self._create_children()

    def cleanup(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
        super().cleanup()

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
        # 先进行布局
        self.update_layout()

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

    使用示例：
        Switch(
            cases=[
                (lambda: status() == 'loading', [Text(text="加载中...")]),
                (lambda: status() == 'error', [Text(text="出错了")]),
                (None, [Text(text="正常内容")]),  # else 分支
            ]
        )
    """

    def __init__(self, cases: List[tuple] = None):
        """
        Args:
            cases: 列表，每个元素是 (condition_callable, children_list) 元组
                   condition_callable 为 None 表示 else 分支
        """
        super().__init__()
        self.cases = cases or []
        self._current_children = []
        self._cleanup_fn = None

        # 订阅所有条件的变化
        self._setup_subscription()

    def _setup_subscription(self):
        """设置响应式订阅"""
        def update_branch():
            # 找到第一个满足条件的分支
            matched_children = None
            for condition, children in self.cases:
                if condition is None or condition():
                    matched_children = children
                    break

            # 如果分支变化，更新子组件
            if matched_children != self._current_children:
                self._destroy_children()
                if matched_children:
                    self._create_children(matched_children)

        self._cleanup_fn = create_effect(update_branch)
        update_branch()

    def _create_children(self, children):
        """创建子组件"""
        if isinstance(children, Component):
            children = [children]
        for child in children:
            if hasattr(child, 'mount'):
                child.mount()
            self._current_children.append(child)
            self.children.append(child)

        self.mark_layout_dirty()
        self._trigger_repaint()

    def _destroy_children(self):
        """销毁子组件"""
        for child in self._current_children:
            if hasattr(child, 'cleanup'):
                child.cleanup()
            if child in self.children:
                self.children.remove(child)

        self._current_children.clear()
        self.mark_layout_dirty()
        self._trigger_repaint()

    def cleanup(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_children()
        super().cleanup()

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
        self.update_layout()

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

    使用示例：
        items, set_items = create_signal(["Apple", "Banana"])

        ForEach(
            each=lambda: items(),
            render=lambda item: Text(text=item),
            key=lambda item: item  # 可选，用于优化
        )
    """

    def __init__(self,
                 each: Callable[[], List[Any]] = None,
                 render: Callable[[Any], Component] = None,
                 key: Callable[[Any], Any] = None,
                 ):
        super().__init__()
        self.each = each
        self._render_fn = render  # 使用 _render_fn 避免与方法名冲突
        self.key = key
        self._item_map = {}  # key -> component
        self._cleanup_fn = None

        # 不在 __init__ 中设置订阅，等到 mount 时再设置
        # 这样可以确保 parent 链已经建立

    def _setup_subscription(self):
        """设置响应式订阅"""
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
                if hasattr(child, 'cleanup'):
                    child.cleanup()
                if child in self.children:
                    self.children.remove(child)

            # 更新状态
            self._item_map = new_item_map
            self.children = new_children

            self.mark_layout_dirty()
            self._trigger_repaint()

        self._cleanup_fn = create_effect(update_list)
        update_list()

    def cleanup(self):
        """清理资源"""
        if self._cleanup_fn:
            self._cleanup_fn()

        # 清理所有子组件
        for child in self._item_map.values():
            if hasattr(child, 'cleanup'):
                child.cleanup()

        self._item_map.clear()
        self.children.clear()
        super().cleanup()
    
    def mount(self):
        """挂载组件时设置响应式订阅"""
        # 先调用父类的 mount
        super().mount()
        
        # 然后设置响应式订阅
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
        self.update_layout()

        children = list(self._item_map.values())
        for child in children:
            if child.visible:
                orig_x, orig_y = child.x, child.y
                child.x = self.x + self.padding + orig_x
                child.y = self.y + self.padding + orig_y
                child.render(context)
                child.x, child.y = orig_x, orig_y


# 导出
__all__ = ['Show', 'Switch', 'ForEach']
