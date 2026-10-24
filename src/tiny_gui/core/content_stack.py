"""
窗口浮层栈（Z 轴管理器）- 浮层顺序与交互拦截的唯一权威

模型（OverlayHost / C 方案）：
- **浮层是窗口组件树中的真实组件**：每个浮层条目由宿主（``OverlayManager``）
  放入独立视觉层（``OverlayLayer``）并挂载，参与布局、挂载/卸载、resize
  通知与事件注册，不再存在“栈外组件”。
- **ContentStack 只保存浮层元数据**：哪些组件是浮层、浮层之间的顺序、是否
  拦截下层交互（barrier）。内容区归 ``BaseLayer`` 组件树管理，本类不保存
  内容条目，也不做镜像。
- **顺序即层级**：列表顺序从底到顶，同时就是视觉层 z 序；``push`` 追加到栈顶。
- **出栈 ≠ 销毁**：``pop`` 只把浮层移出层级（宿主负责隐藏，实例与层保留可复用；
  层表面由渲染器回收，再次入栈时重建）；销毁走 ``dispose``（卸载层子树并移除），
  由宿主/组件所有者显式调用。窗口销毁时由组件树统一卸载。
- **生命周期所有权（owner）**：每个条目记录声明者（owner）。浮层被宿主移入独立
  视觉层后，渲染父组件与生命周期父组件分离：owner 卸载（``dispose_owned_by``）时
  级联销毁其名下浮层（含已出栈但仍保留层的隐藏条目）。未声明 owner 的浮层不参与
  级联，只能显式 dispose；窗口级浮层以 Window 为 owner。

与 Flutter 的对应关系：
- ``ContentEntry`` ≈ Flutter 的 ``OverlayEntry``（component + barrier）
- ``ContentStack`` ≈ Flutter ``Overlay`` 的 entry 列表；真正作为“宿主”参与
  布局与命中的是 ``OverlayManager``（每个条目一个 ``OverlayLayer``）
- barrier ≈ Flutter ``OverlayEntry.opaque`` 的“覆盖全窗”语义，但本框架把
  它作为交互拦截开关

线程模型：
    Not thread-safe, main-thread only. 本类全程无锁，假设只在主线程访问。
    后台线程若需操作浮层，应通过 EventLoop.post_event 将操作投递到主线程执行。
"""

from typing import Any, Dict, List, Optional, Set

# 用于区分「从未登记 owner」与「owner 被显式清空」的哨兵
_NO_OWNER = object()


