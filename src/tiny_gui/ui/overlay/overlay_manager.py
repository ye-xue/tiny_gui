"""浮层宿主：OverlayManager 与视觉层（BaseLayer / OverlayLayer）

布局契约（不变量）：
- 层（BaseLayer / OverlayLayer）严格贴合窗口约束：``layout(tight)`` 尺寸即窗口尺寸；
- 层内子组件使用 loose 约束并在 (0, 0) 落位，保持与重构前完全一致的坐标系；
- 层对命中测试透明：``hit_test`` 恒 False，``find_component_at`` 只返回子组件结果。

命中三段协议（OverlayManager.find_component_at）：
- 命中浮层组件 → 返回该组件；
- 浮层未命中且条目是 barrier → 返回 ``None``（拦截，不落到内容区）；
- 其余未命中 → 落到 BaseLayer，再未命中时返回 ``fallback``（通常是 Window 自身）。

浮层生命周期（OverlayHost 契约）：
- 入栈即建层并挂载（组件在调用方 context 作用域内 mount，Portal 的 Context 语义不变）；
- 出栈只隐藏组件并保留层（实例与层表面可复用）；
- dispose 才卸载层子树并从管理器移除。
"""

from typing import Any, Dict, List, Optional, Tuple

from ...core import ContentStack
from ...platform import BASE_LAYER
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component


class BaseLayer(Component):
    """内容区视觉层：容纳全部内容组件，统一绘制到 BASE_LAYER。"""

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(constraints.max_width, constraints.max_height)
        child_constraints = BoxConstraints.loose(self.width, self.height)
        for child in self._children:
            if child.visible:
                child_w, child_h = child.layout(child_constraints)
                child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        for child in reversed(self._children):
            if not child.visible:
                continue
            result: Optional[Component] = child.find_component_at(
                x - child.offset_x, y - child.offset_y
            )
            if result is not None:
                return result
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


