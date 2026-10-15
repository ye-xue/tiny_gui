"""
窗口内容栈（Z 轴管理器）- 窗口全部内容的唯一顺序权威

核心思想：
- 窗口的全部内容都注册为栈内条目（entry）：基础内容（app root、Drawer 等）
  进入内容区（base 分区），浮层（Modal、Tooltip、Popover、Dropdown 等）进入
  浮层区（overlay 分区）
- 栈顺序决定渲染层级与命中顺序：内容区恒在浮层区之下，区内按插入顺序
- opaque 标志控制事件穿透：opaque=True 的 entry 阻止事件到达下层

分区规则（不变量）：
1. 内容区条目（``layer_name="base"``，``entry.is_content`` 为 True）恒位于
   浮层区条目之下；所有插入/重排 API 会按条目所属分区归一化位置
2. 内容区条目恒为非 opaque（内容区是可被穿透命中的最底层）
3. 渲染分区由 Window 派生：内容区 → BASE_LAYER；浮层条目 → 各自独立视觉组

与 Flutter Overlay 的对应关系：
- ContentEntry ≈ Flutter 的 OverlayEntry（component + opaque + maintainState）
- ContentStack ≈ Flutter 的 Overlay（管理 entry 列表），但额外承担窗口基础
  内容的注册（Flutter 中基础内容由 Navigator 压入 Overlay 栈底）

命名说明：类名/属性自「OverlayStack / overlay_stack」全面更名为
「ContentStack / content_stack」——它管理的是窗口**全部**内容，浮层只是其中
的浮层区；`_overlay_layer_name` / `_OverlayComponentBase` 等浮层组件侧的命名
保持不变（它们确实只描述浮层）。
"""

from typing import Any, Dict, List, Optional


class ContentEntry:
    """
    内容栈条目 - 描述一个窗口内容组件（内容区或浮层区）及其行为

    对应 Flutter 的 OverlayEntry。内容区条目由 ``ContentStack.add_content``
    创建（``layer_name="base"``）；浮层条目由 ``ContentStack.push`` 创建。

    Attributes:
        component: 条目组件
        opaque: 是否不透明（True = 阻止事件穿透到下层；内容区恒为 False）
        layer_name: 语义层级名称（映射到默认 opaque 值；"base" = 内容区）
    """

    # 语义层级名称到默认 opaque 的映射
    LAYER_OPAQUE_DEFAULTS: Dict[str, bool] = {
        # "base" = 窗口内容区（恒在浮层区之下，非 opaque）
        "base": False,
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
    ):
        """
        Args:
            component: 条目组件（窗口内容或浮层）
            opaque: 是否不透明（None 时根据 layer_name 推断，无 layer_name 则 False）
            layer_name: 语义层级名称
        """
        self.component = component
        self.layer_name = layer_name

        # 推断 opaque 默认值
        if layer_name == "base":
            # 内容区条目恒为非 opaque（内容区是可被穿透命中的最底层）
            self.opaque = False
        elif opaque is not None:
            self.opaque = opaque
        elif layer_name is not None:
            if layer_name not in self.LAYER_OPAQUE_DEFAULTS:
                raise ValueError(
                    f"Unknown layer_name '{layer_name}', "
                    f"expected one of: {', '.join(self.LAYER_OPAQUE_DEFAULTS.keys())}"
                )
            self.opaque = self.LAYER_OPAQUE_DEFAULTS[layer_name]
        else:
            self.opaque = False

        self._stack: Optional["ContentStack"] = None

    @property
    def is_content(self) -> bool:
        """是否属于内容区（base 分区；内容区条目恒在浮层区之下）"""
        return self.layer_name == "base"

    @property
    def mounted(self) -> bool:
        """是否已挂载到 ContentStack"""
        return self._stack is not None

    def remove(self):
        """从 ContentStack 中移除自身"""
        if self._stack is not None:
            self._stack.remove(self)
        else:
            raise RuntimeError(f"ContentEntry({self.component}) is not mounted, cannot remove")

    def __repr__(self):
        comp_name = type(self.component).__name__ if self.component else "None"
        return (
            f"ContentEntry(component={comp_name}, opaque={self.opaque}, "
            f"layer_name={self.layer_name!r})"
        )


