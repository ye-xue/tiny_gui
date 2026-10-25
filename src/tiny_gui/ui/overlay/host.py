"""浮层宿主：OverlayHost 组件与命名语义层（O1.2）

模型（ADR 0004）：

- **宿主是组件，不是管理器**：``OverlayHost`` 是窗口内容根（可配置、可嵌套），
  内部持有内容层 ``BaseLayer`` 与一组**命名语义层** ``OverlayLayer``。
- **z 序唯一**：宿主子节点顺序 = 层顺序（自底向顶）；层内子节点顺序 = 层内 z 序。
  没有并行的 ``entries`` 顺序来源。
- **层是语义 band**：``layers=`` 配置层名与顺序（默认
  ``["loading", "modal", "message", "notification", "popover", "tooltip"]``）；
  0.7 的兼容层名（``dropdown`` / ``fixed`` / ``sticky`` / ``fullscreen``）
  按内置优先级惰性插入。调整 ``set_layer_order`` 即调整 z 序。
- **层内可承载多个条目**：层内每个子组件按自己的 ``placement`` 落位；
  未锚定条目收到 loose 窗口约束并定位 ``(0, 0)``。
- **视觉组**：一个命名层一个 visual token（``layer.visual_token`` 即层自身）；
  空层不声明、不参与布局/绘制/命中。

``stack`` 是宿主内部的条目账本（私有，O5.3 删除），只保存 barrier / owner /
placement / dismiss 等元数据；布局/绘制/命中/z 序不读它。

布局契约（不变量）：

- host 与层严格贴合窗口约束（``layout(tight)`` 尺寸即窗口尺寸）；
- 层内未锚定子组件使用 loose 约束并在 ``(0, 0)`` 落位；
- 锚定条目（``entry.placement``）的面板按内容 + 可用窗口约束布局，
  再落到每次布局重新解析的锚点位置（resize / 滚动 / DPI 后自然跟随）；
- 层对命中测试透明：``hit_test`` 恒 False，``find_component_at`` 只返回子组件结果；
  锚定条目额外把命中裁剪到面板实际矩形。

命中三段协议（``OverlayHost.find_component_at``）：

- 命中浮层组件 → 返回该组件；
- 层内未命中且该层有效 barrier → 返回 ``None``（拦截，不落到内容区）；
- 其余未命中 → 落到 BaseLayer，再未命中时返回 ``fallback``（通常是 Window 自身）。

点击外部关闭（``OverlayHost.handle_overlay_outside_press``）：

- ``MOUSE_DOWN`` 目标解析之前自顶向下检查；面板外且条目声明
  ``dismiss_on_outside_click`` 时调用组件钩子并消费事件；
- barrier 条目不会触发外部关闭；不用全屏 ``hit_test=True``。

浮层生命周期（0.7 过渡语义，O1.3 起改为 adopt/release/dispose）：

- 入栈即确保层存在并把组件挂到层内（组件在调用方 context 作用域内 mount）；
- 出栈只隐藏组件（层内保留，可再次入栈复用）；
- dispose 才从层内摘除并卸载组件。
"""

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional, Tuple

from ...core._overlay_ledger import _OverlayLedger
from ...platform import BASE_LAYER
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from .placement import OverlayPlacement, OverlaySide

if TYPE_CHECKING:  # pragma: no cover - 仅类型检查（避免运行时循环导入）
    from .handle import OverlayHandle

#: 默认命名层（自底向顶）。注意：modal 之下是 loading；message/notification
#: 在 modal 之上、popover/tooltip 之下；需要全局阻塞时把 loading 移到 modal 之上。
DEFAULT_LAYERS: Tuple[str, ...] = (
    "loading",
    "modal",
    "message",
    "notification",
    "popover",
    "tooltip",
)

#: 已知层名的默认 band 优先级（自底向顶），用于惰性创建/排序。
#: 公共默认层之外还包含 0.7 兼容层名，保证 Select / Menu / Picker / Fullscreen
#: 在迁移期落到稳定 band。
LAYER_BAND_ORDER: Tuple[str, ...] = (
    "loading",
    "modal",
    "message",
    "notification",
    "dropdown",
    "popover",
    "fixed",
    "sticky",
    "tooltip",
    "fullscreen",
)

