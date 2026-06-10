"""
Z轴管理器 - 管理组件的堆叠层级
基于主题系统中的Z-Index令牌
"""

from typing import Dict, List, Optional
from ..theme.tokens import ZIndexTokens


class ZIndexManager:
    """
    Z轴管理器
    
    负责管理组件的堆叠顺序，确保不同层级的组件正确显示。
    使用主题系统中定义的Z-Index令牌。
    
    层级结构（从低到高）：
    - Z_INDEX_BASE (2000): 基础层级
    - Z_INDEX_DROPDOWN (2100): 下拉菜单
    - Z_INDEX_STICKY (2200): 吸顶元素
    - Z_INDEX_FIXED (2300): 固定定位
    - Z_INDEX_MODAL (2400): 模态框
    - Z_INDEX_POPOVER (2500): 气泡卡片
    - Z_INDEX_TOOLTIP (2600): 文字提示
    - Z_INDEX_NOTIFICATION (2700): 通知
    - Z_INDEX_LOADING (2800): 加载遮罩
    - Z_INDEX_MESSAGE (2900): 消息提示
    - Z_INDEX_FULLSCREEN (3000): 全屏显示
    """
    
    def __init__(self):
        # 每个层级的组件列表 {z_index: [components]}
        self._layers: Dict[int, List] = {}
        
        # 组件到层级的映射 {component: z_index}
        self._component_layers: Dict = {}
    
    def register_component(self, component, z_index: int = None, layer_name: str = None):
        """
        注册组件到指定层级
        
        Args:
            component: 要注册的组件
            z_index: Z-Index值（优先使用）
            layer_name: 层级名称（如 'message', 'notification'）
        """
        # 如果提供了层级名称，转换为Z-Index
        if layer_name and z_index is None:
            z_index = self._get_z_index_by_name(layer_name)
        
        # 如果没有指定层级，使用基础层级
        if z_index is None:
            z_index = ZIndexTokens.Z_INDEX_BASE
        
        # 移除旧的注册（如果存在）
        if component in self._component_layers:
            self.unregister_component(component)
        
        # 添加到新层级
        if z_index not in self._layers:
            self._layers[z_index] = []
        
        self._layers[z_index].append(component)
        self._component_layers[component] = z_index
    
    def unregister_component(self, component):
        """
        取消注册组件
        
        Args:
            component: 要取消注册的组件
        """
        if (z_index := self._component_layers.get(component)) is not None:
            if z_index in self._layers:
                if component in self._layers[z_index]:
                    self._layers[z_index].remove(component)
                # 如果该层级为空，删除它
                if not self._layers[z_index]:
                    del self._layers[z_index]
            del self._component_layers[component]
    
    def get_sorted_components(self) -> List:
        """
        获取按Z-Index排序的所有组件（从低到高）
        
        Returns:
            排序后的组件列表
        """
        sorted_components = []
        
        # 按Z-Index从小到大排序
        for z_index in sorted(self._layers.keys()):
            sorted_components.extend(self._layers[z_index])
        
        return sorted_components
    
    def get_components_at_layer(self, z_index: int) -> List:
        """
        获取指定层级的所有组件
        
        Args:
            z_index: Z-Index值
        
        Returns:
            该层级的组件列表
        """
        return self._layers.get(z_index, [])
    
    def get_z_index(self, component) -> Optional[int]:
        """
        获取组件的Z-Index
        
        Args:
            component: 组件对象
        
        Returns:
            Z-Index值，如果未注册则返回None
        """
        return self._component_layers.get(component)
    
    def move_to_front(self, component):
        """
        将组件移到同层级的最前面（最后渲染）
        
        Args:
            component: 要移动的组件
        """
        if (z_index := self._component_layers.get(component)) is not None:
            if z_index in self._layers:
                if component in self._layers[z_index]:
                    self._layers[z_index].remove(component)
                    self._layers[z_index].append(component)
    
    def move_to_back(self, component):
        """
        将组件移到同层级的最后面（最先渲染）
        
        Args:
            component: 要移动的组件
        """
        if (z_index := self._component_layers.get(component)) is not None:
            if z_index in self._layers:
                if component in self._layers[z_index]:
                    self._layers[z_index].remove(component)
                    self._layers[z_index].insert(0, component)
    
    @staticmethod
    def _get_z_index_by_name(layer_name: str) -> int:
        """
        根据层级名称获取Z-Index值
        
        Args:
            layer_name: 层级名称
        
        Returns:
            Z-Index值
        """
        layer_map = {
            'base': ZIndexTokens.Z_INDEX_BASE,
            'dropdown': ZIndexTokens.Z_INDEX_DROPDOWN,
            'sticky': ZIndexTokens.Z_INDEX_STICKY,
            'fixed': ZIndexTokens.Z_INDEX_FIXED,
            'modal': ZIndexTokens.Z_INDEX_MODAL,
            'popover': ZIndexTokens.Z_INDEX_POPOVER,
            'tooltip': ZIndexTokens.Z_INDEX_TOOLTIP,
            'notification': ZIndexTokens.Z_INDEX_NOTIFICATION,
            'loading': ZIndexTokens.Z_INDEX_LOADING,
            'message': ZIndexTokens.Z_INDEX_MESSAGE,
            'fullscreen': ZIndexTokens.Z_INDEX_FULLSCREEN,
        }
        return layer_map.get(layer_name.lower(), ZIndexTokens.Z_INDEX_BASE)
    
    def clear(self):
        """清空所有层级"""
        self._layers.clear()
        self._component_layers.clear()
    
    def get_layer_count(self) -> int:
        """获取层级数量"""
        return len(self._layers)
    
    def get_max_zindex(self) -> int:
        """
        获取当前已使用的最大 Z-Index 值

        如果没有任何组件注册，返回基础层级 Z_INDEX_BASE。
        组件需要显示在最顶层时，可以使用此值 + 偏移量来确保叠到最高。

        Returns:
            当前最大 Z-Index 值
        """
        if self._layers:
            return max(self._layers.keys())
        return ZIndexTokens.Z_INDEX_BASE

    def get_total_components(self) -> int:
        """获取注册的组件总数"""
        return sum(len(components) for components in self._layers.values())