class ContentStack:
    """
    窗口内容栈 - 管理窗口全部内容（内容区 + 浮层区）的渲染顺序和事件穿透

    对应 Flutter 的 Overlay，维护一个 ContentEntry 列表。
    列表顺序即为渲染顺序与命中顺序（先渲染/先命中的在最下面）。

    窗口内容模型：
    - 内容区（base）：窗口基础内容（app root、Drawer 等），
      由 ``Window.add_child`` 经 ``add_content`` 注册，恒位于浮层区之下；
      挂载时序由组件树统一管理（不入栈即挂载）
    - 浮层区（overlay）：Modal、Tooltip、Popover、Dropdown 等浮层，
      由 ``push`` / ``insert`` 注册（入栈即挂载）

    核心规则：
    1. 渲染顺序 = 列表顺序（内容区在最底，浮层区在上；区内按插入顺序）
    2. 事件命中从顶层开始，遇到 opaque=True 的 entry 停止穿透
    3. 插入/重排 API 按条目所属分区归一化位置（内容区恒在浮层区之下）

    生命周期契约（重要）：
    - 入栈即挂载（浮层区）：insert / push 会对 entry.component 做幂等 ``mount()``。
      浮层组件不在 Window 的 ``_children`` 树中，不挂载则其内部组件的
      ``request_repaint``/``request_layout`` 会被 ``_is_mounted`` 守卫吞掉，
      导致窗口不重绘（如浮层内的 Input 光标闪烁/输入）。
      内容区条目例外（``attach=False``）：其组件在 Window 组件树中，
      挂载由 ``Window.add_child`` / ``Window.mount`` 负责。
    - 出栈不卸载：pop / remove 只把组件移出栈，不调用 ``unmount()``。
      浮层实例通常跨开关复用（Select 下拉、Menu 子菜单、Tooltip 等），
      而 ``unmount()`` 会终止响应式绑定（不可恢复），只能在组件销毁时调用。
      浮层内组件的定时器应由组件自身在隐藏时停止（如 Input 失焦停光标闪烁），
      窗口销毁时由 Window 统一卸载栈内组件。
    - 销毁权归宿主/树：出栈 ≠ 销毁。需要销毁时由宿主显式
      ``pop(); component.unmount()``；Window 树中的浮层（Modal 等）走
      ``Window.remove_child``（自动卸载），命令式浮层走
      ``schedule_overlay_destroy``。栈不提供 ``pop(unmount=...)`` 隐式卸载
      选项：``mount`` 幂等无害而 ``unmount`` 是终态破坏操作，且 Modal 等
      组件同时注册在栈与组件树中，卸载必须走树以避免状态不一致。

    线程安全：
        Not thread-safe, main-thread only. 本类全程无锁，假设只在主线程访问。
        后台线程若需操作浮层，应通过 EventLoop.post_event 将操作投递到主线程执行
        （run_in_background 的 on_complete/on_error 回调已走此路径）。
    """

    def __init__(self):
        self._entries: List[ContentEntry] = []
        # 版本号：每次结构变更时自增，供外部缓存失效检测使用
        self._version: int = 0

    def _bump_version(self):
        """结构变更后调用，使外部缓存的派生数据（如 render_list 集合）失效"""
        self._version += 1

    @staticmethod
    def _attach(component):
        """入栈挂载：幂等调用 component.mount()（无 mount 的组件跳过）。"""
        mount = getattr(component, "mount", None)
        if callable(mount):
            mount()

    @property
    def version(self) -> int:
        """当前结构版本号（任何插入/移除/重排都会让它变化）"""
        return self._version

    # ==================== 分区（内容区 / 浮层区） ====================

    def _content_count(self) -> int:
        """当前内容区条目数量（浮层区的起始索引）"""
        return sum(1 for e in self._entries if e.is_content)

    def _normalized_index(self, entry: ContentEntry, index: int) -> int:
        """按条目所属分区归一化插入位置（内容区恒在浮层区之下）"""
        if entry.is_content:
            return max(0, min(index, self._content_count()))
        return max(self._content_count(), min(index, len(self._entries)))

    @property
    def content_entries(self) -> List[ContentEntry]:
        """内容区条目（栈底，恒在浮层区之下），按插入顺序"""
        return [e for e in self._entries if e.is_content]

    @property
    def overlay_entries(self) -> List[ContentEntry]:
        """浮层区条目（内容区之上），按插入顺序"""
        return [e for e in self._entries if not e.is_content]

    def add_content(self, component, index: Optional[int] = None):
        """
        将组件加入窗口内容区（base 分区，恒在浮层区之下）

        不入栈即挂载（``attach=False``）：内容子组件的挂载时序由组件树
        （``Window.add_child`` / ``Window.mount``）统一管理，避免在窗口
        挂载前提前触发生命周期。

        Args:
            component: 内容组件（通常为 Window 子组件）
            index: 内容区插入位置（None 追加到内容区尾部；越界自动钳制）
        """
        old_entry = self.get_entry(component)
        if old_entry is not None:
            self.remove(old_entry)
        entry = ContentEntry(component=component, layer_name="base")
        self.insert(entry, index=index, attach=False)

    # ==================== 条目管理 ====================

    def insert(self, entry: ContentEntry, index: Optional[int] = None, *, attach: bool = True):
        """
        插入条目到栈中（浮层条目入栈即挂载，见类文档"生命周期契约"）

        Args:
            entry: 要插入的 ContentEntry
            index: 插入位置（None：内容区条目 → 内容区尾部；浮层条目 → 栈顶）。
                越区的 index 按条目所属分区归一化（内容区恒在浮层区之下）
            attach: 是否入栈即挂载（内容区条目由 Window 传 False——
                挂载时序由组件树统一管理）
        """
        if entry._stack is not None and entry._stack is not self:
            raise RuntimeError("ContentEntry is already mounted to another stack")

        # 如果已在本栈中，先移除再重新插入（避免重复）
        if entry._stack is self:
            self._entries.remove(entry)

        if index is None:
            index = self._content_count() if entry.is_content else len(self._entries)

        self._entries.insert(self._normalized_index(entry, index), entry)
        entry._stack = self
        self._bump_version()
        if attach:
            self._attach(entry.component)

    def insert_above(self, entry: ContentEntry, below_entry: ContentEntry):
        """将 entry 插入到 below_entry 的上方（按分区归一化；浮层条目入栈即挂载）"""
        idx = self._entries.index(below_entry)
        self.insert(entry, index=idx + 1)

    def insert_below(self, entry: ContentEntry, above_entry: ContentEntry):
        """将 entry 插入到 above_entry 的下方（按分区归一化；浮层条目入栈即挂载）"""
        idx = self._entries.index(above_entry)
        self.insert(entry, index=idx)

    def remove(self, entry: ContentEntry):
        """
        移除条目

        Args:
            entry: 要移除的 ContentEntry
        """
        if entry in self._entries:
            self._entries.remove(entry)
            entry._stack = None
            self._bump_version()
        else:
            raise RuntimeError(f"ContentEntry({entry}) not found in this stack")

    def remove_component(self, component):
        """
        通过组件对象移除条目

        Args:
            component: 要移除的组件
        """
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
        获取按渲染顺序排列的组件列表（从底到顶，含内容区与浮层区）

        Returns:
            组件列表，顺序为渲染顺序
        """
        return [entry.component for entry in self._entries]

    # ==================== 命中测试 ====================

    def hit_test(self, x: float, y: float, component_hit_test_fn) -> Optional[Any]:
        """
        从顶层到底层进行事件命中测试，遇到 opaque entry 停止穿透

        Args:
            x: 窗口 X 坐标
            y: 窗口 Y 坐标
            component_hit_test_fn: 组件命中测试函数 (component, x, y) -> bool

        Returns:
            命中的组件，或 None
        """
        # 从顶层到底层遍历
        for entry in reversed(self._entries):
            comp = entry.component
            if not getattr(comp, "visible", True):
                continue

            # 检查组件是否命中
            if component_hit_test_fn(comp, x, y):
                return comp

            # opaque entry 未命中时，阻止继续穿透
            if entry.opaque:
                return None

        return None

    def find_component_at(self, x: float, y: float, component_find_fn) -> Optional[Any]:
        """
        从顶层到底层查找包含坐标的组件，遇到 opaque entry 停止穿透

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

            # opaque entry 未命中时，阻止继续穿透到下层
            if entry.opaque:
                return None

        return None

    def is_blocked_by_opaque(self, component) -> bool:
        """
        检查组件是否被上层的 opaque entry 遮挡

        用于焦点管理：如果组件被 opaque entry 遮挡，不应获得焦点。

        Args:
            component: 要检查的组件

        Returns:
            True = 被遮挡，不应获得焦点/事件
        """
        entry = self.get_entry(component)
        if entry is None:
            # 不在栈中的组件（尚未注册/异常路径），检查是否有可见 opaque 条目存在
            return any(e.opaque and getattr(e.component, "visible", True) for e in self._entries)

        # 检查该 entry 之上是否有 opaque entry
        idx = self._entries.index(entry)
        for i in range(idx + 1, len(self._entries)):
            if self._entries[i].opaque and getattr(self._entries[i].component, "visible", True):
                return True

        return False

    # ==================== 重排 ====================

    def move_to_front(self, component):
        """将组件移到所属分区的顶部（内容区 → 内容区最上；浮层区 → 栈顶）"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            idx = self._content_count() if entry.is_content else len(self._entries)
            self._entries.insert(idx, entry)
            self._bump_version()

    def move_to_back(self, component):
        """将组件移到所属分区的底部（内容区 → 内容区最下；浮层区 → 浮层区最底）"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            idx = 0 if entry.is_content else self._content_count()
            self._entries.insert(idx, entry)
            self._bump_version()

    def reorder(self, component, new_index: int):
        """将组件移到指定位置（按条目所属分区归一化，内容区恒在浮层区之下）"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.insert(self._normalized_index(entry, new_index), entry)
            self._bump_version()

    # ==================== 浮层区便捷 API ====================

    def push(
        self,
        component,
        *,
        layer_name: Optional[str] = None,
        opaque: Optional[bool] = None,
        index: Optional[int] = None,
    ):
        """
        将组件推入浮层区（便捷方法，入栈即挂载）

        如果组件已在栈中，先移除旧 entry 再插入新 entry。
        （若该组件此前已被注册为内容区条目——如先 add_child 后自注册的浮层
        组件——旧条目会被替换，组件从内容区移入浮层区。）

        Args:
            component: 浮层组件
            layer_name: 语义层级名称（modal / tooltip / popover 等；"base" 表示内容区）
            opaque: 是否不透明（None 时根据 layer_name 推断）
            index: 插入位置（None 追加到栈顶；越区自动归一化）
        """
        old_entry = self.get_entry(component)
        if old_entry is not None:
            self.remove(old_entry)

        entry = ContentEntry(
            component=component,
            opaque=opaque,
            layer_name=layer_name,
        )
        self.insert(entry, index=index)

    def pop(self, component):
        """
        从栈中移除组件（便捷方法，不存在时不报错）

        只出栈不卸载（见类文档"生命周期契约"）：浮层实例通常跨开关复用。
        """
        entry = self.get_entry(component)
        if entry is not None:
            self.remove(entry)

    def contains(self, component) -> bool:
        """检查组件是否在栈中（内容区或浮层区）"""
        return self.get_entry(component) is not None

    def clear(self):
        """清空所有条目（内容区 + 浮层区）"""
        for entry in self._entries:
            entry._stack = None
        self._entries.clear()
        self._bump_version()

    @property
    def entry_count(self) -> int:
        """条目数量（内容区 + 浮层区）"""
        return len(self._entries)

    @property
    def entries(self) -> List[ContentEntry]:
        """获取所有条目（内容区 + 浮层区，只读副本；顺序为渲染顺序）"""
        return self._entries.copy()

    def __repr__(self):
        entries_str = ", ".join(repr(e) for e in self._entries)
        return f"ContentStack([{entries_str}])"
