"""
Show 条件渲染组件
类似 Vue 的 v-if
"""

from typing import Callable, List, Optional

from ...core.logger import logger
from ..core import Component


class Show(Component):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。
    当条件变化时，会自动创建/销毁子组件。

    采用 builder 模式：传入构造函数（而非预构造实例），
    条件为 true 时调用 builder 构造新实例，避免 deepcopy 与响应式重绑。
    这与 ForEach 的 render=lambda 风格一致，是 Python 中"默认插槽"的等价表达。

    builder 只返回**单个 Component**——Show 是控制流组件，不承担布局职责，
    layout 直接把父约束透传给子组件。若需条件性显示多个子组件，
    请用 Column/Row 包裹后返回。

    支持两种用法：
    1. 普通布尔值：Show(when=True, builder=lambda: Text(...))
    2. 响应式信号：Show(when=count_signal, builder=lambda: Text(...))  # Signal getter

    when 是 property，传入 Signal getter 时基类自动绑定响应式。

    使用示例：
        # 普通值
        Show(when=True, builder=lambda: Text(text="始终显示"))

        # 响应式值
        show_details, set_show = create_signal(False)
        Show(
            when=show_details,  # 直接传入 Signal getter
            builder=lambda: Text(text="详细信息"),
        )

        # 多个子组件：用 Column 包裹
        Show(
            when=show_details,
            builder=lambda: Column(
                children=[
                    Text(text="第一条"),
                    Text(text="第二条"),
                ],
                spacing=5,
            ),
        )
    """

    _when: bool

    @property
    def when(self):
        return self._when

    @when.setter
    def when(self, value):
        # 原始 setter 只接收纯值（响应式 getter 由包装 setter → bind 解包后到达）。
        # 此处出现 callable 只能是误传（如把 setter 当 getter 传入）：truthy 恒真、
        # 永不更新，明确告警。
        if callable(value):
            logger.warning(
                "Show: when 传入了普通 callable（%s），将恒为真值且不随信号更新。"
                "响应式条件请传 create_signal/create_computed 的 getter"
                "（注意不要误传 setter）",
                getattr(value, "__name__", None) or repr(value),
            )
        if self._when == value:
            return
        self._when = value
        if self._is_mounted:
            self._sync_visibility(bool(value))

    def __init__(
        self,
        when: bool = True,
        builder: Optional[Callable[[], Component]] = None,
        key=None,
    ):
        """
        Args:
            when: 显示条件（布尔值或 Signal/Computed getter）
            builder: 子组件构造函数，条件为 true 时调用以生成**单个**子组件。
                     builder 闭包内捕获的 Signal getter 每次调用都会重新求值，
                     因此响应式天然生效，无需 deepcopy 与重绑。
                     若需多个子组件，请在 builder 内用 Column/Row 包裹。
            key: 组件标识键
        """
        # setter 依赖的前置字段：when setter 有 `if self._when == value` 判断，需前置初始化
        self._when = True

        super().__init__(key=key)

        # 纯内部状态（无 property）
        # _current_children 最多只持有一个元素（builder 返回单个 Component），
        # 保留 list 命名以与基类 children 机制一致。
        self._builder = builder
        self._current_children: List[Component] = []

        # property 参数走 setter，触发响应式绑定
        self.when = when

    def _sync_visibility(self, should_show):
        if should_show:
            if not self._current_children:
                self._create_child()
            self.visible = True
        else:
            if self._current_children:
                self._destroy_child()
            self.visible = False

    def _create_child(self):
        if self._builder is None:
            return

        child = self._builder()
        if not isinstance(child, Component):
            raise TypeError(
                f"Show 的 builder 必须返回 Component 实例，实际返回: {type(child).__name__}"
            )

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

        self.request_layout()

    def mount(self):
        super().mount()
        # mount 时首次构建（此时 _is_mounted 已为 True）
        self._sync_visibility(bool(self._when))

    def unmount(self):
        self._destroy_child()
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # Show 是控制流组件，不承担布局职责：直接把父约束透传给子组件，
        # 子组件尺寸即为 Show 尺寸。_current_children 最多一个元素。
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
