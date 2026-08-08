"""
UI组件核心
包含Component基类和BoxConstraints约束系统
"""

from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Dict, Optional, Sequence, Tuple, Union

from ..core.binding import bind
from ..core.current_window import get_current_window
from ..core.events import Event, EventType
from ..core.logger import logger
from ..core.reactive import is_reactive
from ..platform.rendering import IGraphicsContext
from ..platform.window import CursorType

if TYPE_CHECKING:
    from .window import Window


class BoxConstraints:
    """盒模型约束（Flutter 风格）"""

    def __init__(
        self,
        min_width: float = 0,
        max_width: float = float("inf"),
        min_height: float = 0,
        max_height: float = float("inf"),
    ):
        """
        Args:
            min_width: 最小宽度
            max_width: 最大宽度（float('inf') 表示无限制）
            min_height: 最小高度
            max_height: 最大高度（float('inf') 表示无限制）
        """
        self.min_width = min_width
        self.max_width = max_width
        self.min_height = min_height
        self.max_height = max_height

    def constrain(self, width: float, height: float) -> Tuple[float, float]:
        """根据约束限制尺寸"""
        constrained_width = max(self.min_width, min(width, self.max_width))
        constrained_height = max(self.min_height, min(height, self.max_height))
        return (constrained_width, constrained_height)

    def is_tight(self) -> bool:
        """是否是严格约束（min == max）"""
        return self.min_width == self.max_width and self.min_height == self.max_height

    @staticmethod
    def tight(width: float, height: float) -> "BoxConstraints":
        """创建严格约束"""
        return BoxConstraints(min_width=width, max_width=width, min_height=height, max_height=height)

    @staticmethod
    def loose(width: float, height: float) -> "BoxConstraints":
        """创建宽松约束"""
        return BoxConstraints(min_width=0, max_width=width, min_height=0, max_height=height)

    @staticmethod
    def expand() -> "BoxConstraints":
        """创建无限扩展约束"""
        return BoxConstraints(min_width=0, max_width=float("inf"), min_height=0, max_height=float("inf"))

    # ---- 便捷属性 ----

    @property
    def has_bounded_width(self) -> bool:
        """宽度是否有上界"""
        return self.max_width < float("inf")

    @property
    def has_bounded_height(self) -> bool:
        """高度是否有上界"""
        return self.max_height < float("inf")

    @property
    def has_tight_width(self) -> bool:
        """宽度是否为严格约束"""
        return self.min_width == self.max_width

    @property
    def has_tight_height(self) -> bool:
        """高度是否为严格约束"""
        return self.min_height == self.max_height

    @property
    def max_width_finite(self) -> float:
        """最大宽度（无限时返回 0）"""
        return self.max_width if self.max_width < float("inf") else 0

    @property
    def max_height_finite(self) -> float:
        """最大高度（无限时返回 0）"""
        return self.max_height if self.max_height < float("inf") else 0

    # ---- 约束变换方法 ----

    def tighten(self, width: float = None, height: float = None) -> "BoxConstraints":
        """将约束收紧为严格约束

        传入的值会同时设为 min 和 max，使该轴变为 tight。
        不传的轴保持原约束不变。

        Args:
            width: 要收紧的宽度值，None 表示不收紧
            height: 要收紧的高度值，None 表示不收紧

        Returns:
            新的 BoxConstraints
        """
        return BoxConstraints(
            min_width=width if width is not None else self.min_width,
            max_width=width if width is not None else self.max_width,
            min_height=height if height is not None else self.min_height,
            max_height=height if height is not None else self.max_height,
        )

    def loosen(self) -> "BoxConstraints":
        """放宽约束，将 min 设为 0

        Returns:
            新的 BoxConstraints，min_width 和 min_height 均为 0
        """
        return BoxConstraints(
            min_width=0,
            max_width=self.max_width,
            min_height=0,
            max_height=self.max_height,
        )

    def enforce(self, constraints: "BoxConstraints") -> "BoxConstraints":
        """用另一个约束对当前约束取交集

        先将当前约束限制在给定约束范围内，再应用给定约束的 min。

        Args:
            constraints: 要强制执行的约束

        Returns:
            新的 BoxConstraints
        """
        return BoxConstraints(
            min_width=constraints.min_width,
            max_width=max(constraints.min_width, min(self.max_width, constraints.max_width)),
            min_height=constraints.min_height,
            max_height=max(constraints.min_height, min(self.max_height, constraints.max_height)),
        )

    def deflate(self, left: float = 0, top: float = 0, right: float = 0, bottom: float = 0) -> "BoxConstraints":
        """缩小约束（减去边距）

        Args:
            left: 左侧缩减量
            top: 顶部缩减量
            right: 右侧缩减量
            bottom: 底部缩减量

        Returns:
            新的 BoxConstraints
        """
        return BoxConstraints(
            min_width=max(0, self.min_width - left - right),
            max_width=max(0, self.max_width - left - right),
            min_height=max(0, self.min_height - top - bottom),
            max_height=max(0, self.max_height - top - bottom),
        )

    def __repr__(self):
        return (
            f"BoxConstraints(min_w={self.min_width}, max_w={self.max_width}, "
            f"min_h={self.min_height}, max_h={self.max_height})"
        )


class Key:
    """
    组件标识键，用于在组件列表中区分同类型的不同实例

    类似 Flutter 的 Key 系统，当列表中存在多个相同类型的组件时，
    通过 Key 帮助框架识别哪个组件应该被复用、更新或重建。

    用法:
        Key('item_1')
        Text(text='A', key='item_a')
    """

    def __init__(self, value: str = None):
        """
        Args:
            value: 键值（None 表示未设置）
        """
        self._value = value
        self._key_type = "value"

    @property
    def value(self) -> Optional[str]:
        return self._value

    def __eq__(self, other):
        if not isinstance(other, Key):
            return False
        return self._key_type == other._key_type and self._value == other._value

    def __hash__(self):
        return hash((self._key_type, self._value))

    def __repr__(self):
        return f"Key({self._value!r})"