#: 层名 → 默认 barrier（命中在层边界停止）
LAYER_BARRIER_DEFAULTS: Dict[str, bool] = {
    "loading": True,
    "modal": True,
    "fullscreen": True,
    "notification": False,
    "message": False,
    "dropdown": False,
    "popover": False,
    "fixed": False,
    "sticky": False,
    "tooltip": False,
}

#: 层名 → 是否默认焦点陷阱（Tab 不逃逸）
LAYER_FOCUS_TRAP_DEFAULTS: Dict[str, bool] = {
    "modal": True,
    "fullscreen": True,
    "loading": True,
}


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
    """一个命名语义层的视觉与命中单元（宿主的有序子节点）。

    - 层自身贴合窗口（tight），对命中透明；
    - 层内每个子组件独立落位：有 ``placement`` 时按锚点解析，否则 loose + ``(0, 0)``；
    - 锚定子组件的命中裁剪到面板实际矩形；
    - 一个层一个 visual token（层自身），分层渲染按层做脏区归因。
    """

    def __init__(
        self,
        name: str = "",
        child: Optional[Component] = None,
        placement: Optional[OverlayPlacement] = None,
        barrier: Optional[bool] = None,
        focus_trap: Optional[bool] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.name = name
        self.barrier = LAYER_BARRIER_DEFAULTS.get(name, False) if barrier is None else bool(barrier)
        self.focus_trap = (
            LAYER_FOCUS_TRAP_DEFAULTS.get(name, False) if focus_trap is None else bool(focus_trap)
        )
        self._placements: Dict[Component, Optional[OverlayPlacement]] = {}
        self._resolved_sides: Dict[Component, Optional[OverlaySide]] = {}
        self._default_placement: Optional[OverlayPlacement] = placement
        if child is not None:
            self.attach(child, placement)

    # ==================== 子组件管理 ====================

    @property
    def child(self) -> Optional[Component]:
        """首个（通常也是唯一）子组件；多层内条目场景请用 ``children``。"""
        return self._children[0] if self._children else None

    def attach(self, child: Component, placement: Optional[OverlayPlacement] = None):
        """把组件挂到本层（不触发挂载，挂载经 mount / add_child 的常规传播）。"""
        child.parent = self
        if child not in self._children:
            self._children.append(child)
        if placement is None:
            placement = self._default_placement
        self._placements[child] = placement
        self._resolved_sides.pop(child, None)

    def detach(self, child: Optional[Component] = None):
        """摘下子组件（不卸载，生命周期由调用方决定）。

        ``child`` 为 None 时清空整层（兼容 0.7 单子组件语义）。
        """
        targets = list(self._children) if child is None else [child]
        for target in targets:
            if target in self._children:
                self._children.remove(target)
            self._placements.pop(target, None)
            self._resolved_sides.pop(target, None)
            if target.parent is self:
                target.parent = None

    # ==================== 放置描述 ====================

    @property
    def placement(self) -> Optional[OverlayPlacement]:
        """兼容属性：单条目层的放置描述（多层内条目请用 ``placement_for``）。"""
        child = self.child
        if child is None:
            return self._default_placement
        return self._placements.get(child)

    @placement.setter
    def placement(self, value: Optional[OverlayPlacement]):
        self._default_placement = value
        for child in self._children:
            self._placements[child] = value

    def set_placement(self, child: Component, placement: Optional[OverlayPlacement]) -> None:
        """设置某个层内条目的放置描述（None = 非锚定 loose + (0,0)）。"""
        self._placements[child] = placement

    def placement_for(self, child: Component) -> Optional[OverlayPlacement]:
        return self._placements.get(child)

    @property
    def resolved_side(self) -> Optional[OverlaySide]:
        """最近一次布局解析出的放置方向（多层内条目请用 ``resolved_side_for``）。"""
        if len(self._children) == 1:
            return self._resolved_sides.get(self._children[0])
        return None

    @resolved_side.setter
    def resolved_side(self, value: Optional[OverlaySide]):
        for child in self._children:
            self._resolved_sides[child] = value

    def resolved_side_for(self, child: Component) -> Optional[OverlaySide]:
        return self._resolved_sides.get(child)

    # ==================== 可见性 / 视觉组 ====================

    @property
    def visible(self) -> bool:
        # 层可见性随子组件：空层不可见（不参与布局/绘制/视觉组）
        if self._children:
            return any(child.visible for child in self._children)
        return False

    @visible.setter
    def visible(self, value: bool):
        if self._children:
            for child in self._children:
                child.visible = bool(value)
        else:
            self._visible = bool(value)

    @property
    def visual_token(self) -> "OverlayLayer":
        """分层渲染的视觉组 token（层自身）。"""
        return self

    # ==================== 布局 / 绘制 / 命中 ====================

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
        for child in self._children:
            if not child.visible:
                continue
            placement = self._placements.get(child)
            if placement is None:
                self._resolved_sides[child] = None
                child_constraints = BoxConstraints.loose(self.width, self.height)
                child_w, child_h = child.layout(child_constraints)
                child.set_bounds_internal(0, 0, child_w, child_h)
            else:
                child_w, child_h = child.layout(self._panel_constraints(placement))
                x, y, side = placement.resolve((child_w, child_h), (self.width, self.height))
                self._resolved_sides[child] = side
                notify_side = getattr(child, "on_overlay_side_resolved", None)
                if callable(notify_side):
                    notify_side(side)
                child.set_bounds_internal(x, y, child_w, child_h)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            if child.visible:
                child.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        for child in reversed(self._children):
            if not child.visible:
                continue
            local_x = x - child.offset_x
            local_y = y - child.offset_y
            placement = self._placements.get(child)
            if placement is not None and not (
                0 <= local_x <= child.width and 0 <= local_y <= child.height
            ):
                # 锚定条目只命中面板实际矩形（barrier 的整层拦截由 host 负责）
                continue
            result = child.find_component_at(local_x, local_y)
            if result is not None:
                return result
        return None

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False


class OverlayHost(Component):
    """窗口浮层宿主组件：内容层 + 有序命名层。

    - 自身尺寸贴合窗口（tight 布局）；``_children = [BaseLayer] + 命名层...``
      （命名层顺序即 z 序，自底向顶）；
    - 每个命名层可承载多个浮层条目，层内子节点顺序即层内 z 序；
    - ``stack``（内部条目账本）是 0.7 过渡期元数据容器（barrier / owner /
      placement / dismiss 元数据），**布局/绘制/命中/z 序不再读它**。
    """

    def __init__(
        self,
        layers: Optional[List[str]] = None,
        content: Optional[Component] = None,
        default_layer: Optional[str] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.default_layer = default_layer
        # layers= 配置序（z 序自底向顶）；配置外兼容层名惰性插入
        self._configured_layers: List[str] = list(DEFAULT_LAYERS if layers is None else layers)
        self._layer_by_name: Dict[str, OverlayLayer] = {}
        # 采用期重入保护：adopt 内部触发 on_mount 再次 adopt 时只更新元数据
        self._adopting: set = set()

        self._base_layer = BaseLayer()
        if content is not None:
            self._base_layer.add_child(content)
        self.add_child(self._base_layer)

        # 配置层立即创建（空层不参与布局/绘制/命中），顺序 = z 序
        for name in self._configured_layers:
            self._ensure_layer(name)

        self.stack = _OverlayLedger(host=self)

    # ==================== 查询 ====================

    @property
    def base_layer(self) -> BaseLayer:
        return self._base_layer

    @property
    def layers(self) -> List[OverlayLayer]:
        """有序命名层（自底向顶），即当前 z 序。"""
        return [child for child in self._children if isinstance(child, OverlayLayer)]

    @property
    def layer_names(self) -> List[str]:
        return [layer.name for layer in self.layers]

    def get_layer(self, name: str) -> OverlayLayer:
        """按名取层（不存在时惰性创建并按 band 优先级插入）。"""
        return self._ensure_layer(name)

    def layer_for(self, component: Component) -> Optional[OverlayLayer]:
        """组件所在的命名层（未采用时 None）——兼容 0.7 的 layer_for。"""
        parent = getattr(component, "parent", None)
        return parent if isinstance(parent, OverlayLayer) else None

    def is_overlay_component(self, component: Component) -> bool:
        """组件是否由本宿主以浮层层持有（含出栈保留的隐藏条目）。"""
        return isinstance(getattr(component, "parent", None), OverlayLayer)

    def is_layer_active(self, layer: OverlayLayer) -> bool:
        """层内是否有活动条目（在浮层栈中，而非仅保留的隐藏实例）。"""
        return any(self.stack.get_entry(child) is not None for child in layer._children)

    # ==================== 条目查询（替代 0.7 只读账本接口） ====================

    @property
    def entries(self) -> List[Any]:
        """当前活动条目（按入栈顺序，只读副本；O5.3 随账本一起删除）。"""
        return list(self.stack.entries)

    @property
    def entry_count(self) -> int:
        """当前活动浮层条目数量。"""
        return self.stack.entry_count

    def contains(self, component: Component) -> bool:
        """组件当前是否为活动浮层条目（release 后返回 False）。"""
        return self.stack.get_entry(component) is not None

    def get_entry(self, component: Component):
        """组件对应的条目元数据（barrier / placement / dismiss 等；无则 None）。"""
        return self.stack.get_entry(component)

    def get_render_list(self) -> List[Component]:
        """按 z 序（底→顶）的活动浮层组件列表。"""
        return self.active_overlay_components()

    def move_to_front(self, component: Component) -> None:
        """层内置顶（仅影响所在命名层内的 z 序）。"""
        self.stack.move_to_front(component)

    def move_to_back(self, component: Component) -> None:
        """层内置底（仅影响所在命名层内的 z 序）。"""
        self.stack.move_to_back(component)

    def clear(self) -> None:
        """销毁全部浮层（窗口关闭/重置入口；等价 ``_clear_overlay_entries``）。"""
        self._clear_overlay_entries()

    def content_components(self) -> List[Component]:
        """内容区组件（含隐藏组件，按树序）"""
        return list(self._base_layer.children)

    def active_overlay_components(self) -> List[Component]:
        """活动浮层组件（z 序：层顺序 + 层内子序，自底向顶）"""
        return [
            child
            for layer in self.layers
            for child in layer._children
            if self.stack.get_entry(child) is not None
        ]

    def compat_children(self) -> List[Component]:
        """兼容视图：内容组件 + 活动浮层组件（旧 Window.children 语义）"""
        return self.content_components() + self.active_overlay_components()

    def visual_layers(self) -> List[Tuple[Any, Component]]:
        """当前帧视觉组（自底向上）：[(BASE_LAYER, base), (layer, layer), ...]

        只声明含活动条目的层；出栈后仅保留隐藏实例的层不声明（表面由渲染器回收）。
        """
        result: List[Tuple[Any, Component]] = [(BASE_LAYER, self._base_layer)]
        for layer in self.layers:
            if self.is_layer_active(layer):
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

    # ==================== 层顺序（z 序） ====================

    def _ensure_layer(self, name: Optional[str]) -> OverlayLayer:
        """按名取层；不存在时按优先级插入（惰性创建）。

        排序依据：先在 ``layers=`` 配置序列中找位置；配置外的兼容层名按
        :data:`LAYER_BAND_ORDER` 映射到配置序列中的相邻位置。
        """
        resolved = name if name else (self.default_layer or "modal")
        existing = self._layer_by_name.get(resolved)
        if existing is not None:
            return existing

        layer = OverlayLayer(
            name=resolved,
            barrier=LAYER_BARRIER_DEFAULTS.get(resolved, False),
        )
        self._layer_by_name[resolved] = layer

        target_rank = self._rank_of(resolved)
        insert_at = len(self._children)
        for index, child in enumerate(self._children):
            if not isinstance(child, OverlayLayer):
                continue
            if self._rank_of(child.name) > target_rank:
                insert_at = index
                break
        self.insert_child(insert_at, layer)
        self.request_layout()
        return layer

    def _rank_of(self, name: str) -> Tuple[int, int]:
        """层名排序键：(配置序列位置, 同位置先后)，用于稳定插入。

        配置内的层同位置排在配置外兼容层之后（例如 ``dropdown`` 位于
        ``notification`` 与 ``popover`` 之间时占 popover 之前的位置）。
        """
        if name in self._configured_layers:
            return (self._configured_layers.index(name), 1)
        try:
            band = LAYER_BAND_ORDER.index(name)
        except ValueError:
            return (len(self._configured_layers), 0)
        for index, configured in enumerate(self._configured_layers):
            try:
                configured_band = LAYER_BAND_ORDER.index(configured)
            except ValueError:
                continue
            if configured_band > band:
                return (index, 0)
        return (len(self._configured_layers), 0)

    def set_layer_order(self, names: List[str]) -> None:
        """调整命名层顺序（即 z 序）：不需要其他 API。"""
        for name in names:
            self._ensure_layer(name)
        self._configured_layers = list(names)
        ordered = sorted(self.layers, key=lambda layer: self._rank_of(layer.name))
        ordered_children: List[Component] = [self._base_layer]
        ordered_children.extend(ordered)
        self._children = ordered_children
        self.request_layout()

    @staticmethod
    def of(component: Component) -> "Optional[OverlayHost]":
        """沿 ``logical_parent`` 找最近的宿主（嵌套 host 取最近的）。"""
        node = getattr(component, "logical_parent", None)
        while node is not None:
            if isinstance(node, OverlayHost):
                return node
            node = getattr(node, "logical_parent", None)
        return None

    # ==================== adopt / release / dispose（O1.3） ====================

    def adopt(
        self,
        component: Component,
        *,
        layer: Optional[str] = None,
        placement: Optional[OverlayPlacement] = None,
        barrier: Optional[bool] = None,
        dismiss_on_outside_click: bool = False,
        owner: Optional[Component] = None,
        show: bool = True,
    ) -> "OverlayHandle":
        """采用组件到宿主层（幂等；重入只更新元数据，不建第二个层/条目）。

        - 创建/复用命名层 → 挂到层内 → 设置 ``logical_parent`` → mount（若未挂载）；
        - ``owner`` 是生命周期所有者（声明者）；None 时按声明父 / 根 Window 推断；
        - 声明但从未 adopt 的组件不占层（惰性采用由组件 ``show()`` 驱动）。
        """
        from .handle import OverlayHandle

        if component in self._adopting:
            # 重入 adopt（如 on_mount 内部再次 adopt）：只同步元数据
            self._update_entry_metadata(
                component,
                layer=layer,
                placement=placement,
                barrier=barrier,
                dismiss_on_outside_click=dismiss_on_outside_click,
                owner=owner,
                show=show,
            )
            return OverlayHandle(self, component)

        if getattr(component, "_overlay_disposed", False):
            raise RuntimeError(
                "Overlay instance was disposed and cannot be shown again; "
                "create a new instance"
            )

        current_layer = self.layer_for(component)
        entry = self.stack.get_entry(component)
        if current_layer is not None and entry is None:
            # release 后再次采用：复用层内实例，只重新入栈（不重新 mount）
            self.stack.push(
                component,
                layer_name=layer or current_layer.name,
                barrier=barrier,
                owner=owner if owner is not None else component._logical_parent,
                placement=placement,
                dismiss_on_outside_click=bool(dismiss_on_outside_click),
                show=show,
            )
            return OverlayHandle(self, component)

        if current_layer is not None:
            self._update_entry_metadata(
                component,
                layer=layer,
                placement=placement,
                barrier=barrier,
                dismiss_on_outside_click=dismiss_on_outside_click,
                owner=owner,
                show=show,
            )
            return OverlayHandle(self, component)

        self.stack.push(
            component,
            layer_name=layer or self.default_layer or "modal",
            barrier=barrier,
            owner=owner,
            placement=placement,
            dismiss_on_outside_click=bool(dismiss_on_outside_click),
            show=show,
        )
        return OverlayHandle(self, component)

    def _update_entry_metadata(
        self,
        component: Component,
        *,
        layer: Optional[str],
        placement: Optional[OverlayPlacement],
        barrier: Optional[bool],
        dismiss_on_outside_click: bool,
        owner: Optional[Component],
        show: bool,
    ) -> None:
        """同步已采用组件的条目元数据（层/放置/barrier/owner/可见性）。"""
        entry = self.stack.get_entry(component)
        current_layer = self.layer_for(component)

        if entry is not None and layer is not None:
            # 层名以最新 adopt 为准（含 mount 期重入自注册）；barrier 随层默认值重算
            if current_layer is None or layer != current_layer.name:
                entry.layer_name = layer
                if barrier is None:
                    entry.barrier = LAYER_BARRIER_DEFAULTS.get(layer, False)

        if current_layer is not None and layer is not None and layer != current_layer.name:
            # 层变化：从旧层摘出、挂到新层（z 序随 band 变化）
            current_layer.detach(component)
            new_layer = self._ensure_layer(layer)
            new_layer.attach(component, placement)
            current_layer = new_layer

        if placement is not None and current_layer is not None:
            current_layer.set_placement(component, placement)
        if entry is not None:
            if placement is not None:
                entry.placement = placement
            if barrier is not None:
                entry.barrier = bool(barrier)
            if dismiss_on_outside_click:
                entry.dismiss_on_outside_click = True
            if owner is not None:
                entry.owner = owner
                component._set_logical_parent(owner)

        if show:
            self._apply_visibility(component, True)
        component.request_layout()
        self.request_layout()
        self._refresh_interaction()

    def release(self, component: Component) -> None:
        """出栈并隐藏，**保留层内实例**（可再次 adopt / open）。"""
        if self.stack.get_entry(component) is not None:
            self.stack.pop(component)
            return
        if self.is_overlay_component(component):
            self._apply_visibility(component, False)
            component.request_layout()
            self.request_layout()
            self._refresh_interaction()

    def dispose(self, component: Component, *, terminal: bool = True) -> None:
        """销毁浮层：摘层 + 卸载 + 断开声明关系。

        ``terminal=True``（默认，面向用户句柄）：组件进入终态，再次 adopt 抛错；
        ``terminal=False`` 用于内部重新配置（换层 / 内联切换后复用同一实例）。
        """
        if self.stack.get_entry(component) is not None:
            self.stack.dispose(component, terminal=terminal)
            return
        if self.is_overlay_component(component):
            self._dispose_component(component, terminal=terminal)
            return
        if terminal:
            setattr(component, "_overlay_disposed", True)

    def dispose_owned_by(self, owner) -> int:
        """沿 ``logical_parent`` 级联销毁 owner 名下的浮层（含出栈保留实例）。"""
        if owner is None:
            return 0
        disposed = 0
        for child in list(owner.logical_children):
            if self.is_overlay_component(child):
                self.dispose(child)
                disposed += 1
        return disposed

    # ==================== 浮层宿主协议（条目账本回调） ====================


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
        """入栈：确保组件挂载在命名层中；返回 True（层子树由管理器拥有）。"""
        component = entry.component
        if not isinstance(component, Component):
            raise TypeError(f"overlay expects a Component, got {type(component).__name__}")

        layer = self.layer_for(component)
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
                declarer = entry.owner
            if declarer is None:
                # 根宿主采用归 Window（窗口级浮层）；嵌套宿主采用归宿主自身
                # （``Overlay.of`` 才能沿 logical_parent 找到作用域宿主）。
                root = self.get_root_window()
                if root is not None and getattr(root, "overlay_host", None) is self:
                    declarer = root
                elif self._is_mounted:
                    declarer = self
                else:
                    declarer = root

            if previous_parent is not None:
                # 普通内容组件被提升为浮层：从原父摘下（不卸载），改由层持有
                previous_parent.detach_child(component)

            # 声明关系在 mount 之前写入：on_mount 内的 context 读取与
            # 晚到 add_child 都能沿 logical_parent 找到声明处。
            # mount 期间的重入 adopt 由 _adopting 守卫（只更新元数据）。
            component._set_logical_parent(declarer)
            if not component._is_mounted:
                self._adopting.add(component)
                try:
                    # 先于层挂载：捕获调用方 context 作用域（Portal 的 Context 语义）
                    component.mount()
                finally:
                    self._adopting.discard(component)

            layer = self._ensure_layer(entry.layer_name)
            layer.attach(component, entry.placement)

        # 放置描述以条目为权威，层只在布局期读取（派生引用）
        layer.set_placement(component, entry.placement)
        # 层内顺序 = 栈序（同一层多个条目时按入栈顺序）
        self._reorder_within_layers()

        if show:
            self._apply_visibility(component, True)
        component.request_layout()
        self.request_layout()
        self._refresh_interaction()
        return True

    def _detach_overlay_entry(self, entry) -> None:
        """出栈：隐藏组件并保留层内实例（可再次入栈复用）。"""
        component = entry.component
        if not getattr(component, "_is_mounted", False):
            return
        self._apply_visibility(component, False)
        component.request_layout()
        self.request_layout()
        self._refresh_interaction()

    def _dispose_overlay_entry(self, entry, terminal: bool = True) -> None:
        self._dispose_component(entry.component, terminal=terminal)

    def _dispose_overlay_component(self, component: Component, terminal: bool = True) -> None:
        """销毁已出栈但仍保留在层内的组件（stack-only 浮层的兜底路径）。"""
        self._dispose_component(component, terminal=terminal)

    def _reorder_overlay_entries(self) -> None:
        # z 序 = 层顺序 + 层内子序；同层内按栈序重排（过渡期兼容 move_to_front）
        self._reorder_within_layers()
        self.request_repaint()
        self._refresh_interaction()

    def _reorder_within_layers(self) -> None:
        """按 ``stack.entries`` 顺序重排每个层内的活动条目。"""
        order = {entry.component: index for index, entry in enumerate(self.stack.entries)}
        for layer in self.layers:
            if len(layer._children) <= 1:
                continue
            indexed = list(enumerate(layer._children))
            indexed.sort(key=lambda pair: (order.get(pair[1], len(order) + pair[0]), pair[0]))
            layer._children[:] = [child for _index, child in indexed]

    def _clear_overlay_entries(self) -> None:
        for layer in list(self.layers):
            for component in list(layer._children):
                self._dispose_component(component)

    def _dispose_component(self, component: Component, terminal: bool = True) -> None:
        layer = self.layer_for(component)
        if layer is None:
            if terminal:
                setattr(component, "_overlay_disposed", True)
            return
        if getattr(component, "_is_mounted", False):
            component.unmount()
        layer.detach(component)
        # 销毁是声明关系的终点（O1.1）
        component._set_logical_parent(None)
        if terminal:
            setattr(component, "_overlay_disposed", True)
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
        for child in self._children:
            if not child.visible:
                continue
            child.paint(context)

    def _layer_blocks(self, layer: OverlayLayer) -> bool:
        """层是否拦截下层命中：以层内条目的 barrier 为准。

        条目在入栈时已按 ``layer_name`` 解析默认 barrier（如 modal=True、
        tooltip=False）；显式 ``barrier=`` 覆盖默认值。``layer.barrier`` 仅作为
        没有条目元数据时的兜底（正常路径不会出现）。
        """
        for child in layer._children:
            entry = self.stack.get_entry(child)
            if entry is None:
                if layer.barrier:
                    return True
                continue
            if entry.barrier:
                return True
        return False

    def layer_index(self, layer: OverlayLayer) -> int:
        """命名层的 z 序索引（自底向顶，0 = 最底层）；不在宿主时返回 -1。"""
        try:
            return self.layers.index(layer)
        except ValueError:
            return -1

    def containing_layer(self, component: Component) -> Optional[OverlayLayer]:
        """组件所在的命名层（沿宿主父链找最近的层；内容组件返回 None）。"""
        node: Optional[Component] = component
        while node is not None and node is not self:
            parent = getattr(node, "parent", None)
            if isinstance(parent, OverlayLayer):
                return parent
            node = parent
        return None

    def _entry_root_in_layer(self, component: Component, layer: OverlayLayer) -> Optional[Component]:
        """组件在其层内的**直接子节点**（浮层条目根）；不在该层时 None。"""
        node: Optional[Component] = component
        while node is not None:
            if getattr(node, "parent", None) is layer:
                return node
            node = getattr(node, "parent", None)
        return None

    def is_blocked_by_opaque(self, component: Component) -> bool:
        """组件是否被上方的 barrier 层/条目遮挡（O1.4 z 序语义）。

        - 内容组件：看所有可见 barrier 层；
        - 浮层组件（含浮层子树内的组件）：看其所在层**上方**的可见 barrier 层，
          以及同层内排在其后（更靠上）的 barrier 条目。
        """
        layer = self.containing_layer(component)
        start = -1 if layer is None else self.layer_index(layer)
        for index, above in enumerate(self.layers):
            if index <= start:
                continue
            if not above.visible:
                continue
            if self._layer_blocks(above):
                return True

        if layer is not None:
            entry_root = self._entry_root_in_layer(component, layer)
            if entry_root is not None and entry_root in layer._children:
                siblings = layer._children
                position = siblings.index(entry_root)
                for sibling in siblings[position + 1 :]:
                    if not sibling.visible:
                        continue
                    entry = self.stack.get_entry(sibling)
                    if entry is not None and entry.barrier:
                        return True
        return False

    def focus_order(self, components: Iterable[Component]) -> List[Component]:
        """按「内容逻辑树 → 浮层 z 序」给出可聚焦顺序（O1.4）。

        - 内容组件在前（深度优先，沿逻辑/宿主树）、浮层组件按层序与层内子序；
        - 被 barrier 遮挡的组件不参与（焦点不下沉）；
        - 存在可见的 ``focus_trap`` barrier 层时，焦点限制在该层及其上方
          （modal 内 Tab 不逃逸）。
        """
        candidates = set(components)

        # 1) 建立 DFS 顺序键：内容 (0, path...)，浮层 (1, layer_index, path...)
        order: Dict[Component, Tuple[int, ...]] = {}

        def walk(node: Component, prefix: Tuple[int, ...], group: int, layer_index: int) -> None:
            key: Tuple[int, ...] = (group,) if group == 0 else (group, layer_index)
            key = key + prefix
            if node in candidates:
                order[node] = key
            for index, child in enumerate(node.all_children):
                walk(child, prefix + (index,), group, layer_index)

        walk(self._base_layer, (), 0, 0)
        for layer_index, layer in enumerate(self.layers):
            for index, child in enumerate(layer._children):
                walk(child, (index,), 1, layer_index)

        # 2) 焦点陷阱：最上层可见且 barrier 的 trap 层限制范围
        trap_index: Optional[int] = None
        for index, layer in enumerate(self.layers):
            if layer.visible and layer.focus_trap and self._layer_blocks(layer):
                trap_index = index
        if trap_index is not None:
            order = {
                component: key
                for component, key in order.items()
                if key[0] == 1 and key[1] >= trap_index
            }

        # 3) 过滤被遮挡组件，按 z 序 + 树序排序
        return sorted(
            (component for component in order if not self.is_blocked_by_opaque(component)),
            key=lambda component: order[component],
        )

    def find_component_at(
        self, x: float, y: float, fallback: Optional[Component] = None
    ) -> Optional[Component]:
        # 自顶向下：层顺序（子序的反向）→ 层内子组件（反向）
        for layer in reversed(self.layers):
            if not layer.visible:
                continue
            result = layer.find_component_at(x - layer.offset_x, y - layer.offset_y)
            if result is not None:
                return result
            if self._layer_blocks(layer):
                return None

        base_result: Optional[Component] = self._base_layer.find_component_at(x, y)
        if base_result is not None:
            return base_result
        return fallback

    def handle_overlay_outside_press(self, x: float, y: float) -> bool:
        """处理浮层面板外的 MOUSE_DOWN（点击外部关闭）。

        自顶向下遍历可见层与层内条目：

        - 命中面板矩形 → 返回 False（事件按正常路径路由到面板）；
        - 条目/层是 barrier → 返回 False（遮罩拦截，不触发关闭）；
        - 条目声明 ``dismiss_on_outside_click`` → 调用组件的
          ``_on_overlay_outside_press(x, y)``（缺省回退到 ``hide()``）并消费事件；
        - 其余条目继续向下检查。

        返回 True 表示事件已被消费（调用方不应再路由/合成 CLICK）。
        """
        for layer in reversed(self.layers):
            if not layer.visible:
                continue
            for component in reversed(layer._children):
                if not component.visible:
                    continue
                entry = self.stack.get_entry(component)
                local_x = x - component.offset_x
                local_y = y - component.offset_y
                if component.contains_point(local_x, local_y):
                    return False
                if entry is not None and entry.barrier:
                    return False
                if entry is None or not entry.dismiss_on_outside_click:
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
            if self._layer_blocks(layer):
                return False
        return False

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False

    # ==================== 生命周期 ====================

    def on_unmount(self):
        # 内容与层子树已由 unmount 递归卸载；这里只清理层元数据，避免残留引用
        for layer in self.layers:
            for component in list(layer._children):
                component._set_logical_parent(None)
            layer.detach()
            if layer in self._children:
                self._children.remove(layer)
        self._layer_by_name.clear()
        self._configured_layers.clear()
        self.stack.clear()
        super().on_unmount()


__all__ = [
    "BaseLayer",
    "DEFAULT_LAYERS",
    "LAYER_BAND_ORDER",
    "LAYER_BARRIER_DEFAULTS",
    "OverlayHost",
    "OverlayLayer",
]
