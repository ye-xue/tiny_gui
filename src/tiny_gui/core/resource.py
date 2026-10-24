"""
SolidJS 风格 createResource：异步数据状态机

核心特性：
1. create_resource(fetcher, source=None) → (resource, controls)：
   - resource() 读取当前值（tracking scope 内自动订阅）；pending 期间读取会
     注册到最近的 Suspense 边界（见 suspense_scope）
   - resource.loading / resource.error / resource.latest 附加信号 getter
   - controls.refetch() / controls.mutate(v) / controls.dispose()
2. 状态机 IDLE → PENDING → (COMPLETED | FAILED)；fetcher 在后台线程执行，
   完成后经事件循环回主线程写值（主线程断言）。
3. source 参数（signal getter）：变化时自动重拉，fetcher 收到最新 source 值。
4. 并发保护：后发请求完成时先发请求未返回 → 采用后发结果（Solid 语义）。
5. 异常路由：fetcher 异常写入 error 节点并沿创建时捕获的 owner 链
   error_handler（ErrorBoundary）上报；不静默吞。
6. owner 归属：在当前 owner 上下文中创建时，owner dispose 自动清理
   （防泄漏：dispose 后后台完成结果不再写值）。
"""

from contextlib import contextmanager
from typing import Any, Callable, Generic, List, Optional, Tuple, TypeVar, cast

from . import reactive as _reactive
from .background import run_in_background
from .logger import logger
from .reactive import create_effect, create_signal, on

T = TypeVar("T")


class ResourceState:
    """资源状态机取值"""

    IDLE = "idle"
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================
# Suspense 边界协作
# ============================================================

# child builder 执行期间压栈：resource 读取注册到栈顶边界（最近的 Suspense）
_suspense_stack: List[Any] = []


@contextmanager
def suspense_scope(host: Any):
    """在 Suspense 边界的 child builder 上下文中执行

    期间 resource 的读取（含 pending 注册/边界追踪）归属栈顶边界；
    内层边界压栈后优先命中（最近优先语义）。
    """
    _suspense_stack.append(host)
    try:
        yield
    finally:
        _suspense_stack.pop()


def _current_suspense_host() -> Optional[Any]:
    """最近的 Suspense 边界：优先 builder 栈，其次 owner 链标记"""
    if _suspense_stack:
        return _suspense_stack[-1]
    node = _reactive._current_owner
    while node is not None:
        host = getattr(node, "_suspense_host", None)
        if host is not None:
            return host
        node = getattr(node, "_parent", None)
    return None


def _find_error_handler(owner: Any) -> Optional[Callable[[BaseException], Any]]:
    """沿 owner 链查找最近 error_handler（ErrorBoundary 边界挂钩）"""
    node = owner
    while node is not None:
        handler: Optional[Callable[[BaseException], Any]] = getattr(node, "error_handler", None)
        if handler is not None:
            return handler
        node = getattr(node, "_parent", None)
    return None


# ============================================================
# Resource
# ============================================================


