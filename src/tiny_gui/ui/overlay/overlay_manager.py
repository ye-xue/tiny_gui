"""浮层宿主：OverlayManager 与视觉层（BaseLayer / OverlayLayer）

布局契约（不变量）：
- 层（BaseLayer / OverlayLayer）严格贴合窗口约束：``layout(tight)`` 尺寸即窗口尺寸；
- 非锚定层内子组件使用 loose 约束并在 (0, 0) 落位，保持与重构前完全一致的坐标系；
- 锚定条目（``ContentEntry.placement``）的面板按内容 + 可用窗口约束布局，
  再落到每次布局重新解析的锚点位置（resize / 滚动 / DPI 后自然跟随）；
- 层对命中测试透明：``hit_test`` 恒 False，``find_component_at`` 只返回子组件结果；
  锚定条目额外把命中裁剪到面板实际矩形。

命中三段协议（OverlayManager.find_component_at）：
- 命中浮层组件 → 返回该组件；
- 浮层未命中且条目是 barrier → 返回 ``None``（拦截，不落到内容区）；
- 其余未命中 → 落到 BaseLayer，再未命中时返回 ``fallback``（通常是 Window 自身）。

点击外部关闭（OverlayManager.handle_overlay_outside_press）：
- MOUSE_DOWN 目标解析之前自顶向下检查；面板外且条目声明
  ``dismiss_on_outside_click`` 时调用组件钩子并消费事件；
- barrier 条目不会触发外部关闭；不再依赖全屏 ``hit_test=True``。

浮层生命周期（OverlayHost 契约）：
- 入栈即建层并挂载（组件在调用方 context 作用域内 mount，Portal 的 Context 语义不变）；
- 出栈只隐藏组件并保留层与实例（层表面由渲染器回收，再次入栈时重建）；
- dispose 才卸载层子树并从管理器移除。
"""

from typing import Any, Dict, List, Optional, Tuple

