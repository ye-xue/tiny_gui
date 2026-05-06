"""
UI组件系统（已重构）

注意：此文件已被重构为模块化结构
- 表单组件已移至 form_components.py
- 展示组件已移至 display_components.py

为了保持向后兼容性，本文件现在从新模块中重新导出所有组件
"""

# Window 组件保留在此文件中，因为它与窗口管理紧密相关
from typing import List, Optional, Tuple, Callable, Any
from .core import Component, BoxConstraints
from ..platform import PlatformRenderer, PlatformWindowManager
from ..platform.rendering import IGraphicsContext, Rect, Color, Font
from ..platform.events import Event, EventType
from ..theme import DesignTokens
from ..core import ZIndexManager, FocusManager


class Window(Component):
    """窗口组件"""
    
    def __init__(
        self, 
        title: str = "Window", 
        width: int = 800, 
        height: int = 600, 
        child: Component = None,
        children: list = None, 
        icon_path: Optional[str] = None,
        background_color=None,  # ✅ 背景颜色（默认为主题配置）
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.window_title = title
        self.window_width = width
        self.window_height = height
        self.icon_path = icon_path  # 保存图标路径
        self.hwnd = None
        self._children = []  # ✅ 私有属性，防止外部直接修改
        self.class_name = f"CustomGUI_Window_{id(self)}"
        
        # ✅ 设置窗口大小为自身大小
        self.width = width
        self.height = height
        
        # ✅ 设置背景颜色（默认使用主题背景色）
        if background_color is not None:
            self.background_color = background_color
            self._custom_background = True  # 标记为用户自定义
        else:
            from ..theme import get_theme_manager
            
            self.background_color = DesignTokens.colors.bg_white
            self._custom_background = False  # 标记为使用主题默认值
        
        # ✅ 注册主题变更监听器，自动更新背景色
        self._setup_theme_listener()
        
        # ✅ 初始化Z轴管理器
        self.zindex_manager = ZIndexManager()
        
        # ✅ 初始化焦点管理器
        self.focus_manager = FocusManager()
        
        # ✅ 初始化动画管理器（窗口级别）
        from ..core.animation import AnimationManager
        self.animation_manager = AnimationManager(window=self)
        
        # ✅ 初始化性能统计
        from ..core.perf_stats import PerfStats
        self.perf_stats = PerfStats()
        
        # ✅ 自定义缩放因子（1.0 为默认大小）
        self._scale_factor = 1.0
        
        # ✅ 强制重测标记（用于缩放后强制重新测量文本）
        self._force_remeasure = False
        
        # 添加子组件并设置 parent 关系（支持单组件和多组件）
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)
    
    @property
    def scale_factor(self) -> float:
        """获取当前窗口的缩放因子"""
        return self._scale_factor
    
    @scale_factor.setter
    def scale_factor(self, value: float):
        """设置窗口缩放因子并触发重绘
        
        Args:
            value: 缩放比例，1.0 为原始大小，>1.0 放大，<1.0 缩小
        """
        if value <= 0:
            raise ValueError("scale_factor must be positive")
        
        old_scale = self._scale_factor
        self._scale_factor = value
        
        # 如果缩放因子发生变化，执行以下操作：
        if old_scale != value and self.hwnd:
            # ✅ 架构重构：通过标准接口通知各层
            # 1. 通知渲染层
            if hasattr(self, 'renderer'):
                self.renderer.set_window_scale_factor(self.hwnd, value)
            
            # 2. 通知平台层
            if hasattr(self, 'wm'):
                self.wm.set_scale_factor(self.hwnd, value)
            
            # 3. 递归清除所有子组件的测量缓存
            def clear_cache(comp):
                if hasattr(comp, '_measured_size'):
                    comp._measured_size = None
                if hasattr(comp, '_lines'):
                    comp._lines = []
                for child in getattr(comp, 'children', []):
                    clear_cache(child)
                for child in getattr(comp, 'children_list', []):
                    clear_cache(child)
            
            clear_cache(self)
            
            # 4. 【核心修复】立即更新窗口的逻辑尺寸
            # 获取当前的物理尺寸
            if hasattr(self, 'wm'):
                physical_w, physical_h = self.wm.get_window_size(self.hwnd)
                dpi_scale = self.wm.get_dpi_scale(self.hwnd)
                total_scale = dpi_scale * value
                
                # 计算新的逻辑尺寸
                new_logical_w = int(physical_w / total_scale)
                new_logical_h = int(physical_h / total_scale)
                
                # 只有当逻辑尺寸真正变化时才更新，避免无限循环
                if self.width != new_logical_w or self.height != new_logical_h:
                    self.width = new_logical_w
                    self.height = new_logical_h
                    # 标记所有子组件为脏，触发重新布局
                    for child in self._children:
                        child.mark_layout_dirty()
            
            # 5. 设置强制重测标记
            self._force_remeasure = True
            
            # 6. 触发重绘
            self._trigger_repaint()

    def run(self, enable_perf_stats: bool = False):
        """
        运行窗口应用
        
        Args:
            enable_perf_stats: 是否启用性能统计输出（默认False）
        """
        # 创建窗口管理器
        self.wm = PlatformWindowManager()
        
        # ✅ 每个窗口有自己独立的事件循环和定时器管理器
        from ..core import EventLoop, TimerManager
        self.event_loop = EventLoop()
        self.timer_manager = TimerManager()
        
        # ✅ 设置定时器调度器，使用本窗口的事件循环
        self.timer_manager.set_scheduler(self.event_loop.post_event)
        
        # ✅ 保存性能统计开关
        self._enable_perf_stats = enable_perf_stats
        
        # ✅ 创建窗口（使用逻辑像素大小，平台层负责 DPI 转换）
        self.hwnd = self.wm.create_window(
            self.window_title,
            int(self.window_width),   # 逻辑像素
            int(self.window_height),  # 逻辑像素
            icon_path=self.icon_path  # 传递图标路径
        )
        
        # 【关键】保持窗口尺寸为逻辑像素（符合架构原则）
        self.width = self.window_width
        self.height = self.window_height
        
        # 注册根组件
        self.wm.register_root_component(self.hwnd, self)
        
        # ✅ 注册所有子组件事件处理器
        self._register_all_events(self.wm)
        
        # ✅ 触发组件挂载生命周期
        self.mount()
        
        # ✅ 注意：不需要在这里调用_ensure_running()
        # register_pending会在窗口准备好后自动启动动画
        
        # 显示窗口
        self.wm.show_window(self.hwnd)
        
        # ✅ 新架构：设置平台消息泵和唤醒函数，启动本窗口的事件循环
        message_pump, wake_func = self.wm.create_message_pump()
        self.event_loop.set_platform_message_pump(message_pump, wake_func)
        self.event_loop.run()
        
        # 清理
        self.unmount()
    
    def resize(self, width: int, height: int):
        """
        调整窗口大小（自动应用 DPI 缩放）
        
        Args:
            width: 逻辑宽度（像素）
            height: 逻辑高度（像素）
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return
        
        # ✅ 传递逻辑像素给平台层，平台层负责 DPI 转换
        self.wm.set_window_size(self.hwnd, int(width), int(height))
        
        # 更新内部尺寸（保持逻辑像素）
        self.window_width = width
        self.window_height = height
        self.width = width
        self.height = height
    
    def move_to(self, x: int, y: int):
        """
        移动窗口到指定位置（屏幕坐标）
        
        Args:
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return
        
        self.wm.set_window_position(self.hwnd, x, y)
    
    def set_bounds(self, x: int, y: int, width: int, height: int):
        """
        同时设置窗口位置和大小
        
        Args:
            x: 新的 x 坐标（屏幕坐标）
            y: 新的 y 坐标（屏幕坐标）
            width: 新的宽度（像素）
            height: 新的高度（像素）
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return
        
        # ✅ 传递逻辑像素给平台层，平台层负责 DPI 转换
        self.wm.set_window_bounds(self.hwnd, x, y, int(width), int(height))
        
        # 更新内部尺寸（保持逻辑像素）
        self.window_width = width
        self.window_height = height
        self.width = width
        self.height = height
    
    def get_position(self) -> tuple:
        """
        获取窗口位置
        
        Returns:
            (x, y) 元组，表示窗口的左上角坐标
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return (0, 0)
        
        return self.wm.get_window_position(self.hwnd)
    
    def add_child(self, child: Component):
        """
        添加子组件并自动注册到Z轴管理器
        
        Args:
            child: 要添加的子组件
        """
        # 调用父类的add_child方法
        super().add_child(child)
        
        # ✅ 如果子组件有zindex_manager属性，将其注册到窗口的Z轴管理器
        if hasattr(child, 'zindex_manager') and hasattr(child, 'get_window_manager'):
            # 对于Message等自带Z轴管理的组件，将它们自己注册到窗口
            self.zindex_manager.register_component(child)
    
    def remove_child(self, child: Component):
        """
        移除子组件并从Z轴管理器中注销
        
        Args:
            child: 要移除的子组件
        """
        # 从Z轴管理器中注销
        self.zindex_manager.unregister_component(child)
        
        # 调用父类的remove_child方法
        super().remove_child(child)
    
    def find_component_at(self, x: int, y: int) -> Optional['Component']:
        """
        查找包含指定坐标的子组件（按Z轴顺序，顶层优先）
        
        Args:
            x: X坐标（相对于窗口）
            y: Y坐标（相对于窗口）
            
        Returns:
            找到的组件，如果没有则返回None
        """
        if not self.visible or not self.contains_point(x, y):
            return None
        
        # 如果是容器，确保布局已更新
        if self._children and hasattr(self, 'layout'):
            if self._layout_dirty:
                # ✅ Window的size不应该被layout修改，只更新子组件的布局
                # 【修复】使用宽松约束而不是严格约束，避免与子组件的布局策略冲突
                # constraints = BoxConstraints.tight(self.width, self.height)
                
                # ✅ 递归更新所有子组件的布局
                def update_child_layout(component, parent_constraints):
                    if not hasattr(component, 'layout'):
                        return
                    
                    # 如果组件布局是脏的，更新它
                    if hasattr(component, '_layout_dirty') and component._layout_dirty:
                        child_size = component.layout(parent_constraints)
                        if hasattr(component, 'set_bounds_internal'):
                            # 设置组件的位置和大小（相对于父组件）
                            component.set_bounds_internal(
                                component.x, component.y,
                                child_size[0], child_size[1]
                            )
                    
                    # 递归处理子组件
                    for child in getattr(component, 'all_children', []):
                        # 子组件的约束应该基于父组件的实际大小
                        child_constraints = BoxConstraints.loose(
                            component.width, component.height
                        )
                        update_child_layout(child, child_constraints)
                
                # 更新所有直接子组件
                for child in self.all_children:
                    # 【修复】使用宽松约束，允许子组件根据内容自适应大小
                    child_constraints = BoxConstraints.loose(self.width, self.height)
                    update_child_layout(child, child_constraints)
                
                self._layout_dirty = False
        
        # ✅ 获取按Z轴排序的组件列表
        sorted_children = self.zindex_manager.get_sorted_components()
        
        # 找出未注册到Z轴的可见组件
        unregistered_children = [
            child for child in self.all_children 
            if child.visible and child not in self.zindex_manager._component_layers
        ]
        
        # 合并：未注册的组件（基础层级）+ 已注册的组件（按Z-Index排序）
        render_list = unregistered_children + sorted_children
        
        # 从后往前遍历（顶层优先）
        for child in reversed(render_list):
            if not child.visible:
                continue
            
            # 转换坐标到子组件的局部坐标系
            child_x = x - child.x
            child_y = y - child.y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result
        
        # 如果没有子组件匹配，返回自己
        return self
    
    def _register_all_events(self, window_manager):
        """
        递归注册所有子组件事件处理器
        
        Args:
            window_manager: 窗口管理器实例
        """
        # 如果当前组件有register_events方法，调用它
        if hasattr(self, 'register_events') and callable(getattr(self, 'register_events')):
            self.register_events(window_manager)
        
        # ✅ 使用all_children统一处理实际子组件和虚拟子组件
        for child in self.all_children:
            if hasattr(child, '_register_all_events') and callable(getattr(child, '_register_all_events')):
                child._register_all_events(window_manager)
            elif hasattr(child, 'register_events') and callable(getattr(child, 'register_events')):
                child.register_events(window_manager)
    
    def get_size(self) -> tuple:
        """
        获取窗口大小
        
        Returns:
            (width, height) 元组，表示窗口的宽度和高度
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return (0, 0)
        
        physical_width, physical_height = self.wm.get_window_size(self.hwnd)
        
        # 转换为逻辑尺寸（考虑 DPI 缩放）
        dpi_scale = self.wm.get_dpi_scale(self.hwnd)
        logical_width = int(physical_width / dpi_scale)
        logical_height = int(physical_height / dpi_scale)
        
        return (logical_width, logical_height)
    
    def set_icon(self, icon_path: str) -> bool:
        """
        设置窗口图标
        
        Args:
            icon_path: 图标文件路径（.ico 文件）
            
        Returns:
            是否成功
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            print("[WINDOW] Cannot set icon: window not created")
            return False
        
        result = self.wm.set_window_icon(self.hwnd, icon_path)
        if result:
            self.icon_path = icon_path  # 保存图标路径
        return result
    
    def set_opacity(self, opacity: float) -> bool:
        """
        设置窗口透明度
        
        Args:
            opacity: 透明度 (0.0-1.0)，1.0 为完全不透明
            
        Returns:
            是否成功
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return False
        return self.wm.set_window_opacity(self.hwnd, opacity)
    
    def get_opacity(self) -> float:
        """获取窗口透明度"""
        if not self.hwnd or not hasattr(self, 'wm'):
            return 1.0
        return self.wm.get_window_opacity(self.hwnd)
    
    def set_topmost(self, topmost: bool = True):
        """设置窗口置顶"""
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.set_window_topmost(self.hwnd, topmost)
    
    def is_topmost(self) -> bool:
        """检查窗口是否置顶"""
        if not self.hwnd or not hasattr(self, 'wm'):
            return False
        return self.wm.is_window_topmost(self.hwnd)
    
    def on_close(self, handler: Callable[[], bool]):
        """
        设置窗口关闭处理器
        
        Args:
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.set_close_handler(self.hwnd, handler)
    
    def set_size_constraints(self, min_width: int = 0, min_height: int = 0,
                            max_width: int = 0, max_height: int = 0):
        """
        设置窗口大小约束
        
        Args:
            min_width: 最小宽度
            min_height: 最小高度
            max_width: 最大宽度
            max_height: 最大高度
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.set_window_size_constraints(
                self.hwnd, min_width, min_height, max_width, max_height
            )
    
    def clear_size_constraints(self):
        """清除窗口大小约束"""
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.clear_window_size_constraints(self.hwnd)
    
    def focus(self):
        """将焦点设置到窗口"""
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.focus_window(self.hwnd)
    
    def has_focus(self) -> bool:
        """检查窗口是否有焦点"""
        if not self.hwnd or not hasattr(self, 'wm'):
            return False
        return self.wm.has_focus(self.hwnd)
    
    def minimize(self):
        """
        最小化窗口
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.minimize_window(self.hwnd)
    
    def maximize(self):
        """
        最大化窗口
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.maximize_window(self.hwnd)
    
    def restore(self):
        """
        恢复窗口（从最小化/最大化状态恢复）
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.restore_window(self.hwnd)
    
    def is_visible(self) -> bool:
        """
        检查窗口是否可见
        
        Returns:
            如果窗口可见返回 True，否则返回 False
        """
        if self.hwnd and hasattr(self, 'wm'):
            return self.wm.is_window_visible(self.hwnd)
        return False
    
    def is_minimized(self) -> bool:
        """
        检查窗口是否最小化
        
        Returns:
            如果窗口最小化返回 True，否则返回 False
        """
        if self.hwnd and hasattr(self, 'wm'):
            return self.wm.is_window_minimized(self.hwnd)
        return False
    
    def is_maximized(self) -> bool:
        """
        检查窗口是否最大化
        
        Returns:
            如果窗口最大化返回 True，否则返回 False
        """
        if self.hwnd and hasattr(self, 'wm'):
            return self.wm.is_window_maximized(self.hwnd)
        return False
    
    def enter_fullscreen(self):
        """
        进入全屏模式
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.enter_fullscreen(self.hwnd)
    
    def exit_fullscreen(self):
        """
        退出全屏模式
        """
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.exit_fullscreen(self.hwnd)
    
    def toggle_fullscreen(self):
        """
        切换全屏模式（如果全屏则退出，否则进入）
        """
        if self.hwnd and hasattr(self, 'wm'):
            if self.is_fullscreen():
                self.exit_fullscreen()
            else:
                self.enter_fullscreen()
    
    def is_fullscreen(self) -> bool:
        """
        检查窗口是否处于全屏模式
        
        Returns:
            如果窗口全屏返回 True，否则返回 False
        """
        if self.hwnd and hasattr(self, 'wm'):
            return self.wm.is_fullscreen(self.hwnd)
        return False
    
    def set_background_color(self, color):
        """
        设置窗口背景颜色
        
        Args:
            color: 颜色值（十六进制字符串或 RGB 元组）
        """
        self.background_color = color
        self._custom_background = True  # 标记为用户自定义
        # 触发重绘
        if self.hwnd and hasattr(self, 'wm'):
            self.wm.invalidate_rect(self.hwnd)
    
    def _setup_theme_listener(self):
        """
        设置主题变更监听器，自动更新背景色
        """
        from ..theme import get_theme_manager
        
        def on_theme_changed(theme_name: str):
            """主题变更回调 - 更新背景色"""
            # 如果用户没有自定义背景色，则使用主题默认值
            if not getattr(self, '_custom_background', False):
                # ✅ 使用 bg_white 作为窗口背景色
                self.background_color = DesignTokens.colors.bg_white
                # 触发重绘
                if self.hwnd and hasattr(self, 'wm'):
                    self.wm.invalidate_rect(self.hwnd)
        
        # 注册监听器
        theme_manager = get_theme_manager()
        theme_manager.add_theme_change_listener(on_theme_changed)
    
    def _dispatch_capturing(self, event, target):
        """
        捕获阶段：从 Window 向下传播到目标父组件
        
        Args:
            event: 事件对象
            target: 目标组件
        """
        # 构建从 Window 到目标的路径
        path = []
        current = target
        while current and current != self:
            path.append(current)
            current = current.parent
        
        # 反转路径，从 Window 开始
        path.reverse()
        
        # 依次调用每个祖先组件的捕获阶段处理器
        for component in path:
            if event.is_stopped:
                break
            
            # 设置当前目标
            event.current_target = component
            
            # 调用捕获阶段的事件处理器（如果有的话）
            # 注意：这里可以扩展支持 capture 类型的事件监听器
            # 目前先简单处理，后续可以添加 event.add_listener(type, callback, capture=True)
    
    def _dispatch_bubbling(self, event, target):
        """
        冒泡阶段：从目标父组件向上传播回 Window
        
        Args:
            event: 事件对象
            target: 目标组件
        """
        # 从目标的父组件开始向上冒泡
        current = target.parent
        while current and current != self:
            if event.is_stopped:
                break
            
            # 设置当前目标
            event.current_target = current
            
            # ✅ 调用组件的 handle_event 方法（通用事件处理）
            try:
                handled = current.handle_event(event)
                if handled or event.is_stopped:
                    # 如果组件处理了事件或停止了传播，停止冒泡
                    break
            except Exception as e:
                print(f"Error in handle_event for {type(current).__name__}: {e}")
            
            # 调用组件的事件回调（如果有的话）
            if hasattr(current, '_event_callbacks') and event.type in current._event_callbacks:
                try:
                    current._event_callbacks[event.type](event)
                except Exception as e:
                    print(f"Error in bubbling event handler for {type(current).__name__}: {e}")
            
            current = current.parent
    
    def handle_event(self, event):
        """
        重写事件处理方法，实现 Web 标准的三阶段事件流
        
        事件流三个阶段：
        1. 捕获阶段（Capturing）：从 Window 向下传播到目标父组件
        2. 目标阶段（Target）：触发目标组件的事件
        3. 冒泡阶段（Bubbling）：从目标向上传播回 Window
        
        Args:
            event: 事件对象
        """
        # ✅ 性能统计：记录事件处理开始时间
        import time
        event_start = time.perf_counter()
        
        from ..platform.events import EventType, MouseEventType
        
        # ✅ 对于鼠标事件，先查找目标组件
        if isinstance(event, MouseEventType):
            mouse_data = event.get_data()
            if mouse_data:
                target = None
                
                # ✅ 对于 MOUSE_MOVE 事件，先处理鼠标追踪（触发 MOUSE_ENTER/LEAVE）
                if event.type == EventType.MOUSE_MOVE:
                    # 先查找当前鼠标下的组件
                    target = self.find_component_at(mouse_data.x, mouse_data.y)
                    
                    # 处理鼠标追踪，触发 MOUSE_ENTER/LEAVE 事件
                    self.handle_mouse_tracking(event, target)
                else:
                    # 其他鼠标事件（DOWN/UP等），正常查找目标
                    # ✅ 检查是否有组件捕获了鼠标
                    mouse_capture = self.focus_manager.get_mouse_capture()
                    
                    if mouse_capture:
                        target = mouse_capture
                    else:
                        # 查找鼠标位置下的组件
                        target = self.find_component_at(mouse_data.x, mouse_data.y)
                
                if target and target != self:
                    event.target = target
                    
                    # ✅ 第1阶段：捕获阶段 - 从 Window 到目标父组件
                    self._dispatch_capturing(event, target)
                    
                    if not event.is_stopped:
                        # ✅ 第2阶段：目标阶段 - 触发目标组件
                        # 组件可以通过 event.stop_propagation() 来阻止事件传播
                        target.handle_event(event)
                    
                    if not event.is_stopped:
                        # ✅ 第3阶段：冒泡阶段 - 从目标父组件到 Window
                        self._dispatch_bubbling(event, target)
                    
                    return
        
        # 处理窗口级别的事件
        if event.type == EventType.WINDOW_CLOSE:
            # ✅ 统一使用 close() 方法来关闭窗口
            self.close()
            event.stop_propagation()
            return
        
        elif event.type == EventType.WINDOW_DESTROY:
            # 调用销毁回调
            if hasattr(self, '_on_destroy'):
                self._on_destroy()
            event.stop_propagation()
            return
        
        elif event.type == EventType.PAINT:
            # 处理绘制事件
            if self.hwnd and hasattr(self, '_on_paint'):
                self._on_paint(self.hwnd)
            event.stop_propagation()
            return
        
        elif event.type == EventType.KEY_DOWN:
            # 键盘事件交给焦点管理器处理
            if self.focus_manager.dispatch_keyboard_event(event):
                event.stop_propagation()
                return
        
        elif event.type == EventType.CHAR_INPUT:
            # 字符输入交给有焦点的组件
            focused_component = self.focus_manager.get_focused_component()
            if focused_component and hasattr(focused_component, 'handle_char_input'):
                if focused_component.handle_char_input(ord(event.key.char)):
                    event.stop_propagation()
                    return
        
        elif event.type == EventType.IME_COMPOSITION_START:
            # IME 开始组合
            focused_component = self.focus_manager.get_focused_component()
            if focused_component and hasattr(focused_component, '_handle_ime_composition'):
                focused_component._handle_ime_composition("")
                event.stop_propagation()
                return
        
        elif event.type == EventType.IME_COMPOSITION_END:
            # IME 组合结束
            focused_component = self.focus_manager.get_focused_component()
            if focused_component:
                if event.key.char:  # 有文本内容
                    if hasattr(focused_component, '_handle_ime_composition_end'):
                        focused_component._handle_ime_composition_end(event.key.char)
                else:
                    if hasattr(focused_component, '_handle_ime_end_composition'):
                        focused_component._handle_ime_end_composition()
                event.stop_propagation()
                return
        
        elif event.type == EventType.MOUSE_MOVE:
            # 鼠标移动事件，处理鼠标追踪
            target = event.target
            if target and hasattr(self, 'handle_mouse_tracking'):
                self.handle_mouse_tracking(event, target)
        
        # 对于其他事件，调用父类的处理方法（支持事件冒泡）
        super().handle_event(event)
        
        # ✅ 性能统计：记录事件处理耗时
        event_time = (time.perf_counter() - event_start) * 1000
        if hasattr(self, 'perf_stats'):
            self.perf_stats.record_event(str(event.type), event_time)
    
    def handle_keyboard_event(self, event):
        """
        处理键盘事件（由平台层调用）
        
        Args:
            event: 键盘事件对象
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        # ✅ 交给内部的焦点管理器处理
        if self.focus_manager.dispatch_keyboard_event(event):
            return True
        
        # 未来可以在这里增加窗口级快捷键处理
        # if event.key.key_name == 'F11':
        #     self.toggle_fullscreen()
        #     return True
        
        return False

    def handle_char_input(self, char_code: int) -> bool:
        """
        处理字符输入（由平台层调用）
        
        Args:
            char_code: 字符代码
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        # ✅ 查找当前有焦点的 Input 组件
        focused_component = self.focus_manager.get_focused_component()
        
        if focused_component and hasattr(focused_component, 'handle_char_input'):
            return focused_component.handle_char_input(char_code)
        
        return False

    def handle_ime_composition(self, composition_text: str):
        """
        处理 IME 组合事件（由平台层调用）
        
        Args:
            composition_text: 组合文本
        """
        focused_component = self.focus_manager.get_focused_component()
        
        if focused_component and hasattr(focused_component, '_handle_ime_composition'):
            focused_component._handle_ime_composition(composition_text)

    def handle_ime_composition_end(self, final_text: str):
        """
        处理 IME 组合结束事件（由平台层调用）
        
        Args:
            final_text: 最终文本
        """
        focused_component = self.focus_manager.get_focused_component()
        
        if focused_component and hasattr(focused_component, '_handle_ime_composition_end'):
            focused_component._handle_ime_composition_end(final_text)

    def handle_ime_end_composition(self):
        """
        处理 IME 结束组合事件（由平台层调用）
        """
        focused_component = self.focus_manager.get_focused_component()
        
        if focused_component:
            # 重置 IME 状态
            if hasattr(focused_component, '_ime_composition_text'):
                focused_component._ime_composition_text = ""
            if hasattr(focused_component, '_ime_composing'):
                focused_component._ime_composing = False
            # 记录 IME 结束时间，用于阻止后续 WM_CHAR
            if hasattr(focused_component, '_ime_end_time'):
                import time
                focused_component._ime_end_time = time.time()
            # 触发重绘
            if hasattr(focused_component, '_trigger_repaint'):
                focused_component._trigger_repaint()

    def preprocess_mouse_event(self, event, target_component):
        """
        预处理鼠标事件（由平台层调用）
        
        Args:
            event: 鼠标事件对象
            target_component: 通过坐标查找到的目标组件
            
        Returns:
            tuple: (最终的目标组件, 是否应该跳过坐标转换)
        """
        # ✅ 检查是否有组件捕获了鼠标
        mouse_capture = self.focus_manager.get_mouse_capture()
        if mouse_capture:
            target_component = mouse_capture
            is_captured = True
        else:
            is_captured = False
        
        # ✅ 对于鼠标按下事件，清除所有焦点
        if event.type == EventType.MOUSE_DOWN:
            self.focus_manager.clear_focus()
        
        return target_component, is_captured

    def handle_timer_event(self, timer_id: int):
        """
        处理定时器事件（由平台层调用）
        
        Args:
            timer_id: 定时器 ID
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        # ✅ 递归分发定时器事件到所有子组件
        def dispatch_to_component(component):
            # 如果组件有 on_timer 方法，调用它
            if hasattr(component, 'on_timer') and callable(getattr(component, 'on_timer')):
                try:
                    component.on_timer(timer_id)
                except Exception as e:
                    print(f"Timer callback error in {type(component).__name__}: {e}")
            
            # 递归处理子组件
            for child in getattr(component, 'children', []):
                dispatch_to_component(child)
            
            # 处理 children_list（用于 ListView 等）
            for child in getattr(component, 'children_list', []):
                dispatch_to_component(child)
        
        dispatch_to_component(self)
        return True

    def handle_mouse_tracking(self, event, current_component):
        """
        处理鼠标移入/移出追踪（由平台层调用）
        
        Args:
            event: 鼠标事件对象
            current_component: 当前鼠标下的组件
            
        Returns:
            bool: 如果事件被处理返回 True，否则返回 False
        """
        from ..platform.events import EventType, MouseEventType, MouseEvent
        
        # 初始化追踪信息
        if not hasattr(self, '_mouse_tracking'):
            self._mouse_tracking = {
                "last_component": None,
                "hovered_component": None,
                "initialized": False
            }
        
        tracking = self._mouse_tracking
        last_component = tracking["last_component"]
        hovered_component = tracking["hovered_component"]
        is_initialized = tracking.get("initialized", False)
        
        # 第一次初始化时，设置 last_component 但不触发事件
        if not is_initialized:
            tracking["last_component"] = current_component
            tracking["hovered_component"] = None
            tracking["initialized"] = True
            return False
        
        # 检测鼠标移入新组件
        if current_component != last_component:
            # 如果之前有组件，触发 MOUSE_LEAVE
            if last_component and hasattr(last_component, 'handle_event'):
                leave_event = MouseEventType(
                    EventType.MOUSE_LEAVE,
                    MouseEvent(x=event.mouse.x, y=event.mouse.y),
                    source=None
                )
                leave_event.target = last_component
                last_component.handle_event(leave_event)
            
            # 如果现在有组件，触发 MOUSE_ENTER
            if current_component and hasattr(current_component, 'handle_event'):
                enter_event = MouseEventType(
                    EventType.MOUSE_ENTER,
                    MouseEvent(x=event.mouse.x, y=event.mouse.y),
                    source=None
                )
                enter_event.target = current_component
                current_component.handle_event(enter_event)
                tracking["hovered_component"] = current_component
            
            # 更新追踪信息
            tracking["last_component"] = current_component
        
        return True

    def _on_paint(self, hwnd):
        """绘制事件（Flutter 风格布局 + 帧批量更新）"""
        import time
        
        # ✅ 性能统计：记录各阶段耗时
        frame_start = time.perf_counter()
        timings = {}
        
        # 【性能优化】在渲染前批量处理所有脏组件的布局
        # 这样可以避免在同一帧内多次重复计算布局
        from .core import Component
        
        # 获取客户区矩形（物理像素）
        t0 = time.perf_counter()
        client_rect = self.renderer.get_client_rect(hwnd)
        timings['get_client_rect'] = (time.perf_counter() - t0) * 1000
        
        # ✅ 将物理像素转换为逻辑像素（平台层负责 DPI 转换）
        dpi_scale = self.wm.get_dpi_scale(hwnd) if self.wm else 1.0
        
        # ✅ 关键架构调整：逻辑尺寸应反映缩放后的可用空间
        # 这样布局系统才能正确地进行响应式重排
        current_scale = getattr(self, '_scale_factor', 1.0)
        total_scale = dpi_scale * current_scale
        
        logical_width = int(client_rect.width / total_scale)
        logical_height = int(client_rect.height / total_scale)
        
        # 设置窗口大小（如果变化了，标记布局为脏）
        if self.width != logical_width or self.height != logical_height:
            self.width = logical_width
            self.height = logical_height
            # 标记所有子组件为脏
            for child in self._children:
                child.mark_layout_dirty()
        
        # 使用平台渲染器开始绘制
        t0 = time.perf_counter()
        context = self.renderer.begin_paint(hwnd)
        timings['begin_paint'] = (time.perf_counter() - t0) * 1000
        
        try:
            # ✅ 清空背景（使用主题背景色）
            t0 = time.perf_counter()
            from ..theme.tokens import DesignTokens
            bg_color_rgb = DesignTokens.colors.to_rgb(self.background_color)
            context.clear(Color.from_rgb(*bg_color_rgb))
            timings['clear_background'] = (time.perf_counter() - t0) * 1000
            
            # 【关键】先测量文本，再计算布局
            # ✅ 组件自己决定是否需要测量（通过 measure_with_context 钩子）
            # ✅ 检查是否有脏组件需要重新测量（递归检查所有组件）
            t0 = time.perf_counter()
            def has_dirty_components(comp):
                if hasattr(comp, '_layout_dirty') and comp._layout_dirty:
                    return True
                # 递归检查子组件
                for child in getattr(comp, 'children', []):
                    if has_dirty_components(child):
                        return True
                for child in getattr(comp, 'children_list', []):
                    if has_dirty_components(child):
                        return True
                return False
            
            needs_remeasure = self._force_remeasure or not hasattr(self, '_text_measured') or any(
                has_dirty_components(child) for child in self._children
            )
            
            # 重置强制重测标记
            if self._force_remeasure:
                self._force_remeasure = False
            timings['check_dirty'] = (time.perf_counter() - t0) * 1000
            
            if needs_remeasure:
                t0 = time.perf_counter()
                def measure_components(comp):
                    # 调用组件的测量方法（如果有的话）
                    if hasattr(comp, 'measure_with_context'):
                        comp.measure_with_context(context)
                    
                    # 递归测量子组件
                    for c in getattr(comp, 'children', []):
                        measure_components(c)
                    for c in getattr(comp, 'children_list', []):
                        measure_components(c)
                
                for child in self._children:
                    measure_components(child)
                
                self._text_measured = True
                timings['measure_text'] = (time.perf_counter() - t0) * 1000
            else:
                timings['measure_text'] = 0
            
            # 首次渲染时，确保所有组件都进行布局计算
            if not hasattr(self, '_layout_initialized'):
                for child in self._children:
                    child.mark_layout_dirty()
                self._layout_initialized = True
            
            # 【关键】保存 Window 的正确尺寸，防止被布局系统覆盖
            window_width = self.width
            window_height = self.height
            
            # ✅ 关键修复：在布局前，给Window的直接子组件传递Window的约束
            # 这样ListView等子组件才能正确计算视口大小
            for child in self._children:
                if child.visible and child._layout_dirty:
                    # 给子组件设置基于Window尺寸的约束
                    child._pending_constraints = BoxConstraints(
                        min_width=0,
                        max_width=window_width,
                        min_height=0,
                        max_height=window_height
                    )
            
            # 批量更新所有脏组件的布局（在文本测量之后）
            t0 = time.perf_counter()
            Component.flush_layout_updates()
            timings['flush_layout'] = (time.perf_counter() - t0) * 1000
            
            # 【关键】恢复 Window 的正确尺寸
            self.width = window_width
            self.height = window_height
            
            # ✅ 关键修复：无论布局是否脏，只要缩放因子变了或布局刚更新过，都必须刷新绝对坐标缓存
            # 这样命中测试才能拿到最新的逻辑坐标
            self.update_absolute_position()
            
            # Flutter 风格布局流程：
            # 【注意】布局已经在 flush_layout_updates() 中批量处理
            # 这里只需要确保根组件的位置正确
            t0 = time.perf_counter()
            for child in self._children:
                if child.visible:
                    # Window 设置根组件的位置为 (0, 0)
                    child.set_bounds_internal(0, 0, child.width, child.height)
            timings['set_bounds'] = (time.perf_counter() - t0) * 1000
            
            # ✅ 渲染所有子组件（按Z轴排序，Loading会自动管理自己的动画）
            # 获取按Z-Index排序的组件列表
            t0 = time.perf_counter()
            sorted_children = self.zindex_manager.get_sorted_components()
            
            # 找出未注册到Z轴的可见组件
            unregistered_children = [
                child for child in self._children 
                if child.visible and child not in self.zindex_manager._component_layers
            ]
            
            # 合并：未注册的组件（基础层级）+ 已注册的组件（按Z-Index排序）
            # 未注册的组件先渲染（在最底层），已注册的组件后渲染（在上层）
            render_list = unregistered_children + sorted_children
            timings['prepare_render_list'] = (time.perf_counter() - t0) * 1000
            
            # 渲染组件
            t0 = time.perf_counter()
            render_count = 0
            render_times = {}  # 记录每种组件类型的渲染时间
            
            for child in render_list:
                if child.visible:
                    # ✅ 统计每种组件类型的渲染时间
                    comp_type = type(child).__name__
                    comp_start = time.perf_counter()
                    child.render(context)
                    comp_time = (time.perf_counter() - comp_start) * 1000
                    
                    if comp_type not in render_times:
                        render_times[comp_type] = {'count': 0, 'total': 0.0}
                    render_times[comp_type]['count'] += 1
                    render_times[comp_type]['total'] += comp_time
                    
                    render_count += 1
            
            total_render_time = (time.perf_counter() - t0) * 1000
            timings['render_components'] = total_render_time
            timings['render_count'] = render_count
            
            # ✅ 输出组件渲染详情（仅在启用性能统计时）
            if getattr(self, '_enable_perf_stats', False) and render_times:
                print(f"\n  📦 组件渲染详情 ({render_count}个组件):")
                for comp_type, stats in sorted(render_times.items(), key=lambda x: x[1]['total'], reverse=True):
                    avg = stats['total'] / stats['count'] if stats['count'] > 0 else 0
                    print(f"    {comp_type:20s}: count={stats['count']:3d}, "
                          f"total={stats['total']:7.2f}ms, avg={avg:6.2f}ms")
        finally:
            # 结束绘制
            t0 = time.perf_counter()
            self.renderer.end_paint(hwnd, context)
            timings['end_paint'] = (time.perf_counter() - t0) * 1000
            
            # ✅ 清除重绘调度标记（允许下次重绘）
            from .core import Component
            if hwnd in Component._repaint_scheduled:
                Component._repaint_scheduled.discard(hwnd)
            # 重置布局调度标记
            Component._layout_update_scheduled = False
        
        # 计算总耗时
        frame_total = (time.perf_counter() - frame_start) * 1000
        timings['total'] = frame_total
        
        # ✅ 记录上一帧渲染时间（供动画管理器智能跳帧使用）
        self._last_frame_render_time = frame_total
        
        # ✅ 记录性能统计
        if hasattr(self, 'perf_stats'):
            self.perf_stats.record_render_frame(frame_total, timings)
        
        # ✅ 输出性能统计（每20帧输出一次，仅在启用时）
        if getattr(self, '_enable_perf_stats', False):
            if not hasattr(self, '_frame_count'):
                self._frame_count = 0
            self._frame_count += 1
            
            if self._frame_count % 20 == 0:
                print(f"\n{'='*60}")
                print(f"📊 渲染性能分析 (Frame #{self._frame_count})")
                print(f"{'='*60}")
                print(f"  获取客户区矩形:     {timings.get('get_client_rect', 0):7.2f}ms")
                print(f"  开始绘制:           {timings.get('begin_paint', 0):7.2f}ms")
                print(f"  清空背景:           {timings.get('clear_background', 0):7.2f}ms")
                print(f"  检查脏组件:         {timings.get('check_dirty', 0):7.2f}ms")
                print(f"  测量文本:           {timings.get('measure_text', 0):7.2f}ms")
                print(f"  批量布局更新:       {timings.get('flush_layout', 0):7.2f}ms")
                print(f"  设置边界:           {timings.get('set_bounds', 0):7.2f}ms")
                print(f"  准备渲染列表:       {timings.get('prepare_render_list', 0):7.2f}ms")
                print(f"  渲染组件({timings.get('render_count', 0):3d}个):    {timings.get('render_components', 0):7.2f}ms")
                print(f"  结束绘制:           {timings.get('end_paint', 0):7.2f}ms")
                print(f"  {'─'*50}")
                print(f"  总耗时:             {timings.get('total', 0):7.2f}ms")
                print(f"  理论FPS:            {1000/max(timings.get('total', 1), 0.01):7.1f}")
                print(f"{'='*60}\n")
    
    def _on_timer(self, timer_id: int):
        """✅ 定时器事件处理 - 转发给组件自己处理"""
        # 递归查找并通知有定时器的组件
        def notify_components(comp):
            # 调用组件的 on_timer 方法
            if hasattr(comp, 'on_timer'):
                comp.on_timer(timer_id)
            
            # 递归处理子组件
            for c in getattr(comp, 'children', []):
                notify_components(c)
            for c in getattr(comp, 'children_list', []):
                notify_components(c)
        
        for child in self._children:
            if child.visible:
                notify_components(child)
    
    def close(self):
        """
        关闭窗口并清理所有相关资源
        
        此方法会执行以下操作：
        1. 触发组件卸载生命周期
        2. 清理动画、焦点等管理器
        3. 销毁窗口句柄
        4. 退出事件循环
        """
        if not self.hwnd or not hasattr(self, 'wm'):
            return
        
        # ✅ 触发组件卸载生命周期
        self.unmount()
        
        # ✅ 清理动画管理器
        if hasattr(self, 'animation_manager'):
            self.animation_manager.cleanup()
        
        # ✅ 清理焦点管理器
        if hasattr(self, 'focus_manager'):
            self.focus_manager.cleanup()
        
        # ✅ 清理定时器管理器
        if hasattr(self, 'timer_manager'):
            self.timer_manager.clear_all_timers()
        
        # ✅ 清理性能统计
        if hasattr(self, 'perf_stats'):
            self.perf_stats.reset()
        
        # ✅ 清理Z轴管理器
        if hasattr(self, 'zindex_manager'):
            self.zindex_manager.clear()
        
        # ✅ 清理双缓冲资源
        if hasattr(self, 'renderer') and self.hwnd:
            self.renderer.cleanup(self.hwnd)
        
        # ✅ 调用子组件的unmount方法
        for child in self._children:
            if hasattr(child, 'unmount'):
                child.unmount()
        
        # ✅ 关闭渲染器，释放全局资源
        if hasattr(self, 'renderer'):
            self.renderer.shutdown()
        
        # ✅ 销毁窗口
        try:
            self.wm.destroy_window(self.hwnd)
        except Exception as e:
            print(f"[WINDOW CLOSE] Error destroying window: {e}")
        
        # ✅ 发送退出消息（必须在销毁窗口后，确保消息泵能收到）
        try:
            self.wm.post_quit_message(0)
        except Exception as e:
            print(f"[WINDOW CLOSE] Error posting quit message: {e}")
        
        # ✅ 停止事件循环（在发送WM_QUIT之后）
        if hasattr(self, 'event_loop'):
            self.event_loop.stop()
        
        # ✅ 重置窗口状态
        self.hwnd = None
    
    def _on_destroy(self):
        """销毁事件"""
        # ✅ 打印性能报告（如果启用了性能统计）
        if getattr(self, '_enable_perf_stats', False) and hasattr(self, 'perf_stats'):
            self.perf_stats.print_full_report()
        
        # ✅ 清理动画管理器
        if hasattr(self, 'animation_manager'):
            self.animation_manager.cleanup()
        
        # ✅ 清理焦点管理器
        self.focus_manager.cleanup()
        
        # 清理双缓冲资源
        if hasattr(self, 'renderer') and self.hwnd:
            self.renderer.cleanup(self.hwnd)
        
        # ✅ 调用组件的unmount方法（会自动触发生命周期和清理资源）
        for child in self._children:
            if hasattr(child, 'unmount'):
                child.unmount()
        
        # ✅ 关闭渲染器，释放全局资源（通过统一接口）
        if hasattr(self, 'renderer'):
            self.renderer.shutdown()
        
        self.wm.post_quit_message(0)