class ContentEntry:
    """
    浮层条目 - 描述一个窗口浮层组件及其交互行为

    对应 Flutter 的 OverlayEntry。条目只是元数据，组件本身在窗口组件树中：
    由 ``ContentStack.push`` 交给宿主挂载，或由组件自身在挂载时注册
    （``_OverlayComponentBase``）。

    Attributes:
        component: 浮层组件
        barrier: 是否拦截下层交互（True = 不透明遮罩；不再是“内容区”标志）
        layer_name: 语义层级名称（映射到默认 barrier 值）
        added: 组件是否由本栈交给宿主挂载（宿主拥有的 stack-only 浮层）
        owner: 生命周期所有者（声明该浮层的组件；None = 不参与级联销毁）
        placement: 锚定放置描述（UI 层对象，core 只透传不解析；None = 非锚定）
        dismiss_on_outside_click: 点击面板外时是否由宿主调用组件钩子关闭

    浮层被宿主移入独立 ``OverlayLayer`` 后，``component.parent`` 不再指向声明者，
    因此「谁卸载时该销毁这个浮层」必须由 ``owner`` 单独记录（对齐 React Portal /
    Flutter OverlayPortal 的 owner 语义）。
    """

    # 语义层级名称到默认 barrier 的映射（不再包含 base：内容区属于组件树）
    LAYER_OPAQUE_DEFAULTS: Dict[str, bool] = {
        "dropdown": False,
        "sticky": False,
        "fixed": False,
        "modal": True,
        "popover": False,
        "tooltip": False,
        "notification": False,
        "loading": True,
        "message": False,
        "fullscreen": True,
    }

    def __init__(
        self,
        component,
        opaque: Optional[bool] = None,
        layer_name: Optional[str] = None,
        barrier: Optional[bool] = None,
        owner=None,
        placement=None,
        dismiss_on_outside_click: bool = False,
    ):
        """
        Args:
            component: 浮层组件（通常是窗口组件树中的组件）
            opaque: 兼容旧参数，语义等同 barrier（True = 拦截下层交互）
            layer_name: 语义层级名称（modal / tooltip / popover 等）
            barrier: 是否拦截下层交互（None 时根据 layer_name 推断，无层级则 False）
            owner: 生命周期所有者（声明组件；None = 不参与 owner 级联销毁）
            placement: 锚定放置描述（UI 层 ``OverlayPlacement``；core 不解析）
            dismiss_on_outside_click: 点击面板外是否触发组件的关闭钩子
        """
        if layer_name == "base":
            raise ValueError(
                "layer_name='base' is not supported: window content lives in the component tree, "
                "not in the content stack"
            )

        if opaque is not None and barrier is not None and opaque != barrier:
            raise ValueError("opaque and barrier are aliases; pass only one of them")

        self.component = component
        self.layer_name = layer_name
        self.added: bool = False
        self.owner = owner
        self.placement = placement
        self.dismiss_on_outside_click = bool(dismiss_on_outside_click)

        resolved = barrier if barrier is not None else opaque
        if resolved is None:
            if layer_name is not None:
                if layer_name not in self.LAYER_OPAQUE_DEFAULTS:
                    raise ValueError(
                        f"Unknown layer_name '{layer_name}', "
                        f"expected one of: {', '.join(self.LAYER_OPAQUE_DEFAULTS.keys())}"
                    )
                resolved = self.LAYER_OPAQUE_DEFAULTS[layer_name]
            else:
                resolved = False

        self.barrier = bool(resolved)
        self._stack: Optional["ContentStack"] = None

    @property
    def opaque(self) -> bool:
        """兼容别名：是否拦截下层交互（等同 barrier）"""
        return self.barrier

    @opaque.setter
    def opaque(self, value: bool):
        self.barrier = bool(value)

    @property
    def mounted(self) -> bool:
        """是否已注册到 ContentStack"""
        return self._stack is not None

    def remove(self):
        """从 ContentStack 中移除自身（不销毁组件）"""
        if self._stack is not None:
            self._stack.remove(self)
        else:
            raise RuntimeError(f"ContentEntry({self.component}) is not mounted, cannot remove")

    def __repr__(self):
        comp_name = type(self.component).__name__ if self.component else "None"
        return (
            f"ContentEntry(component={comp_name}, barrier={self.barrier}, "
            f"layer_name={self.layer_name!r})"
        )


