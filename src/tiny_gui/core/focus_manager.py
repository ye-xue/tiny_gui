"""
FocusManager - 统一的焦点管理器

负责管理所有可聚焦组件的焦点状态，确保同一时间只有一个组件获得焦点。
支持键盘事件分发到焦点组件。
焦点变化时自动发射 FOCUS_IN / FOCUS_OUT 事件。
"""

from typing import Optional, Set


class FocusManager:
    """
    焦点管理器 - 每个 Window 实例拥有一个独立的焦点管理器
    
    管理所有可聚焦组件，当新组件获得焦点时自动清除其他组件的焦点。
    支持键盘事件分发到焦点组件。
    """
    
    def __init__(self, window=None):
        self._focused_component = None
        self._mouse_capture_component = None
        self._focusable_components = set()
        self._window = window
    
    def register(self, component):
        """
        注册可聚焦组件
        
        Args:
            component: 可聚焦组件实例
        """
        self._focusable_components.add(component)
    
    def unregister(self, component):
        """
        取消注册组件
        
        Args:
            component: 组件实例
        """
        if component in self._focusable_components:
            self._focusable_components.remove(component)
        if self._focused_component is component:
            self._focused_component = None
    
    def request_focus(self, component):
        """
        请求焦点 - 自动清除其他组件的焦点，并发射 FOCUS_IN/OUT 事件
        
        Args:
            component: 请求焦点的组件
        """
        if self._focused_component is component:
            return
        
        old_component = self._focused_component
        self._focused_component = None
        
        if old_component is not None:
            self._dispatch_focus_event(old_component, 'focus_out', related_target=component)
            if hasattr(old_component, 'on_blur') and callable(getattr(old_component, 'on_blur')):
                old_component.on_blur()
        
        self._focused_component = component
        
        if component is not None:
            self._dispatch_focus_event(component, 'focus_in', related_target=old_component)
            if hasattr(component, 'on_focus') and callable(getattr(component, 'on_focus')):
                component.on_focus()
    
    def clear_focus(self):
        """清除所有焦点，并发射 FOCUS_OUT 事件"""
        if self._focused_component is not None:
            old_component = self._focused_component
            self._focused_component = None
            self._dispatch_focus_event(old_component, 'focus_out')
            if hasattr(old_component, 'on_blur') and callable(getattr(old_component, 'on_blur')):
                old_component.on_blur()
    
    def _dispatch_focus_event(self, component, event_name, related_target=None):
        """
        向组件派发焦点事件
        
        Args:
            component: 目标组件
            event_name: 'focus_in' 或 'focus_out'
            related_target: 焦点变化的另一端组件（FOCUS_IN 时为旧组件，FOCUS_OUT 时为新组件）
        """
        from ..platform.events import EventType, FocusEventType, FocusEvent
        
        if event_name == 'focus_in':
            event_type = EventType.FOCUS_IN
        elif event_name == 'focus_out':
            event_type = EventType.FOCUS_OUT
        else:
            return
        
        focus_data = FocusEvent(component=component, related_target=related_target)
        event = FocusEventType(event_type, focus_data)
        event.target = component
        event.current_target = component
        
        callbacks = getattr(component, '_event_callbacks', {})
        if event.type in callbacks:
            try:
                callbacks[event.type](event)
            except Exception as e:
                print(f"Error in focus handler for {type(component).__name__}: {e}")
    
    def get_focused(self):
        """获取当前获得焦点的组件"""
        return self._focused_component

    def get_focused_component(self):
        """获取当前获得焦点的组件（别名）"""
        return self._focused_component
    
    def has_focus(self, component):
        """检查组件是否有焦点"""
        return self._focused_component is component
    
    def request_mouse_capture(self, component):
        """
        请求鼠标捕获 - 用于拖拽等需要持续接收鼠标事件的场景
        
        Args:
            component: 请求捕获鼠标的组件
        """
        self._mouse_capture_component = component
    
    def release_mouse_capture(self, component=None):
        """
        释放鼠标捕获
        
        Args:
            component: 可选，如果指定则只在该组件是当前捕获者时释放
        """
        if component is None or self._mouse_capture_component is component:
            self._mouse_capture_component = None
    
    def get_mouse_capture(self):
        """获取当前捕获鼠标的组件"""
        return self._mouse_capture_component
    
    def has_mouse_capture(self, component):
        """检查组件是否捕获了鼠标"""
        return self._mouse_capture_component is component
    
    def dispatch_keyboard_event(self, event):
        if self._focused_component:
            event.target = self._focused_component
            event.current_target = self._focused_component
            callbacks = getattr(self._focused_component, '_event_callbacks', {})
            event_type = getattr(event, 'type', None)
            if event_type and event_type in callbacks:
                try:
                    callbacks[event_type](event)
                except Exception as e:
                    print(f"Error in keyboard handler for {type(self._focused_component).__name__}: {e}")
            return getattr(event, 'is_stopped', False)
        return False
    
    def cleanup(self):
        """清理所有注册（用于测试或重置）"""
        self._focusable_components.clear()
        self._focused_component = None
        self._mouse_capture_component = None