class Resource(Generic[T]):
    """异步资源句柄：可调用对象 + 附加信号 getter + controls

    由 :func:`create_resource` 创建，不直接实例化。
    """

    def __init__(
        self,
        fetcher: Callable[[Any], T],
        source: Optional[Callable[[], Any]] = None,
        initial: Optional[T] = None,
        scheduler: Optional[
            Callable[[Callable[[], Any], Callable[[Any], None], Callable[[BaseException], None]], None]
        ] = None,
        event_loop: Optional[Any] = None,
    ):
        if not callable(fetcher):
            raise TypeError(f"create_resource 的 fetcher 必须是可调用对象，收到 {type(fetcher).__name__}")
        if source is not None and not callable(source):
            raise TypeError(f"create_resource 的 source 必须是可调用 getter，收到 {type(source).__name__}")

        self._fetcher = fetcher
        self._source = source
        self._scheduler = scheduler
        self._event_loop = event_loop
        self._state = ResourceState.IDLE
        self._fetch_token = 0
        self._disposed = False
        self._last_source: Any = None
        # Suspense 边界追踪：状态变化时通知（集合空 ⇄ 非空 由边界自行翻转）
        self._hosts: List[Any] = []
        self._source_dispose: Optional[Callable[[], None]] = None

        self._value, self._set_value = create_signal(initial)
        self._latest, self._set_latest = create_signal(initial)
        self._loading, self._set_loading = create_signal(False)
        self._error, self._set_error = create_signal(cast(Optional[BaseException], None))

        # 创建时捕获最近 error_handler（ErrorBoundary 路由）
        owner = _reactive._current_owner
        self._error_handler = _find_error_handler(owner) if owner is not None else None

        # owner 归属：随 owner dispose 自动清理（防泄漏）
        if owner is not None:
            from .reactive import on_cleanup

            on_cleanup(self.dispose)
        else:
            # 不静默无主：无 owner 时不会自动清理，调用方必须显式 dispose
            # （ADR 0001）。控制流 builder / on_mount 内创建均有 owner 归属。
            logger.warning(
                "[RESOURCE] create_resource 在无 owner 上下文创建，不会自动 dispose；"
                "请显式调用 controls.dispose()，或放入 create_root / 组件生命周期中"
            )

        if source is None:
            self._start_fetch(None)
        else:
            # source 变化触发重拉；defer=False 首跑立即以当前值拉取
            self._source_dispose = create_effect(
                on(source, lambda value, prev, _: self._start_fetch(value))
            )

    # ---------------- 读取 ----------------

    def __call__(self) -> Optional[T]:
        """读取当前值；pending 期间注册到最近 Suspense 边界"""
        if self._state == ResourceState.PENDING:
            self._register_with_host()
        return self._value()

    @property
    def loading(self) -> Callable[[], bool]:
        """加载状态信号 getter（可直接绑定到组件属性）"""
        return self._loading

    @property
    def error(self) -> Callable[[], Optional[BaseException]]:
        """错误信号 getter（最近一次失败异常，成功/mutate 后清空）"""
        return self._error

    @property
    def latest(self) -> Callable[[], Optional[T]]:
        """最近一次成功/本地写入的值信号 getter（重拉期间保持旧值）"""
        return self._latest

    @property
    def state(self) -> str:
        """当前状态机取值（调试用）"""
        return self._state

    @property
    def disposed(self) -> bool:
        return self._disposed

    # ---------------- 控制 ----------------

    def refetch(self) -> None:
        """强制重拉（使用最近一次 source 值）"""
        self._start_fetch(self._last_source)

    def mutate(self, value: T) -> None:
        """本地写值（乐观更新）：不触发 fetch；清空错误与 loading"""
        if self._disposed:
            return
        self._fetch_token += 1  # 使在途请求结果失效
        self._state = ResourceState.COMPLETED
        self._set_value(value)
        self._set_latest(value)
        self._set_error(None)
        self._set_loading(False)
        self._notify_hosts()

    def dispose(self) -> None:
        """清理：取消 source 订阅，后续后台完成结果不再写值（幂等）"""
        if self._disposed:
            return
        self._disposed = True
        if self._source_dispose is not None:
            self._source_dispose()
            self._source_dispose = None
        self._hosts = []

    # ---------------- 内部：抓取与状态机 ----------------

    def _start_fetch(self, source_value: Any) -> None:
        if self._disposed:
            return
        self._last_source = source_value
        self._fetch_token += 1
        token = self._fetch_token
        self._state = ResourceState.PENDING
        self._set_error(None)
        self._set_loading(True)
        # source 触发重拉时也通知已追踪的边界（fallback 切换）
        if self._hosts:
            self._notify_hosts()
        else:
            self._register_with_host()
        self._submit(token, source_value)

    def _submit(self, token: int, source_value: Any) -> None:
        def work() -> T:
            return self._fetcher(source_value)

        def on_success(value: T) -> None:
            if self._disposed or token != self._fetch_token:
                return  # 已销毁或已有更新的请求：丢弃过期结果
            try:
                self._set_value(value)
                self._set_latest(value)
                self._set_error(None)
                self._set_loading(False)
                self._state = ResourceState.COMPLETED
                self._notify_hosts()
            except Exception as e:
                logger.error("[RESOURCE] Failed to apply result: %s", e)

        def on_error(exc: BaseException) -> None:
            if self._disposed or token != self._fetch_token:
                return
            logger.error("[RESOURCE] Fetcher failed: %s", exc)
            self._set_error(exc)
            self._set_loading(False)
            self._state = ResourceState.FAILED
            self._notify_hosts()
            if self._error_handler is not None:
                try:
                    self._error_handler(exc)
                except Exception as e:
                    logger.error("[RESOURCE] Error handler failed: %s", e)

        if self._scheduler is not None:
            self._scheduler(work, on_success, on_error)
        else:
            run_in_background(
                fn=work,
                on_complete=on_success,
                on_error=on_error,
                event_loop=self._event_loop,
            )

    # ---------------- 内部：Suspense 协作 ----------------

    def _register_with_host(self) -> None:
        """把自身注册到最近的 Suspense 边界（读取时/进入 pending 时调用）"""
        host = _current_suspense_host()
        if host is None:
            return
        if host not in self._hosts:
            self._hosts.append(host)
        host._on_resource_state_changed(self, self._state == ResourceState.PENDING)

    def _notify_hosts(self) -> None:
        pending = self._state == ResourceState.PENDING
        for host in list(self._hosts):
            try:
                host._on_resource_state_changed(self, pending)
            except Exception as e:
                logger.error("[RESOURCE] Failed to notify suspense host: %s", e)


