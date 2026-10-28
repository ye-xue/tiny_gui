"""
Show 条件渲染组件
类似 Vue 的 v-if
"""

import inspect
from typing import Any, Callable, Optional

from ...core.logger import logger
from ...core.reactive import Owner
from ..core import Component
from ._base import _SingleChildControlFlow


class Show(_SingleChildControlFlow):
    """
    条件渲染组件 - 类似 Vue 的 v-if

    根据条件动态显示/隐藏子组件。条件为真时显示 builder 构造的内容，
    条件为假时显示 fallback（若提供），否则整体隐藏。
    条件变化时会自动创建/销毁子组件；``keep_alive=True`` 时改为只隐藏
    （保留实例与状态，布局收缩为 0），条件恢复真时复用同一实例。

    采用 builder 模式：传入构造函数（而非预构造实例），
    条件为 true 时调用 builder 构造新实例，避免 deepcopy 与响应式重绑。
    这与 For 的 builder=lambda 风格一致，是 Python 中"默认插槽"的等价表达。

    builder / fallback 只返回**单个 Component**——Show 是控制流组件，
    不承担布局职责，layout 直接把父约束透传给子组件。若需条件性显示多个
    子组件，请用 Column/Row 包裹后返回。

    支持两种用法：
    1. 普通布尔值：Show(when=True, builder=lambda: Text(...))
    2. 响应式信号：Show(when=count_signal, builder=lambda: Text(...))  # Signal getter

    when 是 property，传入 Signal getter 时基类自动绑定响应式。

    使用示例：
        # 普通值
        Show(when=True, builder=lambda: Text(text="始终显示"))

        # 响应式值 + fallback
        show_details, set_show = create_signal(False)
        Show(
            when=show_details,  # 直接传入 Signal getter
            builder=lambda: Text(text="详细信息"),
            fallback=lambda: Text(text="暂无详情"),
        )

        # keyed：builder 接收 when 的当前值（Solid keyed Show 语义），
        # when 值变化（即使仍为真）也会重建
        user, set_user = create_signal({"name": "Alice"})
        Show(
            when=user,
            keyed=True,
            builder=lambda u: Text(text=f"你好，{u['name']}"),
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

        # keep_alive：条件为假只隐藏，保留子组件状态
        Show(
            when=visible,
            keep_alive=True,
            builder=lambda: CounterPanel(),
        )
    """

    # 类级类型声明（property 定义先于 __init__ 赋值，mypy 需显式注解）
    _when: Any
    _when_initialized: bool
    _keyed: bool
    _keep_alive: bool
    _builder_arity_cache: Optional[bool]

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
                "响应式条件请传 create_signal/create_memo 的 getter"
                "（注意不要误传 setter）",
                getattr(value, "__name__", None) or repr(value),
            )
        if self._when_initialized and self._when == value:
            return
        self._when = value
        self._when_initialized = True
        if self._is_mounted:
            self._sync_visibility()

    @property
    def builder(self):
        return self._builder

    @builder.setter
    def builder(self, value):
        self._builder = value
        self._builder_arity_cache = None
        if self._is_mounted and (
            bool(self._when) or (self._keep_alive and self._active_branch == "main")
        ):
            self._sync_visibility(force_rebuild=True)

    @property
    def fallback(self):
        return self._fallback

    @fallback.setter
    def fallback(self, value):
        if value is not None and not callable(value):
            raise TypeError(
                "Show 的 fallback 必须是返回 Component 的 builder 函数（thunk），"
                f"收到 {type(value).__name__}"
            )
        if value is not None and self._keep_alive:
            raise ValueError(
                "Show(keep_alive=True) 不能与 fallback 同时使用："
                "保活语义只在无条件占位时成立"
            )
        self._fallback = value
        if self._is_mounted and not bool(self._when):
            self._sync_visibility(force_rebuild=True)

    @property
    def keep_alive(self) -> bool:
        """条件为假时保留主分支（只隐藏、不销毁）；与 ``fallback`` 互斥。"""
        return self._keep_alive

    @keep_alive.setter
    def keep_alive(self, value: bool):
        value = bool(value)
        if value and self._fallback is not None:
            raise ValueError(
                "Show(keep_alive=True) 不能与 fallback 同时使用："
                "保活语义只在无条件占位时成立"
            )
        if self._keep_alive == value:
            return
        self._keep_alive = value
        if self._is_mounted:
            self._sync_visibility()

    @property
    def keyed(self):
        return self._keyed

    @keyed.setter
    def keyed(self, value):
        value = bool(value)
        if self._keyed == value:
            return
        self._keyed = value
        if self._is_mounted and bool(self._when):
            # 切换 keyed 语义会改变 builder 的调用方式，重建当前分支
            self._sync_visibility(force_rebuild=True)

    def __init__(
        self,
        when: bool = True,
        builder: Optional[Callable[..., Component]] = None,
        fallback: Optional[Callable[[], Component]] = None,
        keyed: bool = False,
        keep_alive: bool = False,
        key=None,
    ):
        """
        Args:
            when: 显示条件（布尔值或 Signal/Memo getter）
            builder: 子组件构造函数。keyed=False 时无参调用；keyed=True 时
                     接收 when 的当前值。条件为真时调用以生成**单个**子组件。
                     builder 闭包内捕获的 Signal getter 每次调用都会重新求值，
                     因此响应式天然生效，无需 deepcopy 与重绑。
                     若需多个子组件，请在 builder 内用 Column/Row 包裹。
            fallback: 条件为假时构造占位子组件的无参函数（默认 None = 整体隐藏）。
            keyed: True 时 builder 接收 when 的当前值，且 when 值变化（即使
                   仍为真值）也会重建子组件（Solid keyed Show 语义）。
            keep_alive: True 时条件为假不销毁主分支，只隐藏（``visible=False``）
                   并把布局收缩为 0；条件恢复真时复用同一实例。与 fallback 互斥。
            key: 组件标识键
        """
        super().__init__(key=key)

        # when setter 依赖 _when / _when_initialized（哨兵区分"尚未赋值"与"上次值恰为
        # True/1"），setter 调用前初始化
        self._when = True
        self._when_initialized = False

        # fallback setter 与 keep_alive setter 互相校验，先置默认值再走 setter
        self._keep_alive = False

        # 纯内部状态（无 property）
        self._keyed = bool(keyed)
        # 子组件统一存放在基类 _children（builder 返回单个 Component）
        # 当前子组件的子树 owner（builder 内 memo/resource 随分支销毁）
        self._child_owner: Optional[Owner] = None
        # 当前显示的分支："main" / "fallback" / None（无内容）
        self._active_branch: Optional[str] = None

        # property 参数走 setter，触发响应式绑定
        self._builder_arity_cache = None
        self.builder = builder
        self.fallback = fallback
        self.when = when
        self.keep_alive = keep_alive

    def _builder_accepts_value(self) -> bool:
        """检测主 builder 是否声明了参数（结果缓存，builder 变化时失效）

        keyed=True 时若 builder 声明了参数则传入 when 的当前值；
        无参 builder 按非 keyed 调用（但 when 值变化仍触发重建），
        与 SolidJS keyed Show 的 `child.length > 0` 判断一致。
        """
        cached = self._builder_arity_cache
        if cached is None:
            if self._builder is None:
                cached = False
            else:
                try:
                    cached = len(inspect.signature(self._builder).parameters) >= 1
                except (TypeError, ValueError):
                    cached = False
            self._builder_arity_cache = cached
        return cached

    def _sync_visibility(self, force_rebuild: bool = False):
        """按当前 when 值同步子组件：真 → builder，假 → fallback（无则隐藏）"""
        should_show = bool(self._when)
        if not should_show and self._keep_alive:
            self._sync_keep_alive_hidden(force_rebuild)
            return

        branch = "main" if should_show else "fallback"
        target_builder = self._builder if should_show else self._fallback

        if target_builder is None:
            if self._children:
                self._destroy_child()
            self._active_branch = None
            self.visible = False
            return

        need_rebuild = (
            force_rebuild
            or not self._children
            or self._active_branch != branch
            # keyed：when 值变化（setter 已过滤等值）重建主分支
            or (self._keyed and branch == "main")
        )
        if need_rebuild:
            self._destroy_child()
            self._create_child(target_builder)
            self._active_branch = branch
        else:
            # keep_alive 恢复：复用保留的子树，重新置为可见
            for child in self._children:
                child.visible = True

        self.visible = True

    def _sync_keep_alive_hidden(self, force_rebuild: bool):
        """keep_alive 的隐藏分支：保留主分支实例，仅隐藏并收缩布局。"""
        if force_rebuild and self._children:
            # builder/fallback 变化：旧实例已过期，丢弃后按需重建
            self._destroy_child()
            self._active_branch = None
        if not self._children and self._builder is not None:
            # 首次挂载即为假：也构建一次并隐藏（状态从初始值开始保留）
            self._create_child(self._builder)
            self._active_branch = "main"
        for child in self._children:
            child.visible = False
        self.visible = False

    def _create_child(self, builder):
        if builder is None:
            return

        use_value = self._keyed and builder is self._builder and self._builder_accepts_value()
        self._child_owner = self._create_subtree_owner()
        try:
            child = (
                self._run_builder(builder, self._when, _owner=self._child_owner)
                if use_value
                else self._run_builder(builder, _owner=self._child_owner)
            )
        except Exception:
            self._release_subtree_owner(self._child_owner)
            self._child_owner = None
            raise
        if not isinstance(child, Component):
            self._release_subtree_owner(self._child_owner)
            self._child_owner = None
            raise TypeError(
                f"Show 的 builder 必须返回 Component 实例，实际返回: {type(child).__name__}"
            )

        self.add_child(child)

        self.request_layout()

    def _destroy_child(self):
        for child in list(self._children):
            self.remove_child(child)

        self._release_subtree_owner(self._child_owner)
        self._child_owner = None

        self.request_layout()

    def mount(self):
        super().mount()
        # mount 时首次构建（此时 _is_mounted 已为 True）
        self._sync_visibility()

    def unmount(self):
        self._destroy_child()
        self._active_branch = None
        super().unmount()