class ContentStack:
    """
    窗口浮层栈 - 管理浮层的顺序与交互拦截

    对应 Flutter 的 Overlay（entry 列表部分）。**它不再是窗口全部内容的
    Z 轴管理器**：内容区由 ``Window._children`` 组件树负责；浮层也是树中的
    组件，由宿主（Window）布局、挂载、卸载。本类只维护：

    - 浮层顺序（绘制顺序、命中顺序）
    - 每个浮层的 barrier 配置
    - 宿主挂载/卸载/隐藏的协调（通过 host 回调）

    宿主协议（可选，由 OverlayManager 实现）：
        _attach_overlay_entry(entry, show: bool) -> bool
            确保条目组件已挂载在独立视觉层中；返回 True 表示层子树由宿主拥有
            （出栈隐藏保留、dispose 卸载）。``show`` 为 True 时同时确保可见。
        _detach_overlay_entry(entry) -> None
            浮层出栈：隐藏组件并保留层与实例（层表面由渲染器回收）。
        _dispose_overlay_entry(entry) -> None
            浮层销毁：卸载层子树并从宿主移除。
        _dispose_overlay_component(component) -> None
            销毁已出栈但仍保留层的组件（host_added 兜底路径）。
        _reorder_overlay_entries() -> None
            栈序变化后的重绘通知。
        _clear_overlay_entries() -> None
            清空前的层清理（卸载/移除全部条目层）。
    """

    def __init__(self, host=None):
        self._entries: List[ContentEntry] = []
        self._version: int = 0
        self._host = host
        # 由本栈交给宿主挂载的组件（stack-only 浮层）：出栈后仍保留在层中
        # （隐藏），再次 push 时复用；dispose 时移除。
        self._host_added: Set[Any] = set()
        # 组件 → 生命周期所有者。覆盖栈内条目与已出栈但仍保留层的隐藏条目：
        # 出栈后条目被移除，仅靠 entries 无法回答"owner 卸载时该销毁谁"。
        self._owners: Dict[Any, Any] = {}
        # 正在宿主挂载中的组件：mount() → on_mount 自注册会重入 push，
        # 此时保留外层条目，避免条目被替换成 added=False 的副本。
        self._attaching: Set[Any] = set()

    def _bump_version(self):
        self._version += 1

    @property
    def version(self) -> int:
        """当前结构版本号（任何插入/移除/重排都会让它变化）"""
        return self._version

    @property
    def host(self):
        """宿主（通常为 Window；独立测试时为 None）"""
        return self._host

    @property
    def host_added(self) -> Set[Any]:
        """由本栈挂载的 stack-only 浮层组件集合（只读视图的副本）"""
        return set(self._host_added)

    # ==================== 宿主协调 ====================

    def _attach(self, entry: ContentEntry, show: bool) -> None:
        if self._host is None:
            return
        component = entry.component
        self._attaching.add(component)
        try:
            added = bool(self._host._attach_overlay_entry(entry, show))
        finally:
            self._attaching.discard(component)
        entry.added = added
        if added:
            self._host_added.add(component)

    def _detach(self, entry: ContentEntry) -> None:
        if self._host is None:
            return
        self._host._detach_overlay_entry(entry)

    def _dispose(self, entry: ContentEntry) -> None:
        if self._host is None:
            return
        self._host._dispose_overlay_entry(entry)
        if entry.added:
            self._host_added.discard(entry.component)

    def _notify_reorder(self) -> None:
        if self._host is not None:
            self._host._reorder_overlay_entries()

    # ==================== 条目管理 ====================

    def insert(self, entry: ContentEntry, index: Optional[int] = None, *, show: bool = True):
        """
        插入浮层条目（宿主会确保组件已挂载到独立层；默认追加到栈顶）

        Args:
            entry: 要插入的 ContentEntry
            index: 插入位置（None = 栈顶；越界自动钳制）
            show: 入栈后是否确保组件可见（False 用于组件自注册，避免强制显示）
        """
        if entry._stack is not None and entry._stack is not self:
            raise RuntimeError("ContentEntry is already mounted to another stack")

        # 已在本栈中：先摘除旧条目再重新插入（避免重复）
        was_present = entry._stack is self
        old_index = self._entries.index(entry) if was_present else None
        if was_present:
            self._entries.remove(entry)

        if index is None:
            index = len(self._entries)
        index = max(0, min(index, len(self._entries)))
        self._entries.insert(index, entry)
        entry._stack = self

        # 所有权登记：显式 owner 覆盖旧值；owner=None 的重复入栈保留既有归属
        # （浮层被宿主重排/重新显示时不应丢失"谁卸载时销毁我"的信息）。
        previous_owner = self._owners.get(entry.component, _NO_OWNER)
        if entry.owner is not None:
            self._owners[entry.component] = entry.owner
        elif previous_owner is not _NO_OWNER:
            entry.owner = previous_owner

        self._bump_version()
        try:
            self._attach(entry, show)
        except Exception:
            # 宿主挂载失败：回滚条目元数据，避免"栈里有条目、树里没有层"的幽灵状态
            self._entries.remove(entry)
            entry._stack = None
            if previous_owner is _NO_OWNER:
                self._owners.pop(entry.component, None)
            else:
                self._owners[entry.component] = previous_owner
                entry.owner = previous_owner
            if was_present and old_index is not None:
                self._entries.insert(old_index, entry)
                entry._stack = self
            self._bump_version()
            if not was_present and self._host is not None:
                # 宿主可能已创建部分层结构；销毁新条目的残留层（无层时为 no-op）
                self._host._dispose_overlay_component(entry.component)
                self._host_added.discard(entry.component)
            raise

    def insert_above(self, entry: ContentEntry, below_entry: ContentEntry):
        """将 entry 插入到 below_entry 的上方"""
        idx = self._entries.index(below_entry)
        self.insert(entry, index=idx + 1)

    def insert_below(self, entry: ContentEntry, above_entry: ContentEntry):
        """将 entry 插入到 above_entry 的下方"""
        idx = self._entries.index(above_entry)
        self.insert(entry, index=idx)

    def remove(self, entry: ContentEntry):
        """
        移除浮层条目（宿主拥有的组件会被隐藏，不销毁）

        Args:
            entry: 要移除的 ContentEntry
        """
        if entry not in self._entries:
            raise RuntimeError(f"ContentEntry({entry}) not found in this stack")
        self._entries.remove(entry)
        entry._stack = None
        self._bump_version()
        self._detach(entry)

    def dispose(self, component):
        """
        销毁浮层：出栈并卸载宿主拥有的层子树

        已出栈但仍保留层的组件（host_added）同样销毁。
        """
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            entry._stack = None
            self._bump_version()
            self._owners.pop(component, None)
            self._dispose(entry)
        elif component in self._host_added and self._host is not None:
            self._owners.pop(component, None)
            self._host._dispose_overlay_component(component)
            self._host_added.discard(component)
            self._bump_version()

    def dispose_owned_by(self, owner) -> int:
        """销毁 owner 名下的全部浮层（含出栈保留的隐藏层），返回销毁数量。

        组件树卸载（页面/容器/路由切换）时由 ``Component.unmount`` 调用：
        浮层被宿主移入独立视觉层后已脱离 owner 的 ``_children``，必须靠所有权
        关系级联销毁，否则会成为"可见但无人管理"的泄漏层。

        幂等：owner 名下无浮层时返回 0；嵌套浮层由各自的 unmount 递归处理。
        """
        if owner is None:
            return 0
        components = [comp for comp, comp_owner in self._owners.items() if comp_owner is owner]
        disposed = 0
        for component in components:
            if self.get_entry(component) is not None or component in self._host_added:
                self.dispose(component)
                disposed += 1
        return disposed

    def owner_of(self, component):
        """返回组件的生命周期所有者（未登记时 None）"""
        return self._owners.get(component)

    def remove_component(self, component):
        """通过组件对象移除浮层条目（不销毁组件）"""
        for entry in self._entries:
            if entry.component is component:
                self.remove(entry)
                return
        raise RuntimeError(f"Component {component} not found in content stack")

    def get_entry(self, component) -> Optional[ContentEntry]:
        """获取组件对应的 ContentEntry"""
        for entry in self._entries:
            if entry.component is component:
                return entry
        return None

    def get_render_list(self) -> List:
        """
        获取按渲染顺序排列的浮层组件列表（从底到顶）

        Returns:
            浮层组件列表，顺序为渲染顺序
        """
        return [entry.component for entry in self._entries]

    # ==================== 命中测试 ====================

    def hit_test(self, x: float, y: float, component_hit_test_fn) -> Optional[Any]:
        """
        从顶层到底层进行浮层命中测试，遇到 barrier 条目停止穿透

        Args:
            x: 窗口 X 坐标
            y: 窗口 Y 坐标
            component_hit_test_fn: 组件命中测试函数 (component, x, y) -> bool

        Returns:
            命中的组件，或 None
        """
        for entry in reversed(self._entries):
            comp = entry.component
            if not getattr(comp, "visible", True):
                continue

            if component_hit_test_fn(comp, x, y):
                return comp

            if entry.barrier:
                return None

        return None

    def find_component_at(self, x: float, y: float, component_find_fn) -> Optional[Any]:
        """
        从顶层到底层查找包含坐标的浮层组件，遇到 barrier 条目停止穿透

        Args:
            x: 窗口 X 坐标
            y: 窗口 Y 坐标
            component_find_fn: 组件查找函数 (component, x, y) -> component or None

        Returns:
            找到的组件，或 None
        """
        for entry in reversed(self._entries):
            comp = entry.component
            if not getattr(comp, "visible", True):
                continue

            result = component_find_fn(comp, x, y)
            if result is not None:
                return result

            if entry.barrier:
                return None

        return None

    def is_blocked_by_opaque(self, component) -> bool:
        """
        检查组件是否被上层的 barrier 浮层遮挡

        用于焦点管理：如果组件被 barrier 浮层遮挡，不应获得焦点。
        不在浮层栈中的组件（内容区组件）只要存在可见 barrier 浮层即视为遮挡。

        Args:
            component: 要检查的组件

        Returns:
            True = 被遮挡，不应获得焦点/事件
        """
        entry = self.get_entry(component)
        if entry is None:
            # 浮层子树内的组件（如 Modal 的按钮）沿父链找最近的浮层条目：
            # 它属于该浮层，不应被浮层自身的 barrier 挡住。
            node = getattr(component, "parent", None)
            while node is not None:
                entry = self.get_entry(node)
                if entry is not None:
                    break
                node = getattr(node, "parent", None)

        if entry is None:
            return any(
                e.barrier and getattr(e.component, "visible", True) for e in self._entries
            )

        idx = self._entries.index(entry)
        for i in range(idx + 1, len(self._entries)):
            if self._entries[i].barrier and getattr(self._entries[i].component, "visible", True):
                return True

        return False

    # ==================== 重排 ====================

    def move_to_front(self, component):
        """将浮层移到栈顶"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.append(entry)
            self._bump_version()
            self._notify_reorder()

    def move_to_back(self, component):
        """将浮层移到栈底"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.insert(0, entry)
            self._bump_version()
            self._notify_reorder()

    def reorder(self, component, new_index: int):
        """将浮层移到指定位置（越界自动钳制）"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            index = max(0, min(new_index, len(self._entries)))
            self._entries.insert(index, entry)
            self._bump_version()
            self._notify_reorder()

    # ==================== 便捷 API ====================

    def push(
        self,
        component,
        *,
        layer_name: Optional[str] = None,
        opaque: Optional[bool] = None,
        barrier: Optional[bool] = None,
        index: Optional[int] = None,
        show: bool = True,
        owner=None,
        placement=None,
        dismiss_on_outside_click: Optional[bool] = None,
    ):
        """
        将组件推入浮层栈顶（宿主会确保组件已挂载到独立层）

        如果组件已在栈中，先移除旧条目再插入新条目（重排到 index/栈顶）。

        Args:
            component: 浮层组件
            layer_name: 语义层级名称（modal / tooltip / popover 等）
            opaque: barrier 的兼容别名
            barrier: 是否拦截下层交互（None 时根据 layer_name 推断）
            index: 插入位置（None 追加到栈顶）
            show: 是否确保组件可见（组件自注册传 False，避免强制显示）
            owner: 生命周期所有者（None = 保留既有归属；从未登记则不参与级联销毁）
            placement: 锚定放置描述（UI 层对象；None = 非锚定 / 保留既有）
            dismiss_on_outside_click: 点击面板外是否关闭（None = 保留既有 / 默认 False）
        """
        old_entry = self.get_entry(component)
        if component in self._attaching:
            # mount() 期间 on_mount 的自注册重入：保留外层条目，仅同步语义配置
            if old_entry is not None:
                if owner is not None:
                    old_entry.owner = owner
                    self._owners[component] = owner
                if layer_name is not None:
                    # 借 ContentEntry 校验层级名；未显式传 barrier 时随层级重算默认值
                    ContentEntry(component=component, layer_name=layer_name)
                    old_entry.layer_name = layer_name
                    if barrier is None and opaque is None:
                        old_entry.barrier = ContentEntry.LAYER_OPAQUE_DEFAULTS[layer_name]
                if barrier is not None or opaque is not None:
                    old_entry.barrier = bool(barrier if barrier is not None else opaque)
                if placement is not None:
                    old_entry.placement = placement
                if dismiss_on_outside_click is not None:
                    old_entry.dismiss_on_outside_click = bool(dismiss_on_outside_click)
                if index is not None:
                    self._entries.remove(old_entry)
                    new_index = max(0, min(index, len(self._entries)))
                    self._entries.insert(new_index, old_entry)
                    self._bump_version()
                    self._notify_reorder()
            return
        if old_entry is not None:
            self._entries.remove(old_entry)
            old_entry._stack = None

        entry = ContentEntry(
            component=component,
            opaque=opaque,
            layer_name=layer_name,
            barrier=barrier,
            owner=owner,
            placement=placement,
            dismiss_on_outside_click=bool(dismiss_on_outside_click),
        )
        self.insert(entry, index=index, show=show)

    def pop(self, component):
        """
        从栈中移除组件（不销毁，宿主拥有的组件会被隐藏以保留实例）

        不存在时不报错。
        """
        entry = self.get_entry(component)
        if entry is not None:
            self.remove(entry)

    def contains(self, component) -> bool:
        """检查组件是否在浮层栈中（已出栈但仍由宿主保留的组件返回 False）"""
        return self.get_entry(component) is not None

    def clear(self):
        """清空所有浮层条目（宿主拥有的层子树会被卸载；窗口销毁时幂等）

        包含已出栈但由宿主保留的隐藏层：清空是"全部浮层条目销毁"语义，
        不能只处理当前在栈条目，否则保留层会随窗口清空泄漏为孤儿层。
        """
        if self._host is not None:
            self._host._clear_overlay_entries()
        for entry in self._entries:
            entry._stack = None
        self._entries.clear()
        self._host_added.clear()
        self._owners.clear()
        self._bump_version()

    @property
    def entry_count(self) -> int:
        """浮层条目数量"""
        return len(self._entries)

    @property
    def entries(self) -> List[ContentEntry]:
        """获取所有浮层条目（只读副本；顺序为渲染顺序）"""
        return self._entries.copy()

    @property
    def overlay_entries(self) -> List[ContentEntry]:
        """浮层条目（与 entries 相同，语义别名）"""
        return self._entries.copy()

    @property
    def content_entries(self) -> List[ContentEntry]:
        """已废弃：内容区不再由 ContentStack 管理，恒为空列表"""
        return []

    def __repr__(self):
        entries_str = ", ".join(repr(e) for e in self._entries)
        return f"ContentStack([{entries_str}])"