class OverlayLayer(Component):
    """单个浮层条目的视觉层：一个层只持有该条目的组件。"""

    def __init__(self, child: Optional[Component] = None, **kwargs):
        super().__init__(**kwargs)
        self._child: Optional[Component] = None
        if child is not None:
            self.attach(child)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    def attach(self, child: Component):
        """挂到本层（不触发挂载，挂载经 add_child 的常规传播）。"""
        self._child = child
        child.parent = self
        if child not in self._children:
            self._children.append(child)

    def detach(self):
        """摘下子组件（不卸载，生命周期由调用方决定）。"""
        child = self._child
        if child is not None and child in self._children:
            self._children.remove(child)
        if child is not None:
            child.parent = None
        self._child = None

    @property
    def visible(self) -> bool:
        # 层可见性随子组件：隐藏的保留层不参与布局/绘制/定时器通知
        if self._child is not None:
            return self._child.visible
        return self._visible

    @visible.setter
    def visible(self, value: bool):
        self._visible = bool(value)

    @property
    def visual_token(self) -> "OverlayLayer":
        """分层渲染的视觉组 token（层自身）。"""
        return self

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(constraints.max_width, constraints.max_height)
        child = self._child
        if child is not None:
            child_constraints = BoxConstraints.loose(self.width, self.height)
            child_w, child_h = child.layout(child_constraints)
            child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        child = self._child
        if child is not None and child.visible:
            child.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        child = self._child
        if not self.visible or child is None or not child.visible:
            return None
        return child.find_component_at(x - child.offset_x, y - child.offset_y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


class OverlayManager(Component):
    """窗口唯一的直接子组件：内容区 + 浮层层级的宿主。

    - 自身尺寸贴合窗口（tight 布局）；
    - ``stack`` 是 ContentStack（顺序/barrier 的唯一权威），宿主机能由本类实现；
    - ``_children`` = [BaseLayer] + 全部层（含出栈后保留的隐藏层）；
    - 绘制/命中按 ``stack.entries`` 顺序，与 ``_children`` 顺序解耦。
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._base_layer = BaseLayer()
        self.add_child(self._base_layer)
        self._layers: Dict[Component, OverlayLayer] = {}
        self.stack = ContentStack(host=self)

    # ==================== 查询 ====================

    @property
    def base_layer(self) -> BaseLayer:
        return self._base_layer

    def content_components(self) -> List[Component]:
        """内容区组件（含隐藏组件，按树序）"""
        return list(self._base_layer.children)

    def active_overlay_components(self) -> List[Component]:
        """栈内浮层组件（按栈序，从底到顶）"""
        return [entry.component for entry in self.stack.entries]

    def compat_children(self) -> List[Component]:
        """兼容视图：内容组件 + 栈内浮层组件（旧 Window.children 语义）"""
        return self.content_components() + self.active_overlay_components()

    def layer_for(self, component: Component) -> Optional[OverlayLayer]:
        return self._layers.get(component)

    def is_overlay_component(self, component: Component) -> bool:
        """组件是否由本管理器以浮层层持有（含出栈保留的隐藏层）"""
        return component in self._layers

    def is_layer_active(self, layer: OverlayLayer) -> bool:
        child = layer.child
        return child is not None and self.stack.get_entry(child) is not None

    def visual_layers(self) -> List[Tuple[Any, Component]]:
        """当前帧视觉组（自底向上）：[(BASE_LAYER, base), (layer, layer), ...]"""
        result: List[Tuple[Any, Component]] = [(BASE_LAYER, self._base_layer)]
        for entry in self.stack.entries:
            layer = self._layers.get(entry.component)
            if layer is not None:
                result.append((layer.visual_token, layer))
        return result

    # ==================== 内容区 ====================

    def add_content(self, child: Component):
        self._base_layer.add_child(child)
        self.request_repaint()

    def insert_content(self, index: int, child: Component):
        self._base_layer.insert_child(index, child)
        self.request_repaint()

    def remove_content(self, child: Component):
        self._base_layer.remove_child(child)
        self.request_repaint()

    def remove_content_at(self, index: int) -> Component:
        child = self._base_layer.remove_child_at(index)
        self.request_repaint()
        return child

    def replace_content(self, old_child: Component, new_child: Component):
        self._base_layer.replace_child(old_child, new_child)
        self.request_repaint()

    def clear_content(self):
        self._base_layer.clear_children()
        self.request_repaint()

    def swap_content(self, i: int, j: int):
        self._base_layer.swap_children(i, j)
        self.request_layout()

    # ==================== 浮层宿主协议（ContentStack host） ====================

    def _attach_overlay_entry(self, entry, show: bool) -> bool:
        """入栈：确保组件挂载在独立层中；返回 True（层子树由管理器拥有）。"""
        component = entry.component
        if not isinstance(component, Component):
            raise TypeError(f"overlay expects a Component, got {type(component).__name__}")

        layer = self._layers.get(component)
        if layer is None:
            old_parent = component.parent
            if old_parent is not None and component in getattr(old_parent, "_children", ()):
                # 普通内容组件被提升为浮层：从原父摘下（不卸载），改由层持有
                old_parent._children.remove(component)
                component.parent = None

            if not component._is_mounted:
                # 先于层挂载：捕获调用方 context 作用域（Portal 的 Context 语义）
                component.mount()

            layer = OverlayLayer()
            layer.attach(component)
            self._layers[component] = layer
            self.add_child(layer)

        if show and not component.visible:
            component.visible = True
        component.request_layout()
        self.request_layout()
        return True

    def _detach_overlay_entry(self, entry) -> None:
        """出栈：隐藏组件并保留层（实例与表面可复用）。"""
        component = entry.component
        if not getattr(component, "_is_mounted", False):
            return
        if component.visible:
            component.visible = False
        component.request_layout()
        self.request_layout()

    def _dispose_overlay_entry(self, entry) -> None:
        self._dispose_component(entry.component)

    def _dispose_overlay_component(self, component: Component) -> None:
        """销毁已出栈但仍保留层组的组件（stack-only 浮层的兜底路径）。"""
        self._dispose_component(component)

    def _reorder_overlay_entries(self) -> None:
        # 层序由 stack.entries 决定（visual_layers/render 均按栈序），只需重绘
        self.request_repaint()

    def _clear_overlay_entries(self) -> None:
        for entry in self.stack.entries:
            self._dispose_component(entry.component)

    def _dispose_component(self, component: Component) -> None:
        layer = self._layers.pop(component, None)
        if layer is None:
            return
        if layer._is_mounted:
            layer.unmount()
        elif getattr(component, "_is_mounted", False):
            # 窗口未挂载时手动 mount 的组件（如 early Portal）：层未挂，仍需闭合组件生命周期
            component.unmount()
        if layer in self._children:
            self._children.remove(layer)
        layer.detach()
        layer.parent = None
        self.request_layout()

    # ==================== 布局 / 绘制 / 命中 ====================

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(constraints.max_width, constraints.max_height)
        layer_constraints = BoxConstraints.tight(self.width, self.height)
        for child in self._children:
            if not child.visible:
                continue
            child_w, child_h = child.layout(layer_constraints)
            child.set_bounds_internal(0, 0, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._base_layer.paint(context)
        for entry in self.stack.entries:
            layer = self._layers.get(entry.component)
            if layer is not None:
                layer.paint(context)

    def find_component_at(
        self, x: float, y: float, fallback: Optional[Component] = None
    ) -> Optional[Component]:
        for entry in reversed(self.stack.entries):
            component = entry.component
            if not component.visible:
                continue
            result: Optional[Component] = component.find_component_at(
                x - component.offset_x, y - component.offset_y
            )
            if result is not None:
                return result
            if entry.barrier:
                return None

        base_result: Optional[Component] = self._base_layer.find_component_at(x, y)
        if base_result is not None:
            return base_result
        return fallback

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False

    # ==================== 生命周期 ====================

    def on_unmount(self):
        # 内容与层子树已由 unmount 递归卸载；这里只清理层元数据，避免残留引用
        for component, layer in list(self._layers.items()):
            layer.detach()
            layer.parent = None
            if layer in self._children:
                self._children.remove(layer)
        self._layers.clear()
        self.stack.clear()
        super().on_unmount()


__all__ = ["BaseLayer", "OverlayLayer", "OverlayManager"]