@dataclass
class ReactiveBinding:
    """响应式属性绑定的统一记录。

    将原先分散在 ``_reactive_binding_map`` / ``_reactive_subscriptions`` /
    ``_reactive_getter_map`` 三个数据结构中的同一逻辑关切合并为单一 dict 的值类型。

    Attributes:
        cleanup: 解绑时调用的清理函数（由 ``bind()`` 返回）。
        getter: 响应式值的 getter 函数（Signal/Computed getter），用于重建绑定。
    """

    cleanup: Callable[[], None]
    getter: Callable[[], object]


def _wrap_property_setter(cls, prop_name, prop_obj):
    original_fset = prop_obj.fset

    if getattr(original_fset, "_is_reactive_wrapped", False):
        return

    def wrapped_setter(self, value):
        if is_reactive(value):
            # 清理旧绑定（如果存在）
            if (old := self._reactive_bindings.pop(prop_name, None)) is not None:
                old.cleanup()

            cleanup = bind(self, **{prop_name: value})
            self._reactive_bindings[prop_name] = ReactiveBinding(cleanup=cleanup, getter=value)
        else:
            # 非响应式值：清理可能存在的旧绑定后直接赋值
            if (old := self._reactive_bindings.pop(prop_name, None)) is not None:
                old.cleanup()

            original_fset(self, value)

    wrapped_setter._is_reactive_wrapped = True
    wrapped_setter._original_fset = original_fset

    new_prop = property(prop_obj.fget, wrapped_setter, prop_obj.fdel, prop_obj.__doc__)
    setattr(cls, prop_name, new_prop)


