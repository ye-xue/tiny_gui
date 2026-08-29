"""
Match 多分支条件渲染组件
类似 Vue 的 v-if/v-elif/v-else
"""

from typing import Callable, List, Optional, Tuple

from ...core.reactive import create_effect, is_reactive
from ..core import Component

# 单个分支：(condition, builder)
#   - condition: bool | Signal/Computed getter | None（None 表示 else 分支）
#   - builder: Callable[[], Component]，仅命中时调用，返回**单个** Component
MatchCase = Tuple[object, Callable[[], Component]]


class Match(Component):
    """
    多分支条件渲染组件 - 类似 Vue 的 v-if/v-elif/v-else

    根据多个条件选择一个分支显示，仅命中分支的 builder 会被调用，
    未命中分支不会构造任何组件（避免无谓实例化与副作用）。

    采用 builder 模式：cases 的第二项是构造函数而非预构造实例，
    与 ForEach 的 render=lambda、Show 的 builder=lambda 风格一致。

    builder 只返回**单个 Component**——Match 是控制流组件，不承担布局职责，
    layout 直接把父约束透传给子组件。若需分支内显示多个子组件，
    请用 Column/Row 包裹后返回。

    支持两种用法：
    1. 普通布尔值：(True, lambda: Text(...))
    2. 响应式信号：(status_signal, lambda: Text(...))  # Signal/Computed getter

    使用示例：
        # 普通值
        Match(
            cases=[
                (True, lambda: Text(text="始终显示")),
            ]
        )

        # 响应式值
        status, set_status = create_signal('loading')
        Match(
            cases=[
                (status, lambda: Text(text="加载中...")),
                (None, lambda: Text(text="正常内容")),  # else 分支
            ]
        )
    """

    @property
    def cases(self):
        return self._cases

    @cases.setter
    def cases(self, value: Optional[List[MatchCase]]):
        normalized = value if value is not None else []
        # 同值短路：重建订阅会销毁并重建子组件，代价高（cases 内含函数对象，
        # 无法可靠深比较，用引用/空值判断）
        if normalized is self._cases or (value is None and not self._cases):
            return
        self._cases = normalized
        if self._is_mounted:
            self._rebuild_subscription()

    def __init__(self, cases: Optional[List[MatchCase]] = None, key=None):
        """
        Args:
            cases: 列表，每个元素是 (condition, builder) 元组
                   condition 可以是：
                   - bool: 普通布尔值
                   - Signal/Computed getter: 响应式值
                   - None: else 分支
                   builder 是无参构造函数，返回**单个** Component。
                   仅命中的分支会调用 builder，避免预构造未命中分支的组件。
                   若分支内需多个子组件，请在 builder 内用 Column/Row 包裹。
            key: 组件标识键
        """
        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._cases = []
        # _current_children 最多只持有一个元素（builder 返回单个 Component），
        # 保留 list 命名以与基类 children 机制一致。
        self._current_children: List[Component] = []
        self._cleanup_fn: Optional[Callable[[], None]] = None

        # property 参数走 setter
        self.cases = cases

    def _evaluate(self):
        """评估 cases，返回第一个匹配分支的 builder 结果（Component 或 None）

        builder 返回 None 视为"无匹配"（合法，相当于空 else 分支）；
        builder 返回非 Component 且非 None 的值视为错误，立即抛 TypeError。
        """
        for condition, builder in self.cases:
            matched = None
            if condition is None:
                matched = builder() if builder else None
            elif is_reactive(condition):
                if condition():
                    matched = builder() if builder else None
            else:
                if condition:
                    matched = builder() if builder else None

            if matched is not None:
                if not isinstance(matched, Component):
                    raise TypeError(
                        f"Match 的 builder 必须返回 Component 实例（或 None 表示无匹配），"
                        f"实际返回: {type(matched).__name__}"
                    )
                return matched
        return None

    def _rebuild_subscription(self):
        """清理旧 effect 和子组件，重新评估"""
        if self._cleanup_fn:
            self._cleanup_fn()
            self._cleanup_fn = None

        self._destroy_child()
        self._setup_subscription()

    def _setup_subscription(self):
        has_reactive = any(is_reactive(c) for c, _ in self.cases)

        if has_reactive:

            def update_branch():
                matched = self._evaluate()
                # _current_children 最多一个元素；取首个与 matched 做 identity 比较
                current = self._current_children[0] if self._current_children else None
                # identity 比较：builder 每次返回新实例即视为分支变化，需重建
                if matched is not current:
                    self._destroy_child()
                    if matched:
                        self._create_child(matched)
                    else:
                        self.request_layout()

            # detached=True：update_branch 重跑时不应级联销毁上一轮在 owner
            # 上下文中构建的子组件订阅（builder 返回缓存实例且分支未变时，
            # 子组件被保留，其绑定必须存活）。清理由 _cleanup_fn / unmount 负责。
            self._cleanup_fn = create_effect(update_branch, detached=True)
            update_branch()
        else:
            matched = self._evaluate()
            if matched:
                self._create_child(matched)

    def _create_child(self, child):
        child.parent = self

        if self._is_mounted and hasattr(child, "mount"):
            child.mount()

        self._current_children.append(child)
        self._children.append(child)

        self.request_layout()

    def _destroy_child(self):
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)

        self._current_children.clear()

    def mount(self):
        super().mount()
        if not self._cleanup_fn:
            self._setup_subscription()

    def unmount(self):
        if self._cleanup_fn:
            self._cleanup_fn()
        self._destroy_child()
        self.request_layout()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # Match 是控制流组件，不承担布局职责：直接把父约束透传给子组件，
        # 子组件尺寸即为 Match 尺寸。_current_children 最多一个元素。
        if not self._current_children:
            return constraints.constrain(0, 0)

        child = self._current_children[0]
        if not child.visible:
            return constraints.constrain(0, 0)

        child_w, child_h = child.layout(constraints)

        if child_w == float("inf"):
            child_w = int(constraints.max_width) if constraints.max_width != float("inf") else 100
        if child_h == float("inf"):
            child_h = 100

        child.set_bounds_internal(0, 0, child_w, child_h)

        return constraints.constrain(child_w, child_h)

    def render(self, context):
        for child in self._current_children:
            child.paint(context)