class ResourceControls(Generic[T]):
    """create_resource 返回的控制句柄（refetch / mutate / dispose）"""

    def __init__(self, resource: Resource[T]):
        self._resource = resource

    def refetch(self) -> None:
        self._resource.refetch()

    def mutate(self, value: T) -> None:
        self._resource.mutate(value)

    def dispose(self) -> None:
        self._resource.dispose()


def create_resource(
    fetcher: Callable[[Any], T],
    source: Optional[Callable[[], Any]] = None,
    initial: Optional[T] = None,
    scheduler: Optional[
        Callable[[Callable[[], Any], Callable[[Any], None], Callable[[BaseException], None]], None]
    ] = None,
    event_loop: Optional[Any] = None,
) -> Tuple[Resource[T], ResourceControls[T]]:
    """创建异步资源 - SolidJS 风格

    使用示例：
        # 无 source：创建时立即拉取
        data, controls = create_resource(fetch_todos)
        data()                 # 当前值（首次 pending 中为 None）
        data.loading()         # 是否加载中
        data.error()           # 最近异常（无则 None）
        controls.refetch()     # 重新拉取
        controls.mutate([...]) # 本地覆盖（乐观更新）

        # 带 source：source 变化自动重拉
        selected, set_selected = create_signal(1)
        detail, ctrl = create_resource(lambda id: fetch_detail(id), source=selected)

        # Suspense 内读取：pending 期间自动切换 fallback
        Suspense(
            fallback=lambda: Spinner(),
            child=lambda: TodoList(create_resource(fetch_todos)[0]),
        )

    Args:
        fetcher: 后台执行的数据获取函数，接收 source 当前值（无 source 时为 None）
        source: 可选 signal getter；变化时自动重拉并作为 fetcher 参数
        initial: 初始值（首次 pending 期间读取返回该值）
        scheduler: 可选调度器（submit(work, on_success, on_error)）；
                   默认经 run_in_background 在后台线程执行并回主线程写值
        event_loop: 可选目标事件循环（默认当前 Window 的事件循环；
                    无 Window 的测试/嵌入式场景可显式传入）

    Returns:
        (resource, controls) 元组
    """
    resource: Resource[T] = Resource(
        fetcher, source=source, initial=initial, scheduler=scheduler, event_loop=event_loop
    )
    return resource, ResourceControls(resource)


__all__ = [
    "Resource",
    "ResourceControls",
    "ResourceState",
    "create_resource",
    "suspense_scope",
]