from ...core import ContentStack
from ...platform import BASE_LAYER
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from .placement import OverlayPlacement, OverlaySide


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
    """单个浮层条目的视觉层：一个层只持有该条目的组件。

    锚定条目（``placement`` 非 None）在 layout 中按面板内容尺寸布局，并把
    面板左上角落到解析后的锚点位置；非锚定条目保持 loose 窗口约束 + ``(0, 0)``。
    层自身始终 tight 窗口，命中测试对锚定条目裁剪到面板矩形。
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        placement: Optional[OverlayPlacement] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._child: Optional[Component] = None
        self.placement: Optional[OverlayPlacement] = placement
        # 最近一次布局解析出的实际放置方向（翻转后），供气泡类浮层绘制箭头
        self.resolved_side: Optional[OverlaySide] = None
        if child is not None:
            self.attach(child)

    @property
    def child(self) -> Optional[Component]:
        return self._child

    def attach(self, child: Component):
        """挂到本层（不触发挂载，挂载经 add_child 的常规传播）。"""
        self._child = child
        self.resolved_side = None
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
        self.resolved_side = None

    @property
    def visible(self) -> bool:
        # 层可见性随子组件：隐藏的保留层不参与布局/绘制/定时器通知
        if self._child is not None:
            return self._child.visible
        return self._visible

    @visible.setter
    def visible(self, value: bool):
        # 层是单子组件的视觉代理：有子组件时委托给它，避免写入被 getter 忽略
        child = self._child
        if child is not None:
            child.visible = bool(value)
        else:
            self._visible = bool(value)

    @property
    def visual_token(self) -> "OverlayLayer":
        """分层渲染的视觉组 token（层自身）。"""
        return self

    def _panel_constraints(self, placement: OverlayPlacement) -> BoxConstraints:
        """锚定面板的内容约束：窗口可用区域，可选与锚点等宽。"""
        margin = placement.margin
        max_width = max(0.0, self.width - 2 * margin)
        max_height = max(0.0, self.height - 2 * margin)
        anchor_rect = placement.anchor_rect()
        if placement.match_anchor_width and anchor_rect is not None:
            width = min(float(anchor_rect[2]), max_width)
            return BoxConstraints(
                min_width=width,
                max_width=width,
                min_height=0.0,
                max_height=max_height,
            )
        return BoxConstraints.loose(max_width, max_height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width, self.height = constraints.constrain(constraints.max_width, constraints.max_height)
        child = self._child
        if child is not None:
            placement = self.placement
            if placement is None:
                self.resolved_side = None
                child_constraints = BoxConstraints.loose(self.width, self.height)
                child_w, child_h = child.layout(child_constraints)
                child.set_bounds_internal(0, 0, child_w, child_h)
            else:
                child_w, child_h = child.layout(self._panel_constraints(placement))
                x, y, side = placement.resolve(
                    (child_w, child_h), (self.width, self.height)
                )
                self.resolved_side = side
                notify_side = getattr(child, "on_overlay_side_resolved", None)
                if callable(notify_side):
                    notify_side(side)
                child.set_bounds_internal(x, y, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        child = self._child
        if child is not None and child.visible:
            child.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        child = self._child
        if not self.visible or child is None or not child.visible:
            return None
        local_x = x - child.offset_x
        local_y = y - child.offset_y
        if self.placement is not None and not (
            0 <= local_x <= child.width and 0 <= local_y <= child.height
        ):
            # 锚定条目只命中面板实际矩形（barrier 的全窗拦截由 OverlayManager 负责）
            return None
        return child.find_component_at(local_x, local_y)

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

    def _ensure_content_child(self, child: Component) -> None:
        """内容区与浮层层互斥：已由浮层层持有的组件禁止再加入内容树。"""
        if self.is_overlay_component(child):
            raise ValueError(
                "Component is already owned by an overlay layer; "
                "dispose the overlay before adding it as content"
            )

    def add_content(self, child: Component):
        self._ensure_content_child(child)
        self._base_layer.add_child(child)
        self.request_repaint()

    def insert_content(self, index: int, child: Component):
        self._ensure_content_child(child)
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
        self._ensure_content_child(new_child)
        self._base_layer.replace_child(old_child, new_child)
        self.request_repaint()

    def clear_content(self):
        self._base_layer.clear_children()
        self.request_repaint()

    def swap_content(self, i: int, j: int):
        self._base_layer.swap_children(i, j)
        self.request_layout()

    # ==================== 浮层宿主协议（ContentStack host） ====================

    def _refresh_interaction(self) -> None:
        """浮层层级/可见性变化后校正焦点、鼠标捕获与悬停态（Window 实现）。"""
        window = self.get_root_window()
        refresh = getattr(window, "refresh_overlay_interaction", None)
        if refresh is not None:
            refresh()

    @staticmethod
    def _apply_visibility(component: Component, visible: bool) -> None:
        """按浮层语义切换可见性。

        ``_OverlayComponentBase`` 子类经 ``_apply_overlay_visibility`` 走
        ``show()`` / ``hide()``（触发 ``_on_show`` / ``_on_hide`` 与过渡动画）；
        普通组件直接设置 ``visible``。
        """
        apply = getattr(component, "_apply_overlay_visibility", None)
        if callable(apply):
            apply(visible)
            return
        if bool(component.visible) == visible:
            return
        component.visible = visible
        component.request_layout()

    def _attach_overlay_entry(self, entry, show: bool) -> bool:
        """入栈：确保组件挂载在独立层中；返回 True（层子树由管理器拥有）。"""
        component = entry.component
        if not isinstance(component, Component):
            raise TypeError(f"overlay expects a Component, got {type(component).__name__}")

        layer = self._layers.get(component)
        if layer is None:
            # 声明父（O1.1）：优先沿用已记录的声明关系；其次取采用前的宿主父
            # （普通内容组件被提升时，原父即声明者）；都缺失时用显式 owner，
            # 最后回退到根 Window（命令式 show_overlay 的窗口级浮层）。
            declarer = component._logical_parent
            previous_parent = component.parent
            if (
                declarer is None
                and previous_parent is not None
                and not isinstance(previous_parent, OverlayLayer)
            ):
                declarer = previous_parent
            if declarer is None:
                declarer = entry.owner if entry.owner is not None else self.get_root_window()

            if previous_parent is not None:
                # 普通内容组件被提升为浮层：从原父摘下（不卸载），改由层持有
                previous_parent.detach_child(component)

            # 声明关系在 mount 之前写入：on_mount 内的 context 读取与
            # 晚到 add_child 都能沿 logical_parent 找到声明处
            component._set_logical_parent(declarer)
            if not component._is_mounted:
                # 先于层挂载：捕获调用方 context 作用域（Portal 的 Context 语义）
                component.mount()

            layer = OverlayLayer()
            layer.attach(component)
            self._layers[component] = layer
            self.add_child(layer)

        # 放置描述以条目为权威，层只是布局期读取的派生引用（T2.1 决策二）
        layer.placement = entry.placement

        if show:
            self._apply_visibility(component, True)
        component.request_layout()
        self.request_layout()
        self._refresh_interaction()
        return True

    def _detach_overlay_entry(self, entry) -> None:
        """出栈：隐藏组件并保留层与实例（层表面由渲染器回收）。"""
        component = entry.component
        if not getattr(component, "_is_mounted", False):
            return
        self._apply_visibility(component, False)
        component.request_layout()
        self.request_layout()
        self._refresh_interaction()

    def _dispose_overlay_entry(self, entry) -> None:
        self._dispose_component(entry.component)

    def _dispose_overlay_component(self, component: Component) -> None:
        """销毁已出栈但仍保留层组的组件（stack-only 浮层的兜底路径）。"""
        self._dispose_component(component)

    def _reorder_overlay_entries(self) -> None:
        # 层序由 stack.entries 决定（visual_layers/render 均按栈序），只需重绘
        self.request_repaint()
        self._refresh_interaction()

    def dispose_owned_by(self, owner) -> int:
        """销毁 owner 名下的全部浮层（生命周期级联，见 ContentStack.dispose_owned_by）。"""
        return self.stack.dispose_owned_by(owner)

    def _clear_overlay_entries(self) -> None:
        # 清空包含出栈后保留的隐藏层：以层注册表为权威，而不是当前栈条目
        for component in list(self._layers):
            self._dispose_component(component)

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
        # 销毁是声明关系的终点（O1.1）：解除 logical_parent，避免级联/查询命中幽灵声明
        component._set_logical_parent(None)
        self.request_layout()
        self._refresh_interaction()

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
            layer = self._layers.get(component)
            if layer is not None:
                # 经层命中：锚定条目由层把命中裁剪到面板矩形（层恒在 (0, 0)）
                result: Optional[Component] = layer.find_component_at(
                    x - layer.offset_x, y - layer.offset_y
                )
            else:
                result = component.find_component_at(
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

    def handle_overlay_outside_press(self, x: float, y: float) -> bool:
        """处理浮层面板外的 MOUSE_DOWN（点击外部关闭）。

        自顶向下遍历可见条目：

        - 命中面板矩形 → 返回 False（事件按正常路径路由到面板）；
        - 条目是 barrier → 返回 False（遮罩拦截，不触发关闭）；
        - 条目声明 ``dismiss_on_outside_click`` → 调用组件的
          ``_on_overlay_outside_press(x, y)``（缺省回退到 ``hide()``）并消费事件；
        - 其余条目继续向下检查。

        返回 True 表示事件已被消费（调用方不应再路由/合成 CLICK）。

        这里不使用全屏 ``hit_test=True``：只有面板实际矩形参与"内/外"判定，
        面板外的点击由本方法在目标解析之前拦截。
        """
        for entry in reversed(self.stack.entries):
            component = entry.component
            if not component.visible:
                continue

            local_x = x - component.offset_x
            local_y = y - component.offset_y
            if component.contains_point(local_x, local_y):
                return False
            if entry.barrier:
                return False
            if not entry.dismiss_on_outside_click:
                continue

            handler = getattr(component, "_on_overlay_outside_press", None)
            if callable(handler):
                handler(x, y)
            else:
                hide = getattr(component, "hide", None)
                if callable(hide):
                    hide()
                else:
                    component.visible = False
                    component.request_layout()
            return True
        return False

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
            # 窗口销毁 = 全部浮层终态：解除声明关系，避免指向已卸载的声明者
            component._set_logical_parent(None)
        self._layers.clear()
        self.stack.clear()
        super().on_unmount()


__all__ = ["BaseLayer", "OverlayLayer", "OverlayManager"]
