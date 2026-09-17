"""
Overlay 栈 - Flutter 风格的浮层管理系统

核心思想：
- 所有浮层（Modal、Tooltip、Popover、Dropdown 等）通过 OverlayEntry 注册到 OverlayStack
- 栈顺序决定渲染层级：后入栈的在上面
- opaque 标志控制事件穿透：opaque=True 的 entry 阻止事件到达下层

与 Flutter Overlay 的对应关系：
- OverlayEntry ≈ Flutter 的 OverlayEntry（component + opaque + maintainState）
- OverlayStack ≈ Flutter 的 Overlay（管理 OverlayEntry 列表）
"""

from typing import Any, Dict, List, Optional


class OverlayEntry:
    """
    浮层条目 - 描述一个浮层组件及其行为

    对应 Flutter 的 OverlayEntry，每个浮层对应一个 entry。

    Attributes:
        component: 浮层组件
        opaque: 是否不透明（True = 阻止事件穿透到下层）
        layer_name: 语义层级名称（映射到默认 opaque 值）
    """

    # 语义层级名称到默认 opaque 的映射
    LAYER_OPAQUE_DEFAULTS: Dict[str, bool] = {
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
            component: 浮层组件
            opaque: 是否不透明（None 时根据 layer_name 推断，无 layer_name 则 False）
            layer_name: 语义层级名称
        """
        self.component = component
        self.layer_name = layer_name

        # 推断 opaque 默认值
        if opaque is not None:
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

        self._stack: Optional["OverlayStack"] = None

    @property
    def mounted(self) -> bool:
        """是否已挂载到 OverlayStack"""
        return self._stack is not None

    def remove(self):
        """从 OverlayStack 中移除自身"""
        if self._stack is not None:
            self._stack.remove(self)
        else:
            raise RuntimeError(f"OverlayEntry({self.component}) is not mounted, cannot remove")

    def __repr__(self):
        comp_name = type(self.component).__name__ if self.component else "None"
        return f"OverlayEntry(component={comp_name}, opaque={self.opaque}, layer_name={self.layer_name!r})"


class OverlayStack:
    """
    浮层栈 - 管理所有浮层的渲染顺序和事件穿透

    对应 Flutter 的 Overlay，维护一个 OverlayEntry 列表。
    列表顺序即为渲染顺序（先渲染的在下面，后渲染的在上面）。

    核心规则：
    1. 渲染顺序 = 列表顺序（index 0 最底层，index -1 最顶层）
    2. 事件命中从顶层开始，遇到 opaque=True 的 entry 停止穿透
    3. insert 默认追加到栈顶（最上层），也可指定位置

    生命周期契约（重要）：
    - 入栈即挂载：insert / push 会对 entry.component 做幂等 ``mount()``。
      浮层组件不在 Window 的 ``_children`` 树中，不挂载则其内部组件的
      ``request_repaint``/``request_layout`` 会被 ``_is_mounted`` 守卫吞掉，
      导致窗口不重绘（如浮层内的 Input 光标闪烁/输入）。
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
        self._entries: List[OverlayEntry] = []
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

    def insert(self, entry: OverlayEntry, index: Optional[int] = None):
        """
        插入浮层条目到栈中（入栈即挂载，见类文档"生命周期契约"）

        Args:
            entry: 要插入的 OverlayEntry
            index: 插入位置（None 追加到栈顶）
        """
        if entry._stack is not None and entry._stack is not self:
            raise RuntimeError("OverlayEntry is already mounted to another stack")

        # 如果已在本栈中，先移除再重新插入（避免重复）
        if entry._stack is self:
            self._entries.remove(entry)

        if index is not None:
            self._entries.insert(index, entry)
        else:
            self._entries.append(entry)

        entry._stack = self
        self._bump_version()
        self._attach(entry.component)

    def insert_above(self, entry: OverlayEntry, below_entry: OverlayEntry):
        """将 entry 插入到 below_entry 的上方（入栈即挂载）"""
        idx = self._entries.index(below_entry)
        self._entries.insert(idx + 1, entry)
        entry._stack = self
        self._bump_version()
        self._attach(entry.component)

    def insert_below(self, entry: OverlayEntry, above_entry: OverlayEntry):
        """将 entry 插入到 above_entry 的下方（入栈即挂载）"""
        idx = self._entries.index(above_entry)
        self._entries.insert(idx, entry)
        entry._stack = self
        self._bump_version()
        self._attach(entry.component)

    def remove(self, entry: OverlayEntry):
        """
        移除浮层条目

        Args:
            entry: 要移除的 OverlayEntry
        """
        if entry in self._entries:
            self._entries.remove(entry)
            entry._stack = None
            self._bump_version()
        else:
            raise RuntimeError(f"OverlayEntry({entry}) not found in this stack")

    def remove_component(self, component):
        """
        通过组件对象移除浮层条目

        Args:
            component: 要移除的组件
        """
        for entry in self._entries:
            if entry.component is component:
                self.remove(entry)
                return
        raise RuntimeError(f"Component {component} not found in overlay stack")

    def get_entry(self, component) -> Optional[OverlayEntry]:
        """获取组件对应的 OverlayEntry"""
        for entry in self._entries:
            if entry.component is component:
                return entry
        return None

    def get_render_list(self) -> List:
        """
        获取按渲染顺序排列的组件列表（从底到顶）

        Returns:
            组件列表，顺序为渲染顺序
        """
        return [entry.component for entry in self._entries]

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
            # 不在栈中的组件，检查是否有 opaque entry 存在
            return any(e.opaque for e in self._entries)

        # 检查该 entry 之上是否有 opaque entry
        idx = self._entries.index(entry)
        for i in range(idx + 1, len(self._entries)):
            if self._entries[i].opaque and getattr(self._entries[i].component, "visible", True):
                return True

        return False

    def move_to_front(self, component):
        """将组件移到栈顶"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.append(entry)
            self._bump_version()

    def move_to_back(self, component):
        """将组件移到栈底"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.insert(0, entry)
            self._bump_version()

    def reorder(self, component, new_index: int):
        """将组件移到指定位置"""
        entry = self.get_entry(component)
        if entry is not None:
            self._entries.remove(entry)
            self._entries.insert(new_index, entry)
            self._bump_version()

    def push(
        self,
        component,
        *,
        layer_name: Optional[str] = None,
        opaque: Optional[bool] = None,
        index: Optional[int] = None,
    ):
        """
        将组件推入浮层栈（便捷方法，入栈即挂载）

        如果组件已在栈中，先移除旧 entry 再插入新 entry。

        Args:
            component: 浮层组件
            layer_name: 语义层级名称（modal / tooltip / popover 等）
            opaque: 是否不透明（None 时根据 layer_name 推断）
            index: 插入位置（None 追加到栈顶）
        """
        old_entry = self.get_entry(component)
        if old_entry is not None:
            self.remove(old_entry)

        entry = OverlayEntry(
            component=component,
            opaque=opaque,
            layer_name=layer_name,
        )
        self.insert(entry, index=index)

    def pop(self, component):
        """
        从浮层栈中移除组件（便捷方法，不存在时不报错）

        只出栈不卸载（见类文档"生命周期契约"）：浮层实例通常跨开关复用。
        """
        entry = self.get_entry(component)
        if entry is not None:
            self.remove(entry)

    def contains(self, component) -> bool:
        """检查组件是否在浮层栈中"""
        return self.get_entry(component) is not None

    def clear(self):
        """清空所有浮层"""
        for entry in self._entries:
            entry._stack = None
        self._entries.clear()
        self._bump_version()

    @property
    def entry_count(self) -> int:
        """浮层条目数量"""
        return len(self._entries)

    @property
    def entries(self) -> List[OverlayEntry]:
        """获取所有浮层条目（只读副本）"""
        return self._entries.copy()

    def __repr__(self):
        entries_str = ", ".join(repr(e) for e in self._entries)
        return f"OverlayStack([{entries_str}])"
