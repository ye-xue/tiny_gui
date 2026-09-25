"""
Provider 上下文提供组件

向子树注入 (context → value)：挂载时派生作用域节点，子树内 use_context
沿链查找最近 Provider。形态对齐 SolidJS 的 ``<Context.Provider value={...}>``，
实现上与其他控制流组件一致（单 child builder、布局透传、virtual_children）。
"""

from typing import Any, Callable, List, Optional

from ...core.context import Context, ContextNode, context_scope, provide_context
from ..core import Component


class Provider(Component):
    """
    上下文提供组件

    - context：create_context() 创建的上下文令牌
    - value：注入值。**细粒度响应**请把 Signal/store 放进值里
      （如 value=store 代理，或 value={"theme": signal_getter}），
      消费侧在 create_memo / 属性绑定中读取；use_context 返回读取瞬间的值
    - child：子树 builder thunk（返回**单个** Component）

    value 变化时：已派生的作用域节点同步更新，**后续** use_context
    （晚到的 builder 重建等）读到新值；已捕获旧值的消费方不会自动更新
    （需值内 Signal/store 承担，对齐 Solid 习惯用法）。

    使用示例：
        ThemeContext = create_context("light")

        # 静态值
        Provider(context=ThemeContext, value="dark", child=lambda: Layout())

        # 响应式值（推荐：值内放 Signal getter / store）
        theme, set_theme = create_signal("light")
        Provider(
            context=ThemeContext,
            value=theme,               # Signal getter 由属性绑定自动订阅
            child=lambda: Layout(),
        )

        # 消费（setup 阶段）
        theme = use_context(ThemeContext)
    """

    # 类级类型声明（property 定义先于 __init__ 赋值，mypy 需显式注解）
    _context: Optional[Context]
    _value: Any
    _node: Optional[ContextNode]
    _child_builder: Optional[Callable[[], Component]]

    @property
    def context(self) -> Optional[Context]:
        return self._context

    @context.setter
    def context(self, value: Context):
        if not isinstance(value, Context):
            raise TypeError(
                f"Provider 的 context 必须是 create_context 的返回值，收到 {type(value).__name__}"
            )
        if self._context is value:
            return
        self._context = value
        if self._is_mounted:
            self._build_child()

    @property
    def value(self) -> Any:
        return self._value

    @value.setter
    def value(self, new_value: Any):
        if self._value is new_value:
            return
        try:
            if self._value == new_value:
                return
        except Exception:
            pass  # __eq__ 异常按"已变更"处理（与 SignalNode 语义一致）
        self._value = new_value
        # 已派生的作用域节点同步更新：后续 use_context 读到新值
        if self._node is not None and self._context is not None:
            self._node.values[self._context] = new_value

    @property
    def child(self) -> Optional[Callable[[], Component]]:
        return self._child_builder

    @child.setter
    def child(self, value: Optional[Callable[[], Component]]):
        if value is not None and not callable(value):
            raise TypeError(
                f"Provider 的 child 必须是返回 Component 的 builder 函数（thunk），收到 {type(value).__name__}"
            )
        if value is self._child_builder:
            return
        self._child_builder = value
        if self._is_mounted:
            self._build_child()

    def __init__(
        self,
        context: Context,
        value: Any = None,
        child: Optional[Callable[[], Component]] = None,
        key=None,
    ):
        """
        Args:
            context: create_context() 创建的上下文令牌
            value: 注入值（响应式值请放 Signal/store 等，见类文档）
            child: 子树 builder thunk（返回**单个** Component）；None = 不显示
            key: 组件标识键
        """
        super().__init__(key=key)

        # property setter 依赖字段：super 后、setter 前初始化
        self._context = None
        self._value = None
        self._child_builder = None
        self._node = None
        # _current_children 最多只持有一个元素（class 文档：单 child builder）
        self._current_children: List[Component] = []

        # property 参数走 setter（context 有类型校验，必须先赋值）
        self.context = context
        self.value = value
        self.child = child

    # ---------------- 子树构建 ----------------

    def _build_child(self) -> None:
        """派生作用域节点并（重）建子树"""
        self._destroy_child()

        if self._child_builder is None:
            self._node = None
            self.visible = False
            return

        if self._context is None:
            raise RuntimeError("Provider 缺少 context 令牌（构造参数缺失）")

        # 派生作用域节点：基于 Provider 挂载时捕获的 context 节点（晚到重建亦正确）
        node = provide_context(self._context, self._value, self._context_node)
        self._node = node

        # builder 构造 + 子组件挂载均在派生节点作用域内执行
        # （子组件 mount 时捕获 ambient 节点，子树沿链继承 context）
        with context_scope(node):
            child = self._child_builder()
            if not isinstance(child, Component):
                raise TypeError(
                    f"Provider 的 child 必须返回 Component 实例，实际返回: {type(child).__name__}"
                )
            child.parent = self
            if self._is_mounted and hasattr(child, "mount"):
                child.mount()

        self._current_children.append(child)
        self._children.append(child)
        self.visible = True
        self.request_layout()

    def _destroy_child(self) -> None:
        for child in self._current_children:
            if hasattr(child, "unmount"):
                child.unmount()
            if child in self._children:
                self._children.remove(child)
        self._current_children.clear()
        self.request_layout()

    # ---------------- 生命周期 ----------------

    def mount(self):
        super().mount()
        self._build_child()

    def unmount(self):
        self._destroy_child()
        self._node = None
        super().unmount()

    @property
    def virtual_children(self):
        return self._current_children

    def layout(self, constraints):
        # 控制流组件：不承担布局职责，直接透传父约束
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


__all__ = ["Provider"]
