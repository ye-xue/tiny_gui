"""
SolidJS 风格的 h 函数

提供声明式 UI 构建能力，自动处理响应式属性的订阅和更新。

核心特性：
1. 自动识别响应式属性（getter 函数）
2. 为每个响应式属性创建独立订阅（细粒度更新）
3. 数据变化时只更新对应组件的属性，而非重建整个组件树
4. 支持嵌套的 h 调用

使用示例：
    from tiny_gui.core import create_signal, h
    from tiny_gui.ui import Window, Column, Text, Button
    
    count, set_count = create_signal(0)
    
    window = h(Window,
        title="Counter",
        width=400,
        height=300,
        children=[
            h(Column,
                padding=20,
                children=[
                    h(Text, text=count),  # ✅ 自动订阅 count
                    h(Button, 
                        text="+1",
                        on_click=lambda: set_count(count() + 1)
                    )
                ]
            )
        ]
    )
    
    window.run()
"""

from typing import Any, Callable, Dict, List, Optional, Union, TYPE_CHECKING
from ..core.reactive import create_effect

# 使用 TYPE_CHECKING 避免循环导入
if TYPE_CHECKING:
    from ..ui.core import Component


def _is_reactive(value: Any) -> bool:
    """
    检查值是否是响应式的（getter 函数）
    
    判断标准：
    1. 是 callable
    2. 有 __name__ 属性且不是普通方法/函数（通过闭包特征判断）
    
    注意：这是一个启发式判断，可能需要根据实际使用情况调整
    """
    if not callable(value):
        return False
    
    # 检查是否有 _owner 或相关属性（我们的 getter 函数会有这些）
    # 或者通过其他方式判断
    # 这里简化处理：只要是 callable 且没有明显的方法特征，就认为是 getter
    if hasattr(value, '__self__'):
        # 绑定方法，不是 getter
        return False
    
    # 更可靠的判断：尝试调用并检查是否返回非 callable 值
    # 但这可能有副作用，所以暂时不用
    
    # 最简单的判断：检查函数名是否包含特定模式
    # 我们的 getter 是通过闭包创建的，通常没有明显的名称特征
    
    # 最终方案：依赖用户显式标记或使用类型检查
    # 这里暂时假设所有 callable 都可能是响应式的
    # 实际使用时，用户可以通过传入普通值来避免误判
    return True


def _create_fine_grained_subscription(
    instance: 'Component', 
    prop_name: str, 
    getter: Callable[[], Any]
) -> Callable[[], None]:
    """
    为组件属性创建细粒度订阅
    
    当响应式值变化时：
    1. 更新组件的单个属性
    2. 标记布局为脏（如果需要）
    3. 触发重绘
    
    Args:
        instance: 组件实例
        prop_name: 属性名称
        getter: 响应式 getter 函数
        
    Returns:
        清理函数
    """
    # 直接创建 effect，它会自动追踪 getter 的依赖
    cleanup = create_effect(lambda: _update_component_prop(instance, prop_name, getter))
    
    return cleanup


def _update_component_prop(
    instance: 'Component',
    prop_name: str,
    getter: Callable[[], Any]
):
    """
    更新组件属性并触发重绘
    
    Args:
        instance: 组件实例
        prop_name: 属性名称
        getter: 响应式 getter 函数
    """
    # 获取新值
    new_value = getter()
    
    # 获取旧值
    old_value = getattr(instance, prop_name, None)
    
    # 如果值没有变化，不更新
    if new_value == old_value:
        return
    
    # 更新属性
    setattr(instance, prop_name, new_value)
    
    # ✅ 特殊处理：如果是 Text 组件的 text 属性，清除测量缓存
    if prop_name == 'text' and hasattr(instance, '_measured_size'):
        instance._measured_size = None
        instance._lines = []
    
    # 标记布局为脏（如果需要重新测量）
    if hasattr(instance, 'mark_layout_dirty'):
        instance.mark_layout_dirty()
    
    # 触发重绘
    if hasattr(instance, '_trigger_repaint'):
        instance._trigger_repaint()


def h(component_class: type, **kwargs) -> 'Component':
    """
    SolidJS 风格的 h 函数 - 创建组件并自动处理响应式属性
    
    对于响应式属性（getter 函数）：
    1. 设置初始值
    2. 创建 effect 订阅，当值变化时自动更新组件属性
    
    对于普通属性：
    1. 直接设置到组件
    
    Args:
        component_class: 组件类
        **kwargs: 组件属性和 children
        
    Returns:
        组件实例
        
    使用示例：
        count, set_count = create_signal(0)
        
        h(Text, text=count)  # text 是响应式的，自动订阅
        h(Button, text="Click")  # text 是普通字符串
    """
    # 提取 children
    children = kwargs.pop('children', [])
    
    # 分离响应式属性和普通属性
    reactive_props: Dict[str, Callable[[], Any]] = {}
    normal_props: Dict[str, Any] = {}
    subscriptions: List[Callable[[], None]] = []
    
    for key, value in kwargs.items():
        # 检查是否是响应式属性（getter 函数）
        # 判断标准：callable 且不是事件处理器（on_*）
        if (callable(value) and 
            not key.startswith('on_') and
            not key.startswith('_')):
            # 可能是响应式 getter
            reactive_props[key] = value
            # 先设置初始值
            try:
                normal_props[key] = value()
            except Exception:
                # 如果调用失败，当作普通值处理
                normal_props[key] = value
        else:
            # 普通属性或事件处理器
            normal_props[key] = value
    
    # 创建组件实例（使用普通值）
    instance = component_class(**normal_props)
    
    # 为每个响应式属性创建订阅
    for prop_name, getter in reactive_props.items():
        subscription = _create_fine_grained_subscription(instance, prop_name, getter)
        subscriptions.append(subscription)
    
    # 保存订阅列表到组件，以便清理
    if subscriptions:
        instance._reactive_subscriptions = subscriptions
    
    # 处理子组件
    if children:
        # 延迟导入，避免循环依赖
        from ..ui.core import Component as ComponentClass
        
        for child in children:
            if isinstance(child, ComponentClass):
                # ✅ 直接添加普通组件对象
                instance.add_child(child)
            elif callable(child) and not hasattr(child, '__self__'):
                # ✅ 如果 child 是响应式 getter，创建 Text 组件包装它
                text_component = component_class.__module__.split('.')[0]
                # 这里简化处理，假设可以创建 Text
                try:
                    from ..ui.display.text import Text
                    text_comp = Text(text=child)
                    instance.add_child(text_comp)
                except ImportError:
                    pass
            elif isinstance(child, (list, tuple)):
                # 支持嵌套列表
                for nested_child in child:
                    if isinstance(nested_child, ComponentClass):
                        instance.add_child(nested_child)
    
    return instance


# 导出
__all__ = ['h']
