"""
UI组件核心
包含Component基类和BoxConstraints约束系统
"""

from typing import List, Optional, Tuple, Callable, Any, Dict

from ..platform import PlatformRenderer, PlatformWindowManager
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
from ..platform.events import Event, EventType
from ..platform.cursor import CursorType


class BoxConstraints:
    """盒模型约束（Flutter 风格）"""

    def __init__(self, min_width: float = 0, max_width: float = float('inf'),
                 min_height: float = 0, max_height: float = float('inf')):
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
        return (self.min_width == self.max_width and
                self.min_height == self.max_height)

    @staticmethod
    def tight(width: float, height: float) -> 'BoxConstraints':
        """创建严格约束"""
        return BoxConstraints(
            min_width=width, max_width=width,
            min_height=height, max_height=height
        )

    @staticmethod
    def loose(width: float, height: float) -> 'BoxConstraints':
        """创建宽松约束"""
        return BoxConstraints(
            min_width=0, max_width=width,
            min_height=0, max_height=height
        )

    @staticmethod
    def expand() -> 'BoxConstraints':
        """创建无限扩展约束"""
        return BoxConstraints(
            min_width=0, max_width=float('inf'),
            min_height=0, max_height=float('inf')
        )


class Component:
    """组件基类"""

    # 全局脏组件集合（用于批量更新）
    _dirty_components = set()
    _layout_update_scheduled = False
    
    # ✅ 全局需要重绘的窗口集合（用于批量重绘）
    _dirty_windows = set()
    
    # ✅ 重绘调度标记（防止重复调度）
    _repaint_scheduled = set()  # 存储已经调度重绘的窗口 hwnd

    # ✅ 响应式属性白名单（自动检测 + 手动扩展）
    # 框架会自动扫描子类中带有 @property.setter 的属性
    # 子类可以通过重写此集合来添加额外的响应式属性
    _reactive_props = set()

    def __init_subclass__(cls, **kwargs):
        """
        当子类被创建时自动调用，扫描并注册带有 setter 的 property
        
        这个方法会在每个 Component 子类定义时自动执行，无需手动调用。
        """
        super().__init_subclass__(**kwargs)
        
        # 自动检测所有带有 setter 的 property
        reactive_props = set()
        
        for name in dir(cls):
            # 跳过私有属性和特殊方法
            if name.startswith('_'):
                continue
            
            attr = getattr(cls, name, None)
            if isinstance(attr, property) and attr.fset is not None:
                # 这是一个有 setter 的 property，标记为响应式
                reactive_props.add(name)
        
        # 合并子类手动声明的 _reactive_props
        if hasattr(cls, '_reactive_props') and cls._reactive_props:
            reactive_props.update(cls._reactive_props)
        
        # 设置最终的响应式属性集合
        cls._reactive_props = reactive_props

    def __init__(self, renderer=None, **kwargs):
        self.x: float = 0
        self.y: float = 0
        self.width: float = 0
        self.height: float = 0
        self.visible = True
        self.enabled = True
        self.parent = None
        self._children = []  # ✅ 私有属性，防止外部直接修改
        # 使用平台渲染器（依赖注入）
        self.renderer = renderer or PlatformRenderer()

        # 布局相关
        self.padding = kwargs.get('padding', 10)
        self.spacing = kwargs.get('spacing', 10)

        # ✅ 缓存的绝对坐标（相对于窗口客户区），布局后自动更新
        self._absolute_x: float = 0
        self._absolute_y: float = 0
        self._absolute_dirty: bool = True  # 标记绝对坐标是否需要重新计算

        # 布局脏标记 - 需要重新计算布局时为 True
        self._layout_dirty = False

        # 生命周期状态
        self._is_mounted = False  # 是否已挂载

        # 事件回调字典 {event_type: callback}
        self._event_callbacks = {}
        
        # ✅ 响应式订阅清理函数列表（自动管理）
        self._reactive_subscriptions = []
        
        # ✅ 根窗口缓存（避免每次递归查找）
        self._root_window = None
        
        # ===== 新增：标识与元数据 =====
        self.id: Optional[str] = kwargs.get('id', None)  # 唯一标识符
        self.name: Optional[str] = kwargs.get('name', None)  # 组件名称（用于调试）
        
        # ===== 新增：样式相关 =====
        self.opacity: float = kwargs.get('opacity', 1.0)  # 透明度 (0.0-1.0)
        self.rotation: float = kwargs.get('rotation', 0.0)  # 旋转角度（弧度）
        self.scale_x: float = kwargs.get('scale_x', 1.0)  # X轴缩放
        self.scale_y: float = kwargs.get('scale_y', 1.0)  # Y轴缩放
        
        # ===== 新增：辅助功能 =====
        self.tooltip: Optional[str] = kwargs.get('tooltip', None)  # 提示文本
        self.tab_index: Optional[int] = kwargs.get('tab_index', None)  # Tab键顺序
        self.accessible_label: Optional[str] = kwargs.get('accessible_label', None)  # 无障碍标签
        
        # ===== 新增：布局增强 =====
        self.min_width: Optional[float] = kwargs.get('min_width', None)
        self.max_width: Optional[float] = kwargs.get('max_width', None)
        self.min_height: Optional[float] = kwargs.get('min_height', None)
        self.max_height: Optional[float] = kwargs.get('max_height', None)
        
        # ===== 新增：Z轴层级 =====
        self.z_index: int = kwargs.get('z_index', 0)
        
        # ===== 新增：自定义数据（类似 data-*）=====
        self.data: Dict[str, Any] = kwargs.get('data', {})
        
        # ===== 新增：常用事件回调 =====
        self.on_click: Optional[Callable] = kwargs.get('on_click', None)
        self.on_hover_enter: Optional[Callable] = kwargs.get('on_hover_enter', None)
        self.on_hover_leave: Optional[Callable] = kwargs.get('on_hover_leave', None)
        self.on_focus: Optional[Callable] = kwargs.get('on_focus', None)
        self.on_blur: Optional[Callable] = kwargs.get('on_blur', None)
        self.on_key_down: Optional[Callable] = kwargs.get('on_key_down', None)
        self.on_key_up: Optional[Callable] = kwargs.get('on_key_up', None)
        
        # ✅ 自动设置响应式属性订阅
        self._setup_reactive_subscriptions(kwargs)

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
        return self._children + self.virtual_children

    def get_window_manager(self):
        """
        获取窗口管理器（通过父组件链查找）

        Returns:
            窗口管理器实例，如果找不到则返回 None
        """
        parent = self.parent
        while parent:
            if hasattr(parent, 'wm'):
                return parent.wm
            parent = parent.parent
        return None

    def get_root_window(self):
        """
        获取所属的 Window 实例
        
        ✅ 优化：使用缓存，避免每次递归查找
        - 第一次调用时递归查找并缓存
        - 后续调用直接返回缓存值
        - 当parent变化时自动更新缓存

        Returns:
            Window 实例，如果找不到则返回 None
        """
        # ✅ 如果有缓存，直接返回
        if self._root_window is not None:
            return self._root_window
        
        # 递归查找并缓存
        parent = self.parent
        while parent:
            if hasattr(parent, 'focus_manager'):
                # 找到窗口，缓存结果
                self._root_window = parent
                return parent
            parent = parent.parent
        
        # 没找到，缓存None
        self._root_window = None
        return None

    def request_focus(self):
        """
        便捷方法：直接向所属窗口请求焦点
        """
        window = self.get_root_window()
        if window and hasattr(window, 'focus_manager'):
            window.focus_manager.request_focus(self)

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
        wm = self.get_window_manager()
        if not wm:
            return

        # ✅ 向上遍历找到有 hwnd 的祖先组件
        ancestor = self.parent
        while ancestor and not hasattr(ancestor, 'hwnd'):
            ancestor = ancestor.parent

        if ancestor and hasattr(ancestor, 'hwnd'):
            wm.set_cursor(ancestor.hwnd, cursor_type)

    def get_preferred_size(self) -> Tuple[float, float]:
        """获取首选大小 (width, height)"""
        return (100.0, 30.0)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """
        Flutter 风格的布局方法

        Args:
            constraints: 父级传递的约束

        Returns:
            (width, height) - 组件的实际尺寸（浮点数）
        """
        # 默认实现：使用首选大小，但受约束限制
        pref_width, pref_height = self.get_preferred_size()
        return constraints.constrain(pref_width, pref_height)

    def set_bounds(self, x: float, y: float, width: float, height: float):
        """设置位置和大小（使用浮点数坐标）"""
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        # 标记布局需要重新计算
        self.mark_layout_dirty()

    def set_bounds_internal(self, x: float, y: float, width: float, height: float):
        """内部设置位置和大小（不触发脏标记，用于布局引擎，使用浮点数坐标）"""
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        
        # ✅ 关键优化：在设置边界的同时，立即更新绝对坐标缓存
        # 这样命中测试可以直接使用最新数据，无需额外遍历
        if self.parent:
            # 如果父组件的绝对坐标已缓存，则直接累加
            if not self.parent._absolute_dirty:
                self._absolute_x = self.parent._absolute_x + x
                self._absolute_y = self.parent._absolute_y + y
                self._absolute_dirty = False
            else:
                # 如果父组件也没缓存，标记自己为脏，等待后续统一更新
                self._absolute_dirty = True
        else:
            # 根组件的绝对坐标就是 (0, 0)
            self._absolute_x = x
            self._absolute_y = y
            self._absolute_dirty = False

    def mark_layout_dirty(self):
        """标记布局为脏（需要重新计算）- 延迟到下一帧批量处理"""
        if not self._layout_dirty:
            self._layout_dirty = True
            # 添加到全局脏组件集合
            Component._dirty_components.add(self)

            # 递归标记所有父组件
            if self.parent:
                self.parent.mark_layout_dirty()

    def on_timer(self, timer_id: int):
        """
        ✅ 定时器事件回调（默认空实现，子类可重写）

        当组件有自己的定时器时，Window会调用此方法。
        子类应该重写此方法来处理自己的定时器事件。

        Args:
            timer_id: 定时器ID
        """
        pass

    def measure_with_context(self, context):
        """
        ✅ 文本测量回调（默认空实现，子类可重写）

        在渲染前，Window会调用此方法让组件测量文本尺寸。
        需要文本测量的组件（Text、Button、Tag等）应该重写此方法。

        Args:
            context: 绘图上下文
        """
        pass

    @classmethod
    def flush_layout_updates(cls):
        """
        批量更新所有脏组件的布局（在渲染前调用）

        这个方法应该在每个绘制帧开始时调用，一次性处理所有布局变化。
        这样可以避免在同一帧内多次重复计算布局。
        """
        if not cls._dirty_components:
            return

        # ✅ 性能统计：记录布局开始时间
        import time
        layout_start = time.perf_counter()
        
        # 复制并清空脏组件集合
        dirty = cls._dirty_components.copy()
        cls._dirty_components.clear()

        # 按层级排序（先更新父组件，再更新子组件）
        # 这样可以确保父组件的尺寸确定后，子组件才能正确布局
        sorted_components = sorted(
            dirty, key=lambda c: cls._get_component_depth(c))

        # 批量更新布局
        layouted_count = 0
        for component in sorted_components:
            if component._layout_dirty and hasattr(component, 'layout'):
                # ✅ 优先使用pending_constraints（由父组件设置）
                if hasattr(component, '_pending_constraints') and component._pending_constraints:
                    constraints = component._pending_constraints
                    component._pending_constraints = None  # 清除pending约束
                # 【关键】使用宽松约束，但如果组件尺寸为0，使用无限扩展约束
                elif component.width == 0 and component.height == 0:
                    constraints = BoxConstraints.expand()
                else:
                    constraints = BoxConstraints.loose(
                        component.width, component.height)

                width, height = component.layout(constraints)
                # 【关键】设置组件自身的尺寸
                component.width = width
                component.height = height
                component._layout_dirty = False
                layouted_count += 1
        
        # ✅ 性能统计：记录布局耗时
        layout_time = (time.perf_counter() - layout_start) * 1000
        
        # 尝试获取窗口的性能统计实例
        for component in sorted_components:
            window = component.get_root_window()
            if window and hasattr(window, 'perf_stats'):
                window.perf_stats.record_layout(layout_time, layouted_count)
                break

    @staticmethod
    def _get_component_depth(component: 'Component') -> int:
        """计算组件的层级深度（根组件为0）"""
        depth = 0
        parent = component.parent
        while parent:
            depth += 1
            parent = parent.parent
        return depth

    def render(self, context: IGraphicsContext):
        """渲染组件 - 子类实现"""
        pass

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

    @staticmethod
    def convert_enum(value, enum_class, default):
        """
        通用的 Enum 转换方法

        将字符串或 Enum 值转换为指定的 Enum 类型。
        如果转换失败，返回默认值并打印警告。

        Args:
            value: 要转换的值（可以是字符串或 Enum）
            enum_class: Enum 类
            default: 默认值（Enum 实例）

        Returns:
            转换后的 Enum 值

        Example:
            from tiny_gui.theme import ComponentType, ComponentSize

            # 字符串转 Enum
            text_type = Component.convert_enum("primary", ComponentType, ComponentType.DEFAULT)

            # Enum 直接返回
            size = Component.convert_enum(ComponentSize.LARGE, ComponentSize, ComponentSize.DEFAULT)
        """
        if isinstance(value, str):
            try:
                return enum_class(value.lower())
            except (ValueError, AttributeError):
                return default
        return value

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
                if hasattr(child, 'mount'):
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
                if hasattr(child, 'unmount'):
                    child.unmount()

            # 调用自身的卸载钩子
            self.on_unmount()
            self._is_mounted = False
        
        # 2. 清理响应式订阅（始终执行，无论是否挂载）
        for subscription in self._reactive_subscriptions:
            try:
                subscription()  # 调用清理函数
            except Exception as e:
                print(f"Warning: Error cleaning up reactive subscription: {e}")
        # 清空订阅列表
        self._reactive_subscriptions.clear()
        
        # 3. 停止动画/定时器（始终执行）
        if hasattr(self, 'stop_animation'):
            try:
                self.stop_animation()
            except Exception as e:
                print(f"Warning: Error stopping animation: {e}")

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
        self._reactive_subscriptions.append(cleanup)
        return cleanup
    
    def _setup_reactive_subscriptions(self, kwargs):
        """
        ✅ 只在初始化时检查并订阅响应式属性
        
        这个方法会在 __init__ 中被调用，扫描所有传入的参数：
        - 如果是响应式值（Signal/Computed getter），自动创建 effect 订阅
        - 如果不是响应式值，直接通过 setter 赋值
        
        注意：
        - 只支持初始化时的响应式订阅
        - 不支持运行时动态切换（如需切换，应重新创建组件）
        - 事件处理器（on_ 开头）不会被当作普通属性处理
        
        Args:
            kwargs: 构造函数传入的关键字参数
        """
        from ..core.reactive import is_reactive
        
        for prop_name, value in kwargs.items():
            # 跳过事件处理器（以 on_ 开头的参数）
            if prop_name.startswith('on_'):
                setattr(self, prop_name, value)
                continue
            
            # 获取类属性
            attr = getattr(self.__class__, prop_name, None)
            
            # 如果不是带 setter 的 property，直接设置
            if not (isinstance(attr, property) and attr.fset is not None):
                setattr(self, prop_name, value)
                continue
            
            # 是 property，检查是否是响应式
            if is_reactive(value):
                # 响应式值：创建订阅
                self._subscribe_prop(prop_name, value)
            else:
                # 非响应式值：直接赋值
                setattr(self, prop_name, value)
    
    def _subscribe_prop(self, prop_name: str, getter):
        """
        ✅ 为属性创建响应式订阅
        
        创建一个 effect，当响应式数据变化时自动调用 setter 更新属性值。
        
        Args:
            prop_name: 属性名称
            getter: 响应式 getter 函数（Signal 或 Computed）
        """
        from ..core.reactive import create_effect
        
        # 设置初始值
        setattr(self, prop_name, getter())
        
        # 创建 effect，数据变化时自动调用 setter
        def update():
            setattr(self, prop_name, getter())
        
        cleanup = create_effect(update)
        self._reactive_subscriptions.append(cleanup)
    

    def calculate_layout(self):
        """计算布局 - 子类实现"""
        pass

    def handle_event(self, event: Event):
        """
        处理事件（目标阶段）

        Web 标准：组件只处理自己的目标阶段事件，冒泡由 Window 控制

        Args:
            event: 事件对象
        """
        # 设置当前目标
        event.current_target = self

        # 调用组件自己的事件处理器
        if event.type in self._event_callbacks:
            try:
                self._event_callbacks[event.type](event)
            except Exception as e:
                print(f"Error in event handler for {event.type}: {e}")

        # ✅ 注意：不再自动向上冒泡，冒泡由 Window._dispatch_bubbling 控制

    def on(self, event_type: EventType, callback: Callable[[Event], None]):
        """
        注册事件监听器

        Args:
            event_type: 事件类型
            callback: 回调函数，接收Event对象
        """
        self._event_callbacks[event_type] = callback

    def off(self, event_type: EventType):
        """
        移除事件监听器

        Args:
            event_type: 事件类型
        """
        if event_type in self._event_callbacks:
            del self._event_callbacks[event_type]

    def find_component_at(self, x: float, y: float) -> Optional['Component']:
        """
        查找包含指定坐标的子组件（从后往前，顶层优先）

        Args:
            x: X坐标（相对于本组件，浮点数）
            y: Y坐标（相对于本组件，浮点数）

        Returns:
            找到的组件，如果没有则返回None
        """
        if not self.visible or not self.contains_point(x, y):
            return None

        # 如果是容器，确保布局已更新
        if self.children and hasattr(self, 'layout'):
            # 如果布局是脏的，立即更新（事件处理需要准确的布局信息）
            if self._layout_dirty:
                # 【关键】如果尺寸为0，使用扩展约束
                if self.width == 0 and self.height == 0:
                    constraints = BoxConstraints.expand()
                else:
                    constraints = BoxConstraints.loose(self.width, self.height)

                width, height = self.layout(constraints)
                self.width = width
                self.height = height
                self._layout_dirty = False

        # 先检查子组件（从后往前，顶层优先）
        for child in reversed(self.all_children):
            # 转换坐标到子组件的局部坐标系
            # x, y 是相对于 self 的坐标
            # child.x, child.y 也是相对于 self 的坐标
            # 所以要转换为相对于 child 的坐标，直接减去 child 的位置
            child_x = x - child.x
            child_y = y - child.y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result

        # 如果没有子组件匹配，返回自己
        return self

    def contains_point(self, x: float, y: float) -> bool:
        """检查点是否在组件内（使用局部坐标系，支持浮点数坐标）"""
        return (0 <= x <= self.width and
                0 <= y <= self.height)

    def get_absolute_position(self) -> Tuple[float, float]:
        """
        获取组件的绝对位置（相对于窗口客户区）

        ✅ 使用缓存机制，避免每次都遍历父节点链

        Returns:
            (x, y) 绝对坐标（浮点数）
        """
        # 如果缓存有效，直接返回
        if not self._absolute_dirty:
            return (self._absolute_x, self._absolute_y)

        # 计算绝对坐标
        abs_x: float = self.x
        abs_y: float = self.y
        parent = self.parent
        while parent:
            abs_x += parent.x
            abs_y += parent.y
            parent = parent.parent

        # 缓存结果
        self._absolute_x = abs_x
        self._absolute_y = abs_y
        self._absolute_dirty = False

        return (abs_x, abs_y)

    def update_absolute_position(self):
        """
        ✅ 强制更新绝对坐标缓存

        在布局完成后调用，确保所有组件的绝对坐标都是最新的。
        通常由Window或根容器在布局阶段结束后调用。
        """
        # 重新计算自己的绝对坐标
        abs_x: float = self.x
        abs_y: float = self.y
        parent = self.parent
        while parent:
            abs_x += parent.x
            abs_y += parent.y
            parent = parent.parent

        self._absolute_x = abs_x
        self._absolute_y = abs_y
        self._absolute_dirty = False

        # 递归更新所有子组件
        for child in self.children:
            child.update_absolute_position()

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
        if self._absolute_dirty:
            self.get_absolute_position()

        return (self._absolute_x <= window_mouse_x < self._absolute_x + self.width and
                self._absolute_y <= window_mouse_y < self._absolute_y + self.height)

    def _trigger_repaint(self):
        """触发窗口重绘 - 使用渲染器抽象接口
        
        ✅ 优化：不立即重绘，而是标记窗口为脏，在下一帧统一处理
        这样可以避免一帧内多次重绘，提高性能
        """
        # ✅ 使用 get_root_window() 简化代码
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            hwnd = window.hwnd
            
            # ✅ 如果这个窗口已经调度了重绘，直接返回（避免重复调用）
            if hwnd in Component._repaint_scheduled:
                return
            
            # 将窗口添加到脏窗口集合
            Component._dirty_windows.add(window)
            Component._repaint_scheduled.add(hwnd)
            
            # ✅ 调度布局更新（如果还没有调度）
            if not Component._layout_update_scheduled:
                Component._layout_update_scheduled = True
            
            # 请求 Windows 发送 WM_PAINT 消息
            # Windows 会自动合并多个 invalidate_rect 调用，在消息队列空闲时处理
            window.wm.invalidate_rect(hwnd)

    def add_child(self, child: 'Component'):
        """添加子组件"""
        child.parent = self
        # ✅ 清除子组件的根窗口缓存（因为parent变了）
        child._root_window = None
        self._children.append(child)

    def remove_child(self, child: 'Component'):
        """移除子组件"""
        if child in self._children:
            # ✅ 如果子组件已挂载，先调用unmount生命周期
            if hasattr(child, 'unmount') and getattr(child, '_is_mounted', False):
                child.unmount()
            self._children.remove(child)
            child.parent = None
            # ✅ 清除根窗口缓存
            child._root_window = None
    
    def clear_children(self):
        """
        清空所有子组件
        
        ✅ 会正确清理每个子组件的生命周期、parent引用和缓存
        """
        for child in self._children:
            # ✅ 如果子组件已挂载，先调用unmount生命周期
            if hasattr(child, 'unmount') and getattr(child, '_is_mounted', False):
                child.unmount()
            # 清理parent引用和缓存
            child.parent = None
            child._root_window = None
        self._children.clear()
    
    def _clear_root_window_cache(self):
        """
        递归清除当前组件及所有子组件的根窗口缓存
        
        当组件树结构发生重大变化时调用（如窗口关闭、组件重新挂载等）
        """
        self._root_window = None
        for child in self._children:
            child._clear_root_window_cache()