class _RootDelegateHitTestMixin:
    """包装根组件（``_root``）的命中委托 mixin。

    Alert / Card 等"全部内容包装在 ``_root`` 子组件中"的组件共用：
    - ``find_component_at`` 直接委托 ``_root``（无 ``_root`` 时不可命中）
    - ``hit_test`` 基于绝对坐标矩形判定

    要求宿主类提供 ``_root`` 属性。
    """

    def find_component_at(self, x, y):
        if not self._root:
            return None
        return self._root.find_component_at(x, y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height


class _PressableMixin:
    """可点击组件交互 mixin（统一悬停/按下状态与光标反馈）。

    标准语义（对齐 Web/Flutter 惯例，消除各组件间的手写漂移）：
    - MOUSE_ENTER：enabled → ``_hovered=True`` + HAND 光标；disabled → NO 光标
    - MOUSE_LEAVE：重置 ``_hovered``/``_pressed`` + ARROW 光标
    - MOUSE_DOWN：命中（hit_test）且 enabled → ``_pressed=True``
    - MOUSE_UP：命中且 enabled 且 ``_pressed`` → 调用 ``_on_press_activated()``；随后重置 ``_pressed``

    宿主类需在 ``__init__`` 中调用 ``_setup_pressable()``（注册事件 + 初始化状态），
    并通过覆写 ``_on_press_activated()`` 实现点击行为。
    """

    def _setup_pressable(self, clear_focus_on_activate: bool = False):
        """注册按压交互事件并初始化状态（在 ``__init__`` 中调用）。

        Args:
            clear_focus_on_activate: 点击激活时是否清除窗口焦点（如 Button）
        """
        self._clear_focus_on_activate = clear_focus_on_activate
        self._hovered = False
        self._pressed = False
        self.on(EventType.MOUSE_ENTER, self._handle_press_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_press_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_press_down)
        self.on(EventType.MOUSE_UP, self._handle_press_up)

    def _handle_press_enter(self, event):
        if self.enabled:
            self._hovered = True
            self.set_cursor(CursorType.HAND)
            self.request_repaint()
        else:
            self.set_cursor(CursorType.NO)

    def _handle_press_leave(self, event):
        self._hovered = False
        self._pressed = False
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_press_down(self, event):
        if not self.enabled or not hasattr(event, "mouse") or not event.mouse:
            return
        if self.hit_test(event.mouse.x, event.mouse.y):
            self._pressed = True
            self.request_repaint()

    def _handle_press_up(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        if self.hit_test(event.mouse.x, event.mouse.y) and self.enabled and self._pressed:
            if self._clear_focus_on_activate:
                window = self.get_root_window()
                if window is not None:
                    window.focus_manager.clear_focus()
            self._on_press_activated()
        self._pressed = False
        self.request_repaint()

    def _on_press_activated(self):
        """点击激活钩子：子类覆写实现具体行为（默认空实现）。"""
        pass


class Component:
    """
    组件基类 - Flutter 风格布局系统
    """

    _reactive_props = set()
    # 显式标记：Window 子类重写为 True，用于替代 hasattr(x, 'focus_manager') 判别
    _is_window = False

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

        reactive_props = set()

        for name in dir(cls):
            if name.startswith("_"):
                continue

            attr = getattr(cls, name, None)
            if isinstance(attr, property) and attr.fset is not None:
                reactive_props.add(name)
                _wrap_property_setter(cls, name, attr)

        if hasattr(cls, "_reactive_props") and cls._reactive_props:
            reactive_props.update(cls._reactive_props)

        cls._reactive_props = reactive_props

    @classmethod
    def _wrap_own_properties(cls):
        for name in list(dir(cls)):
            if name.startswith("_"):
                continue
            attr = cls.__dict__.get(name)
            if isinstance(attr, property) and attr.fset is not None:
                _wrap_property_setter(cls, name, attr)

    def __init__(self, **kwargs):
        """
        Args:
            **kwargs: 基类参数，支持：
                - key: 组件标识键
                - id: 组件标识字符串
                - on_click: 点击事件回调
                - on_hover_enter: 鼠标移入事件回调
                - on_hover_leave: 鼠标移出事件回调
                - on_key_down: 键盘按下事件回调
                - on_key_up: 键盘释放事件回调
                - on_mouse_down: 鼠标按下事件回调
                - on_mouse_up: 鼠标释放事件回调
                - on_mouse_move: 鼠标移动事件回调
                - on_mouse_wheel: 鼠标滚轮事件回调
                - on_double_click: 双击事件回调
                - on_context_menu: 右键菜单事件回调
                - on_focus: 获得焦点事件回调
                - on_blur: 失去焦点事件回调
        """
        # 响应式属性绑定：{prop_name: ReactiveBinding(cleanup, getter)}
        self._reactive_bindings: Dict[str, ReactiveBinding] = {}
        # 生命周期副作用清理函数列表（由 create_effect 创建，非属性绑定）
        self._effect_cleanups: list = []

        self.parent = None

        self.offset_x: float = 0
        self.offset_y: float = 0
        self.width: float = 0
        self.height: float = 0
        self._visible = True
        self._enabled = True
        # 首选尺寸：None 表示自适应（由子组件/约束决定），数值表示固定尺寸
        self._preferred_width: Optional[float] = None
        self._preferred_height: Optional[float] = None
        self._children = []

        self.x: float = 0
        self.y: float = 0
        self._position_dirty: bool = True

        self._is_mounted = False

        self._event_callbacks = {}

        self._capture_callbacks = {}

        # ===== 标识 =====
        self.id: Optional[str] = kwargs.get("id", None)

        key_arg = kwargs.get("key", None)
        if key_arg is not None and not isinstance(key_arg, Key):
            key_arg = Key(str(key_arg))
        self._key: Optional[Key] = key_arg

        for prop_name, value in kwargs.items():
            if prop_name.startswith("on_") or prop_name in ("id", "key"):
                continue
            if hasattr(type(self), prop_name):
                prop = getattr(type(self), prop_name, None)
                if isinstance(prop, property) and prop.fset is not None:
                    setattr(self, prop_name, value)
                    continue
            raise ValueError(f"未知属性 {prop_name}")

        # ===== 常用事件回调 =====
        self.on_click: Optional[Callable] = kwargs.get("on_click", None)
        self.on_hover_enter: Optional[Callable] = kwargs.get("on_hover_enter", None)
        self.on_hover_leave: Optional[Callable] = kwargs.get("on_hover_leave", None)
        self.on_key_down: Optional[Callable] = kwargs.get("on_key_down", None)
        self.on_key_up: Optional[Callable] = kwargs.get("on_key_up", None)
        self.on_mouse_down: Optional[Callable] = kwargs.get("on_mouse_down", None)
        self.on_mouse_up: Optional[Callable] = kwargs.get("on_mouse_up", None)
        self.on_mouse_move: Optional[Callable] = kwargs.get("on_mouse_move", None)
        self.on_mouse_wheel: Optional[Callable] = kwargs.get("on_mouse_wheel", None)
        self.on_double_click: Optional[Callable] = kwargs.get("on_double_click", None)
        self.on_context_menu: Optional[Callable] = kwargs.get("on_context_menu", None)
        self.on_focus: Optional[Callable] = kwargs.get("on_focus", None)
        self.on_blur: Optional[Callable] = kwargs.get("on_blur", None)

        self._auto_register_convenience_callbacks()

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool):
        if self._visible == value:
            return
        self._visible = value
        self.request_layout()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        if self._enabled == value:
            return
        self._enabled = value
        self.request_repaint()

    @property
    def preferred_width(self) -> Optional[float]:
        """首选宽度（None 表示自适应，由子组件/约束决定）。

        所有需要指定固定宽度的组件（SizedBox/Container/Positioned 等）
        统一通过此属性设置，避免各组件自定义 fixed_width 模式。
        """
        return self._preferred_width

    @preferred_width.setter
    def preferred_width(self, value: Optional[float]):
        if self._preferred_width != value:
            self._preferred_width = value
            self.request_layout()

    @property
    def preferred_height(self) -> Optional[float]:
        """首选高度（None 表示自适应，由子组件/约束决定）。

        所有需要指定固定高度的组件（SizedBox/Container/Positioned 等）
        统一通过此属性设置，避免各组件自定义 fixed_height 模式。
        """
        return self._preferred_height

    @preferred_height.setter
    def preferred_height(self, value: Optional[float]):
        if self._preferred_height != value:
            self._preferred_height = value
            self.request_layout()

    @property
    def key(self) -> Optional["Key"]:
        return self._key

    @key.setter
    def key(self, value):
        if value is not None and not isinstance(value, Key):
            value = Key(str(value))
        self._key = value

    @property
    def children(self) -> list:
        """
        获取子组件列表（只读）

        ✅ 返回副本，防止外部直接修改
        如需添加/移除子组件，请使用 add_child() 和 remove_child()

        Returns:
            子组件列表的副本
        """
        return self._children.copy()

    @property
    def virtual_children(self) -> list:
        """
        获取虚拟子组件列表（可被子类重写）

        虚拟子组件是不在children列表中，但需要参与布局和事件处理的组件。
        例如：RouterView的current_component、TabView的当前激活tab等。

        Returns:
            虚拟子组件列表，默认为空
        """
        return []

    @property
    def all_children(self) -> list:
        """
        获取所有子组件（包括实际子组件和虚拟子组件）

        Returns:
            完整的子组件列表
        """
        # 性能优化：virtual_children 为空时避免 list 拼接分配
        virtual = self.virtual_children
        if not virtual:
            return self._children.copy()
        return self._children + virtual

    def get_window_manager(self):
        """
        获取平台窗口实例（通过父组件链查找）

        架构重构后：Window 不再持有 `wm`（WindowsWindowManager 已作为内部助手
        不对外暴露）。本方法返回根 Window 持有的 ``_platform_window``（IWindow 实现），
        供需要直接与平台窗口交互的组件使用（如 router_view 注册事件）。

        Returns:
            平台窗口实例（IWindow），如果找不到则返回 None
        """
        parent = self.parent
        while parent:
            if getattr(parent, "_is_window", False):
                return getattr(parent, "_platform_window", None)
            parent = parent.parent
        return None

    def get_router(self):
        """
        获取路由器实例（通过父组件链向上查找 RouterView）

        任何作为 RouterView 后代的组件都可以通过此方法获取路由器，
        无需在构造函数中接收 router 参数。类似 Vue 的 inject 机制。

        Returns:
            Router 实例，如果当前组件不在 RouterView 内则返回 None
        """
        from .router_view import RouterView  # 惰性导入，避免循环依赖

        node = self.parent
        while node:
            if isinstance(node, RouterView):
                return node.get_router()
            node = node.parent
        return None

    def get_root_window(self) -> "Window":
        """
        获取所属的 Window 实例

        单窗口架构下优先返回全局 ``get_current_window()`` 引用（O(1)），
        回退到父链遍历（兼容多窗口或测试场景中组件尚未注册的情况）。

        Returns:
            Window 实例，如果找不到则返回 None
        """
        if getattr(self, "_is_window", False):
            return self

        # 单窗口架构：优先使用全局引用
        if get_current_window() is not None:
            return get_current_window()

        # 回退到父链遍历
        parent = getattr(self, "parent", None)
        while parent:
            if getattr(parent, "_is_window", False):
                return parent
            parent = getattr(parent, "parent", None)

        return None

    def request_focus(self):
        if (window := self.get_root_window()) is not None:
            window.focus_manager.request_focus(self)

    @property
    def renderer(self):
        """获取渲染器实例（从所属 Window 获取）。

        子组件不再持有独立的 renderer 实例，统一通过父链查找 Window 获取。
        Window 作为根节点会重写此属性返回自身持有的 renderer。
        """
        if (window := self.get_root_window()) is not None:
            return window.renderer
        return None

    @contextmanager
    def measure_context(self):
        """获取文本测量上下文（自动管理生命周期）。

        封装"找窗口 + 创建/释放 measure context"流程，使组件层无需直接
        访问 Windows 句柄（hwnd）或 renderer 内部细节。

        找不到可用窗口时 yield None，由调用方走降级路径（与原行为一致）。

        用法::

            with self.measure_context() as ctx:
                if ctx:
                    widths = ctx.measure_text_cumulative(text, font)
                else:
                    widths = [...]  # 降级估算

        Yields:
            测量上下文对象，或 None（无可用窗口时）
        """
        window = self.get_root_window()
        if not (window and hasattr(window, "hwnd") and window.hwnd):
            yield None
            return
        hwnd = window.hwnd
        renderer = window.renderer
        context = renderer.create_measure_context(hwnd)
        try:
            yield context
        finally:
            renderer.release_measure_context(hwnd, context)

    def set_cursor(self, cursor_type: CursorType):
        """
        设置鼠标光标形状

        Args:
            cursor_type: 光标类型（CursorType 枚举）
                - CursorType.ARROW: 箭头（默认）
                - CursorType.IBEAM: 文本输入（I型光标）
                - CursorType.HAND: 手型（链接/按钮）
                - CursorType.WAIT: 等待（沙漏/转圈）
                - CursorType.CROSS: 十字光标
                - CursorType.SIZE_NS: 南北调整大小
                - CursorType.SIZE_WE: 东西调整大小
                - CursorType.SIZE_NWSE: 西北-东南调整大小
                - CursorType.SIZE_NESW: 东北-西南调整大小
                - CursorType.NO: 禁止（圆圈斜杠）
                - CursorType.MOVE: 移动（四向箭头）
        """
        root = self.get_root_window()
        if root and hasattr(root, "set_cursor"):
            root.set_cursor(cursor_type)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """
        Flutter 风格的布局方法 - 唯一的布局入口

        核心原则：
        1. Constraints go down - 父组件向下传递约束
        2. Sizes go up - 子组件向上返回尺寸
        3. Parent sets position - 父组件决定子组件位置

        布局流程：
        - 接收父组件的约束
        - 如果有子组件，为它们创建约束并调用它们的 layout()
        - 根据自身内容和子组件尺寸计算自己的大小
        - 设置 self.width 和 self.height
        - 返回 (width, height)

        Args:
            constraints: 父级传递的约束（min_width, max_width, min_height, max_height）

        Returns:
            (width, height) - 组件的实际尺寸

        Example:
            # 简单组件：直接根据约束设置尺寸
            def layout(self, constraints):
                self.width = min(100, constraints.max_width)
                self.height = 30
                return (self.width, self.height)

            # 容器组件：先布局子组件，再计算自己的尺寸
            def layout(self, constraints):
                for child in self.children:
                    child_layout = child.layout(child_constraints)
                # 根据子组件尺寸计算自己
                self.width = calculated_width
                self.height = calculated_height
                return (self.width, self.height)
        """
        # 默认实现：使用固定尺寸，受约束限制
        default_width = 100.0
        default_height = 30.0
        self.width, self.height = constraints.constrain(default_width, default_height)
        return (self.width, self.height)

    def _apply_preferred_size(self, constraints: BoxConstraints, round_result: bool = False) -> Tuple[float, float]:
        """叶子组件通用布局样板：在约束范围内钳制首选尺寸并返回。

        等价于：::

            pref_w, pref_h = self.get_preferred_size()
            self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
            self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
            return (self.width, self.height)

        Args:
            constraints: 父级传递的约束
            round_result: 是否将结果截断为 int（部分组件保持整数尺寸）

        Returns:
            (width, height) - 钳制后的实际尺寸
        """
        pref_w, pref_h = self.get_preferred_size()
        w = max(constraints.min_width, min(pref_w, constraints.max_width))
        h = max(constraints.min_height, min(pref_h, constraints.max_height))
        if round_result:
            w, h = int(w), int(h)
        self.width, self.height = w, h
        return (self.width, self.height)

    def set_bounds_internal(self, offset_x: float, offset_y: float, width: float, height: float):
        """内部设置位置和大小（不触发脏标记，用于布局引擎，使用浮点数坐标）。

        渲染采用局部坐标模型（render 内 translate(offset_x, offset_y)），
        此处无需同步绝对坐标；仅当 offset 变化或父级位置待重算时标记
        _position_dirty，由 get_absolute_position / update_absolute_position
        惰性重算 x/y。
        """
        offset_changed = (self.offset_x != offset_x or self.offset_y != offset_y)

        self.offset_x = offset_x
        self.offset_y = offset_y
        self.width = width
        self.height = height

        if offset_changed or (self.parent and self.parent._position_dirty):
            self._position_dirty = True

    def request_layout(self):
        """
        ✅ Flutter风格：请求重新布局

        当组件的布局属性（尺寸、边距等）发生变化时调用此方法。
        在Flutter中，这通过markNeedsLayout()实现。

        布局变化必然触发重绘，因此同时标记 _needs_layout 和请求重绘。
        """
        # ✅ 未挂载的组件（如 __init__ 阶段）不应触发重绘，避免无限循环
        if not getattr(self, "_is_mounted", False):
            return
        if (window := self.get_root_window()) and getattr(window, "hwnd", None):
            if getattr(window, "_painting", False):
                window._pending_repaint = True
                window._pending_needs_layout = True
                return
            window._needs_layout = True
            window.invalidate()

    def request_repaint(self):
        """
        ✅ Flutter风格：请求重绘

        当组件的视觉状态发生变化但布局不变时调用此方法。
        在Flutter中，这通过markNeedsPaint()实现。

        与 request_layout 的区别：仅触发重绘，不触发布局计算。
        适用于颜色变化、hover 状态等不影响尺寸的场景。

        Windows 会自动合并多次调用，在消息队列空闲时处理。

        重要：如果在绘制周期内调用（_painting=True），跳过 invalidate_rect，
        因为绘制已经在进行中，重复 invalidate 会导致紧循环（WM_PAINT 不断产生）。
        """
        # ✅ 未挂载的组件（如 __init__ 阶段）不应触发重绘，避免无限循环
        if not getattr(self, "_is_mounted", False):
            return
        if (window := self.get_root_window()) and getattr(window, "hwnd", None):
            if getattr(window, "_painting", False):
                window._pending_repaint = True
                return
            # 仅请求重绘，不设置 _needs_layout，避免不必要的布局计算
            window.invalidate()

    def on_timer(self, timer_id: int):
        """
        ✅ 定时器事件回调（默认空实现，子类可重写）

        当组件有自己的定时器时，Window会调用此方法。
        子类应该重写此方法来处理自己的定时器事件。

        Args:
            timer_id: 定时器ID
        """
        pass

    def render(self, context: IGraphicsContext):
        """渲染组件 - 子类实现

        局部坐标模型：render 在组件自身坐标系（左上角为原点）内绘制，
        框架会在调用前通过 paint() 完成 translate(offset_x, offset_y) 定位，
        组件内不得再做坐标平移（效果组件叠加的变换除外）。
        """
        pass

    def paint(self, context: IGraphicsContext):
        """框架级绘制入口：负责组件定位，render 只绘制局部坐标。

        渲染的唯一入口：save → translate(offset_x, offset_y) → render → restore。
        Window 与所有容器通过 child.paint() 递归绘制；可见性检查统一收敛于此。
        效果组件如需叠加变换，在 render 内完成即可（paint 的 restore 会兜底清除）。
        """
        if not self.visible:
            return
        context.save()
        context.translate(self.offset_x, self.offset_y)
        self.render(context)
        context.restore()

    # ==================== 生命周期方法 ====================

    def before_mount(self):
        """
        组件挂载前调用（可选重写）

        在组件添加到组件树但尚未显示时调用。
        适合用于：
        - 数据预加载/初始化
        - 参数验证
        - 资源预分配
        - 设置初始状态

        注意：此方法只会被调用一次，在 on_mount() 之前
        """
        pass

    def on_mount(self):
        """
        组件挂载时调用（可选重写）

        在组件首次添加到组件树并显示后调用。
        适合用于：
        - 启动定时器/动画
        - 建立外部连接（WebSocket、API等）
        - 注册全局事件监听
        - 初始化副作用

        注意：此方法只会被调用一次
        """
        pass

    def on_unmount(self):
        """
        组件卸载前调用（可选重写）

        在组件从组件树移除前调用。
        适合用于：
        - 停止定时器/动画
        - 断开外部连接
        - 取消全局事件监听
        - 清理副作用

        注意：cleanup()会自动调用此方法
        """
        pass

    def on_window_resize(self, new_width: int, new_height: int, old_width: int, old_height: int):
        """窗口尺寸变化时调用（可选重写）

        当窗口尺寸发生变化时，Window 会递归通知所有子组件。
        子类可重写此方法根据窗口尺寸做条件布局切换等响应式操作。

        Args:
            new_width: 新的窗口逻辑宽度
            new_height: 新的窗口逻辑高度
            old_width: 变化前的窗口逻辑宽度
            old_height: 变化前的窗口逻辑高度

        Example:
            class ResponsiveLayout(Component):
                def on_window_resize(self, new_w, new_h, old_w, old_h):
                    if new_w < 768:
                        self.switch_to_mobile_layout()
                    else:
                        self.switch_to_desktop_layout()
        """
        pass

    @staticmethod
    def convert_enum(value, enum_class):
        """
        通用的 Enum 转换方法

        将字符串或 Enum 值转换为指定的 Enum 类型。
        如果转换失败，抛出 ValueError 并列出所有可用的枚举值。

        Args:
            value: 要转换的值（可以是字符串或 Enum）
            enum_class: Enum 类

        Returns:
            转换后的 Enum 值

        Raises:
            ValueError: 如果值无法转换为对应的 Enum 类型

        Example:
            from tiny_gui.ui.enums import ComponentType

            # 字符串转 Enum
            text_type = Component.convert_enum("primary", ComponentType)

            # Enum 直接返回
            text_type = Component.convert_enum(ComponentType.PRIMARY, ComponentType)
        """
        if isinstance(value, enum_class):
            return value
        if isinstance(value, str):
            try:
                return enum_class(value)
            except (ValueError, AttributeError):
                pass
            try:
                return enum_class(value.lower())
            except (ValueError, AttributeError):
                pass
            try:
                return enum_class(value.lower().replace("-", "_"))
            except (ValueError, AttributeError):
                pass
        valid_values = [e.value for e in enum_class]
        raise ValueError(f"'{value}' 不是有效的 {enum_class.__name__} 值。 可用值: {valid_values}")

    def mount(self):
        """
        手动触发挂载生命周期

        通常在组件添加到窗口时由框架自动调用。
        如果需要手动控制，可以调用此方法。

        生命周期顺序：
        1. before_mount() - 挂载前（数据预加载、验证等）
        2. on_mount() - 挂载后（启动定时器、建立连接等）
        3. 递归挂载子组件
        """
        if not self._is_mounted:
            # 1. 调用挂载前钩子
            self.before_mount()

            # 2. 标记为已挂载
            self._is_mounted = True

            # 3. 调用挂载后钩子
            self.on_mount()

            # 4. 递归挂载子组件
            for child in self.all_children:
                if hasattr(child, "mount"):
                    child.mount()

    def unmount(self):
        """
        组件卸载时的统一清理入口

        这个方法会：
        1. 递归卸载子组件（如果已挂载）
        2. 调用 on_unmount() 钩子（如果已挂载）
        3. 清理响应式订阅（始终执行）
        4. 停止动画/定时器（始终执行）

        注意：这是组件销毁时的统一清理入口
        """
        # 1. 如果已挂载，递归卸载子组件并调用钩子
        if self._is_mounted:
            for child in self.all_children:
                if hasattr(child, "unmount"):
                    child.unmount()

            # 调用自身的卸载钩子
            self.on_unmount()
            self._is_mounted = False

            if (window := self.get_root_window()) is not None:
                fm = window.focus_manager
                if fm.get_mouse_capture() is self:
                    fm.release_mouse_capture(self)
                if fm.get_focused() is self:
                    fm.clear_focus()
                fm.unregister(self)

        # 2. 清理响应式订阅（始终执行，无论是否挂载）
        # 属性绑定清理
        for binding in self._reactive_bindings.values():
            try:
                binding.cleanup()
            except Exception as e:
                logger.warning("Error cleaning up reactive binding: %s", e)
        self._reactive_bindings.clear()
        # 生命周期副作用清理
        for cleanup in self._effect_cleanups:
            try:
                cleanup()
            except Exception as e:
                logger.warning("Error cleaning up effect: %s", e)
        self._effect_cleanups.clear()

        # 3. 停止动画/定时器（始终执行）
        if hasattr(self, "_stop_animation"):
            try:
                self._stop_animation()
            except Exception as e:
                logger.warning("Error stopping animation: %s", e)

    def create_effect(self, fn) -> callable:
        """
        ✅ 在组件内创建副作用，自动绑定到组件生命周期

        当组件销毁时，会自动清理由此方法创建的所有 effect。
        无需手动管理订阅列表，避免内存泄漏。

        Args:
            fn: 副作用函数，可以返回清理函数

        Returns:
            清理函数（也可以不保存，组件销毁时会自动清理）

        Example:
            class MyComponent(Component):
                def on_mount(self):
                    # 自动绑定到组件生命周期
                    self.create_effect(lambda: print(f"Count: {count()}"))
        """
        from ..core import create_effect

        cleanup = create_effect(fn)
        self._effect_cleanups.append(cleanup)
        return cleanup

    def handle_event(self, event: Event):
        """
        内部事件处理方法（由 Window 事件分发系统调用）

        根据 event.event_phase 调用对应阶段的回调：
        - CAPTURING_PHASE: 调用 _capture_callbacks
        - AT_TARGET / BUBBLING_PHASE: 调用 _event_callbacks

        与 Web addEventListener 行为一致：on() 注册的回调
        在目标阶段和冒泡阶段都会被调用。

        Args:
            event: 事件对象
        """
        event.current_target = self

        if event.event_phase == Event.CAPTURING_PHASE:
            callbacks = self._capture_callbacks.get(event.type)
        else:
            callbacks = self._event_callbacks.get(event.type)
        if callbacks:
            for cb in list(callbacks):
                try:
                    cb(event)
                except Exception as e:
                    logger.error("Error in event handler for %s: %s", type(self).__name__, e)

    def _auto_register_convenience_callbacks(self):
        if self.on_click:
            self.on(EventType.MOUSE_CLICK, lambda e: self._on_click_handler(e))
        if self.on_hover_enter:
            self.on(EventType.MOUSE_ENTER, lambda e: self._on_hover_enter_handler(e))
        if self.on_hover_leave:
            self.on(EventType.MOUSE_LEAVE, lambda e: self._on_hover_leave_handler(e))
        if self.on_key_down:
            self.on(EventType.KEY_DOWN, lambda e: self._on_key_down_handler(e))
        if self.on_key_up:
            self.on(EventType.KEY_UP, lambda e: self._on_key_up_handler(e))
        if self.on_focus:
            self.on(EventType.FOCUS_IN, lambda e: self._on_focus_handler(e))
        if self.on_blur:
            self.on(EventType.FOCUS_OUT, lambda e: self._on_blur_handler(e))
        if self.on_mouse_down:
            self.on(EventType.MOUSE_DOWN, lambda e: self._on_mouse_down_handler(e))
        if self.on_mouse_up:
            self.on(EventType.MOUSE_UP, lambda e: self._on_mouse_up_handler(e))
        if self.on_mouse_move:
            self.on(EventType.MOUSE_MOVE, lambda e: self._on_mouse_move_handler(e))
        if self.on_mouse_wheel:
            self.on(EventType.MOUSE_WHEEL, lambda e: self._on_mouse_wheel_handler(e))
        if self.on_double_click:
            self.on(EventType.MOUSE_DOUBLE_CLICK, lambda e: self._on_double_click_handler(e))
        if self.on_context_menu:
            self.on(EventType.CONTEXT_MENU, lambda e: self._on_context_menu_handler(e))

    def _on_click_handler(self, event):
        if self._enabled and self.on_click:
            self.on_click()

    def _on_hover_enter_handler(self, event):
        if self._enabled and self.on_hover_enter:
            self.on_hover_enter()

    def _on_hover_leave_handler(self, event):
        if self._enabled and self.on_hover_leave:
            self.on_hover_leave()

    def _on_key_down_handler(self, event):
        if self._enabled and self.on_key_down:
            self.on_key_down(event)

    def _on_key_up_handler(self, event):
        if self._enabled and self.on_key_up:
            self.on_key_up(event)

    def _on_focus_handler(self, event):
        if self._enabled and self.on_focus:
            self.on_focus()

    def _on_blur_handler(self, event):
        if self._enabled and self.on_blur:
            self.on_blur()

    def _on_mouse_down_handler(self, event):
        if self._enabled and self.on_mouse_down:
            self.on_mouse_down(event)

    def _on_mouse_up_handler(self, event):
        if self._enabled and self.on_mouse_up:
            self.on_mouse_up(event)

    def _on_mouse_move_handler(self, event):
        if self._enabled and self.on_mouse_move:
            self.on_mouse_move(event)

    def _on_mouse_wheel_handler(self, event):
        if self._enabled and self.on_mouse_wheel:
            self.on_mouse_wheel(event)

    def _on_double_click_handler(self, event):
        if self._enabled and self.on_double_click:
            self.on_double_click(event)

    def _on_context_menu_handler(self, event):
        if self._enabled and self.on_context_menu:
            self.on_context_menu(event)

    def on(
        self,
        event_type: Union["EventType", Sequence["EventType"]],
        callback: Callable[[Event], None],
        capture: bool = False,
    ):
        """
        注册事件监听器（与 Web addEventListener 行为一致，支持同一事件多个监听器）

        默认注册的回调在目标阶段（AT_TARGET）和冒泡阶段（BUBBLING_PHASE）都会被调用。
        设置 capture=True 时，回调只在捕获阶段（CAPTURING_PHASE）被调用。

        同一组件对同一事件类型可以注册多个回调，按注册顺序依次触发，互不覆盖。

        Args:
            event_type: 事件类型，支持单个类型或类型序列
            callback: 回调函数，接收Event对象
            capture: 是否在捕获阶段触发（默认 False，与 Web addEventListener 一致）
                     调用 event.stop_propagation() 可阻止事件继续传播

        Example:
            # 目标+冒泡阶段（默认，与 Web addEventListener 一致）
            component.on(EventType.MOUSE_DOWN, self._on_click)

            # 捕获阶段
            component.on(EventType.MOUSE_DOWN, self._on_click_capture, capture=True)

            # 同一事件多个监听器（不会互相覆盖）
            component.on(EventType.MOUSE_DOWN, handler_a)
            component.on(EventType.MOUSE_DOWN, handler_b)
        """
        target = self._capture_callbacks if capture else self._event_callbacks
        if isinstance(event_type, Sequence):
            for et in event_type:
                target.setdefault(et, []).append(callback)
        else:
            target.setdefault(event_type, []).append(callback)

    def off(self, event_type: Union["EventType", Sequence["EventType"]], callback: Callable = None, capture: bool = False):
        """
        移除事件监听器

        Args:
            event_type: 事件类型，支持单个类型或类型序列
            callback: 要移除的特定回调；None 时移除该事件类型的全部回调
            capture: 是否移除捕获阶段的监听器（默认 False）
        """
        target = self._capture_callbacks if capture else self._event_callbacks
        if isinstance(event_type, Sequence):
            for et in event_type:
                self._off_single(target, et, callback)
        else:
            self._off_single(target, event_type, callback)

    @staticmethod
    def _off_single(target: dict, event_type: "EventType", callback: Callable = None):
        if callback is None:
            target.pop(event_type, None)
            return
        callbacks = target.get(event_type)
        if not callbacks:
            return
        try:
            callbacks.remove(callback)
        except ValueError:
            pass
        if not callbacks:
            target.pop(event_type, None)

    def find_component_at(self, x: float, y: float) -> Optional["Component"]:
        if not self.visible or not self.contains_point(x, y):
            return None

        # 性能优化：避免每次 mousemove 都拼接 all_children 列表。
        # 大多数组件 virtual_children 为空，直接遍历 _children 即可。
        virtual = self.virtual_children
        if virtual:
            children = self._children + virtual
        else:
            children = self._children

        for child in reversed(children):
            child_x = x - child.offset_x
            child_y = y - child.offset_y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def contains_point(self, x: float, y: float) -> bool:
        """检查点是否在组件内（使用局部坐标系，支持浮点数坐标）"""
        return 0 <= x <= self.width and 0 <= y <= self.height

    def get_absolute_position(self) -> Tuple[float, float]:
        """
        获取组件的绝对位置（相对于窗口客户区）

        Returns:
            (x, y) 绝对坐标（浮点数）
        """
        if not self._position_dirty:
            return (self.x, self.y)

        abs_x: float = self.offset_x
        abs_y: float = self.offset_y
        parent = self.parent
        while parent:
            abs_x += parent.offset_x
            abs_y += parent.offset_y
            parent = parent.parent

        self.x = abs_x
        self.y = abs_y
        self._position_dirty = False

        return (abs_x, abs_y)

    def update_absolute_position(self, force: bool = False):
        """
        强制更新绝对坐标缓存

        在布局完成后调用，确保所有组件的绝对坐标都是最新的。
        通常由Window或根容器在布局阶段结束后调用。

        性能优化：利用 _position_dirty 剪枝，跳过位置未变的整个子树。
        set_bounds_internal 在 offset 变化时标记 dirty，确保变更不会被跳过。
        若自身位置变化，强制标记子组件 dirty（子组件的绝对坐标依赖父坐标）。

        注意：滚动容器的偏移已在 set_bounds_internal 时烤进子组件的 offset，
        此处直接用 `parent.x + offset_x` 即可，无需额外的滚动偏移修正。

        Args:
            force: 强制遍历整个子树。布局后根节点调用时应传 True，因为布局过程中
                set_bounds_internal 的 dirty 标记时机无法覆盖所有情况（例如子组件
                offset 未变但其父组件位置变化的场景），强制遍历可确保整棵树的绝对
                坐标与最新布局一致。targeted 调用（如滚动）可保持 False 以利用剪枝。
        """
        if not force and not self._position_dirty:
            return  # 位置已正确，跳过整个子树

        old_x, old_y = self.x, self.y

        if self.parent:
            self.x = self.parent.x + self.offset_x
            self.y = self.parent.y + self.offset_y
        else:
            self.x = self.offset_x
            self.y = self.offset_y

        self._position_dirty = False

        # 若位置变化，强制子组件重算（set_bounds_internal 可能已将它们标记为非脏，
        # 但那是基于旧的父坐标）
        position_changed = (self.x != old_x or self.y != old_y)
        if position_changed:
            virtual = self.virtual_children
            for child in self._children:
                child._position_dirty = True
            if virtual:
                for child in virtual:
                    child._position_dirty = True

        # 递归到子组件（子组件通过自身的 _position_dirty 剪枝）
        virtual = self.virtual_children
        for child in self._children:
            child.update_absolute_position(force=force)
        if virtual:
            for child in virtual:
                child.update_absolute_position(force=force)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        """
        ✅ 命中测试：检查鼠标是否在该组件范围内

        Args:
            window_mouse_x: 鼠标X坐标（相对于窗口客户区）
            window_mouse_y: 鼠标Y坐标（相对于窗口客户区）

        Returns:
            True 如果鼠标在组件范围内，否则 False
        """
        # 确保绝对坐标是最新的
        if self._position_dirty:
            self.get_absolute_position()

        return self.x <= window_mouse_x < self.x + self.width and self.y <= window_mouse_y < self.y + self.height

    def add_child(self, child: "Component"):
        child.parent = self
        self._children.append(child)

    def remove_child(self, child: "Component"):
        if child in self._children:
            if hasattr(child, "unmount") and getattr(child, "_is_mounted", False):
                child.unmount()
            self._children.remove(child)
            child.parent = None

    def clear_children(self):
        """
        清空所有子组件

        ✅ 会正确清理每个子组件的生命周期和 parent 引用
        """
        for child in self._children:
            # ✅ 如果子组件已挂载，先调用unmount生命周期
            if hasattr(child, "unmount") and getattr(child, "_is_mounted", False):
                child.unmount()
            # 清理parent引用
            child.parent = None
        self._children.clear()

    def insert_child(self, index: int, child: "Component"):
        """
        在指定位置插入子组件

        Args:
            index: 插入位置索引（支持负数索引）
            child: 要插入的子组件
        """
        child.parent = self
        self._children.insert(index, child)

    def remove_child_at(self, index: int) -> "Component":
        """
        按索引移除子组件

        Args:
            index: 要移除的子组件的索引（支持负数索引）

        Returns:
            被移除的子组件
        """
        child = self._children[index]
        if hasattr(child, "unmount") and getattr(child, "_is_mounted", False):
            child.unmount()
        del self._children[index]
        child.parent = None
        return child

    def replace_child(self, old_child: "Component", new_child: "Component"):
        """
        替换子组件：用 new_child 替换 old_child

        Args:
            old_child: 要被替换的旧子组件
            new_child: 要替换上去的新子组件
        """
        index = self._children.index(old_child)
        if hasattr(old_child, "unmount") and getattr(old_child, "_is_mounted", False):
            old_child.unmount()
        old_child.parent = None

        new_child.parent = self
        self._children[index] = new_child

    def swap_children(self, i: int, j: int):
        """
        交换两个子组件的位置

        Args:
            i: 第一个子组件的索引（支持负数索引）
            j: 第二个子组件的索引（支持负数索引）
        """
        self._children[i], self._children[j] = self._children[j], self._children[i]


Component._wrap_own_properties()
