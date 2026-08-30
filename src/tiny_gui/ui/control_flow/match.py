"""
Match 多分支条件渲染组件
类似 Vue 的 v-if/v-elif/v-else
"""

from typing import Callable, List, Optional, Tuple

from ...core.logger import logger
from ...core.reactive import create_effect, is_reactive, untrack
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

    分支重建语义（对齐 SolidJS 非 keyed Show/Match）：
    响应式模式下仅当"命中分支"变化时才销毁并重建子组件；同一分支内条件值
    变化（如两个 truthy 值之间切换）不会重建，现有子组件原样保留。分支内
    内容随数据变化应由子组件的响应式属性承担（把 Signal getter 传给子组件
    property）。builder 在 untrack 中执行：builder 内直接读取信号既不会建立
    依赖也不会触发更新，构造结果视为该次分支的静态快照。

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

    # 类级类型声明（property 定义先于 __init__ 赋值，mypy 需显式注解）
    _cases: List[MatchCase]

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
        for condition, _ in normalized:
            if callable(condition) and not is_reactive(condition):
                logger.warning(
                    "Match: cases 的 condition 传入了普通 callable（%s），无响应式标记，"
                    "将按静态真值处理且永不更新。响应式条件请传 create_signal/"
                    "create_computed 的 getter（注意不要误传 setter）",
                    getattr(condition, "__name__", None) or repr(condition),
                )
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
        # 当前命中分支的索引（None 表示无命中）。响应式模式下以"分支索引
        # 是否变化"作为重建判据，而非子组件实例 identity。
        self._last_matched_index: Optional[int] = None

        # property 参数走 setter
        self.cases = cases

    def _evaluate(self):
        """评估 cases，返回 (命中分支索引, 分支组件或 None)

        - 无匹配时返回 (None, None)
        - 条件读取在 effect 追踪上下文中进行（条件信号是唯一应触发重评估的依赖）
        - builder 在 untrack 中执行：分支内读取的信号不会成为 update_branch
          effect 的依赖，避免无关信号写入触发子组件重建（数据响应由子组件
          自身的属性绑定承担）
        - builder 返回 None 视为该分支放弃，继续尝试后续分支
        - builder 返回非 Component 且非 None 的值视为错误，立即抛 TypeError
        """
        for index, (condition, builder) in enumerate(self.cases):
            if condition is None:
                matched = True
            elif is_reactive(condition):
                matched = bool(condition())
            else:
                matched = bool(condition)

            if not matched:
                continue
            if not builder:
                continue

            component = untrack(builder)
            if component is None:
                continue
            if not isinstance(component, Component):
                raise TypeError(
                    f"Match 的 builder 必须返回 Component 实例（或 None 表示无匹配），"
                    f"实际返回: {type(component).__name__}"
                )
            return index, component
        return None, None

    def _rebuild_subscription(self):
        """清理旧 effect 和子组件，重新评估"""
        if self._cleanup_fn:
            self._cleanup_fn()
            self._cleanup_fn = None

        self._destroy_child()
        self._last_matched_index = None
        self._setup_subscription()

    def _setup_subscription(self):
        has_reactive = any(is_reactive(c) for c, _ in self.cases)

        if has_reactive:

            def update_branch():
                matched_index, matched = self._evaluate()
                if matched_index == self._last_matched_index:
                    # 分支未变：保留现有子组件（SolidJS 非 keyed 语义），
                    # 分支内数据变化由子组件自身的属性绑定承担
                    return
                self._last_matched_index = matched_index
                self._destroy_child()
                if matched is not None:
                    self._create_child(matched)
                else:
                    self.request_layout()

            # detached=True：update_branch 重跑时不应级联销毁上一轮在 owner
            # 上下文中构建的子组件订阅（分支未变时子组件被保留，其绑定必须
            # 存活）。清理由 _cleanup_fn / unmount 负责。
            # create_effect 构造时立即执行一次，完成首次分支评估与构建，
            # 不再额外手动调用（避免 builder 双重执行）。
            self._cleanup_fn = create_effect(update_branch, detached=True)
        else:
            matched_index, matched = self._evaluate()
            self._last_matched_index = matched_index
            if matched is not None:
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
        self._last_matched_index = None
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
