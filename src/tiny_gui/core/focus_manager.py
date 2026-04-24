"""
FocusManager - 统一的焦点管理器

负责管理所有可聚焦组件的焦点状态，确保同一时间只有一个组件获得焦点。
支持键盘事件分发到焦点组件。
"""

from typing import Optional, Set
from dataclasses import dataclass


class FocusManager:
    """
    焦点管理器 - 单例模式
    
    管理所有可聚焦组件，当新组件获得焦点时自动清除其他组件的焦点。
    """
    
    _instance = None
    _focused_component = None  # 当前获得焦点的组件（用于键盘事件）
    _mouse_capture_component = None  # ✅ 当前捕获鼠标的组件（用于拖拽）
    _focusable_components = set()  # 所有可聚焦组件的引用（弱引用）
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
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
        # 如果取消注册的是当前焦点组件，清除焦点
        if self._focused_component is component:
            self._focused_component = None
    
    def request_focus(self, component):
        """
        请求焦点 - 自动清除其他组件的焦点
        
        Args:
            component: 请求焦点的组件
        """
        # 如果已经是当前焦点，不做任何操作
        if self._focused_component is component:
            return
        
        # 清除当前焦点组件
        if self._focused_component is not None:
            old_component = self._focused_component
            self._focused_component = None
            # 通知旧组件失去焦点
            if hasattr(old_component, 'on_blur'):
                old_component.on_blur()
        
        # 设置新焦点组件
        self._focused_component = component
        # 通知新组件获得焦点
        if hasattr(component, 'on_focus'):
            component.on_focus()
    
    def clear_focus(self):
        """清除所有焦点"""
        if self._focused_component is not None:
            old_component = self._focused_component
            self._focused_component = None
            if hasattr(old_component, 'on_blur'):
                old_component.on_blur()
    
    def get_focused(self):
        """获取当前获得焦点的组件"""
        return self._focused_component
    
    def has_focus(self, component):
        """检查组件是否有焦点"""
        return self._focused_component is component
    
    # ✅ 鼠标捕获相关方法
    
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
        """
        将键盘事件分发给当前焦点组件
        
        Args:
            event: 键盘事件对象
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        if self._focused_component and hasattr(self._focused_component, 'handle_event'):
            self._focused_component.handle_event(event)
            # 检查事件是否被停止传播
            return getattr(event, '_propagation_stopped', False)
        return False
    
    def cleanup(self):
        """清理所有注册（用于测试或重置）"""
        self._focusable_components.clear()
        self._focused_component = None
        self._mouse_capture_component = None  # ✅ 清理鼠标捕获


# 全局焦点管理器实例
focus_manager = FocusManager()
