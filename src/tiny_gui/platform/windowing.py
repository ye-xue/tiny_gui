"""
窗口管理抽象接口
定义平台无关的窗口管理API
"""

from abc import ABC, abstractmethod
from typing import Any, List, Optional, Callable
from .rendering import Rect
from .events import ImePurpose


class IWindowManager(ABC):
    """窗口管理抽象接口"""
    
    @abstractmethod
    def create_window(self, title: str, width: int, height: int, 
                     x: int = 100, y: int = 100) -> Any:
        """
        创建窗口
        
        Args:
            title: 窗口标题
            width: 窗口宽度
            height: 窗口高度
            x: 窗口X坐标
            y: 窗口Y坐标
            
        Returns:
            窗口句柄（平台特定类型）
        """
        pass
    
    @abstractmethod
    def destroy_window(self, window_handle: Any):
        """
        销毁窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def show_window(self, window_handle: Any):
        """
        显示窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def hide_window(self, window_handle: Any):
        """
        隐藏窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def set_window_title(self, window_handle: Any, title: str):
        """
        设置窗口标题
        
        Args:
            window_handle: 窗口句柄
            title: 新标题
        """
        pass
    
    @abstractmethod
    def get_window_title(self, window_handle: Any) -> str:
        """
        获取窗口标题
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            窗口标题
        """
        pass
    
    @abstractmethod
    def set_window_position(self, window_handle: Any, x: int, y: int):
        """
        设置窗口位置
        
        Args:
            window_handle: 窗口句柄
            x: X坐标
            y: Y坐标
        """
        pass
    
    @abstractmethod
    def set_window_size(self, window_handle: Any, width: int, height: int):
        """
        设置窗口大小
        
        Args:
            window_handle: 窗口句柄
            width: 宽度
            height: 高度
        """
        pass
    
    @abstractmethod
    def get_client_rect(self, window_handle: Any) -> Rect:
        """
        获取客户区矩形
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            客户区矩形
        """
        pass
    
    @abstractmethod
    def invalidate_rect(self, window_handle: Any, rect: Optional[Rect] = None):
        """
        使区域无效，触发重绘
        
        Args:
            window_handle: 窗口句柄
            rect: 需要重绘的区域，None表示整个窗口
        """
        pass

    @abstractmethod
    def update_window(self, window_handle: Any):
        """
        强制立即更新窗口（发送 WM_PAINT 并等待完成）

        用于在布局变化后立即刷新，确保后续输入事件能命中正确的组件边界。
        
        Args:
            window_handle: 窗口句柄
        """
        pass

    @abstractmethod
    def get_monitor_refresh_rate(self, hwnd) -> int:
        """获取窗口所在显示器的刷新率(Hz)

        用于计算动画帧间隔，适配不同刷新率的显示器。
        60Hz→16ms, 120Hz→8ms, 144Hz→7ms

        Args:
            hwnd: 窗口句柄

        Returns:
            刷新率(Hz)，如60, 120, 144等
        """
        pass

    @abstractmethod
    def schedule_repaint(self, window_handle: Any):
        """
        调度下一帧重绘（模拟Flutter的scheduleFrame机制）

        Flutter的scheduleFrame()核心设计：
        1. 不立即重绘，而是向系统请求下一个VSync信号
        2. VSync到来时才执行动画+渲染
        3. _hasScheduledFrame防止重复请求

        本实现用SetTimer模拟VSync：
        - 根据显示器实际刷新率计算帧间隔
        - WM_TIMER是最低优先级消息，用户事件优先处理
        - One-shot设计：触发后KillTimer，在_on_paint中按需重新调度

        Args:
            window_handle: 窗口句柄
        """
        pass

    @abstractmethod
    def stop_animation_timer(self, window_handle: Any):
        """
        停止动画定时器（动画结束时调用，类似Flutter取消scheduleFrame）

        当没有活跃动画时，应调用此方法停止定时器，
        避免不必要的定时器消息占用资源。

        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def register_window_class(self, class_name: str, 
                             window_proc: Callable) -> bool:
        """
        注册窗口类
        
        Args:
            class_name: 窗口类名
            window_proc: 窗口过程函数
            
        Returns:
            是否注册成功
        """
        pass
    
    @abstractmethod
    def create_message_pump(self) -> tuple:
        """
        创建平台消息泵函数和唤醒函数
        
        ✅ 新架构：平台层提供消息泵和唤醒函数，主循环在核心层
        
        Returns:
            tuple: (message_pump, wake_func)
                   - message_pump: Callable[[], bool] - 消息泵函数
                     返回 True 表示继续运行，False 表示退出
                   - wake_func: Callable[[], None] - 唤醒函数
                     当有新事件提交时被调用，用于唤醒阻塞的消息泵
        
        职责：
        - message_pump: 等待并分发平台消息
        - wake_func: 唤醒阻塞的消息泵（可选，如果消息泵不阻塞则可为None）
        
        Example:
            >>> wm = PlatformWindowManager()
            >>> message_pump, wake_func = wm.create_message_pump()
            >>> event_loop.set_platform_message_pump(message_pump, wake_func)
            >>> event_loop.run()
        """
        pass
    
    @abstractmethod
    def post_quit_message(self, code: int = 0):
        """
        发送退出消息
        
        Args:
            code: 退出代码
        """
        pass
    
    @abstractmethod
    def default_window_proc(self, window_handle: Any, msg: int, 
                           wparam: int, lparam: int) -> int:
        """
        调用默认窗口过程
        
        Args:
            window_handle: 窗口句柄
            msg: 消息ID
            wparam: 消息参数
            lparam: 消息参数
            
        Returns:
            处理结果
        """
        pass
    
    @abstractmethod
    def set_ime_cursor_area(self, hwnd, x: float, y: float, width: float, height: float):
        """
        设置 IME 光标区域，与 winit 的 set_ime_cursor_area 接口保持一致

        Args:
            hwnd: 窗口句柄
            x: 光标区域左上角 x（客户区坐标，逻辑像素）
            y: 光标区域左上角 y（客户区坐标，逻辑像素）
            width: 光标区域宽度（逻辑像素）
            height: 光标区域高度（逻辑像素）
        """
        pass

    @abstractmethod
    def set_ime_allowed(self, hwnd, allowed: bool):
        """
        启用或禁用 IME 输入，与 winit 的 set_ime_allowed 接口保持一致

        Args:
            hwnd: 窗口句柄
            allowed: True 启用 IME，False 禁用 IME
        """
        pass

    @abstractmethod
    def set_ime_purpose(self, hwnd, purpose: ImePurpose):
        """
        设置 IME 输入目的，与 winit 的 set_ime_purpose 接口保持一致

        Args:
            hwnd: 窗口句柄
            purpose: IME 输入目的（NORMAL / PASSWORD / TERMINAL）
        """
        pass

    @abstractmethod
    def minimize_window(self, window_handle: Any):
        """
        最小化窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def maximize_window(self, window_handle: Any):
        """
        最大化窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def restore_window(self, window_handle: Any):
        """
        恢复窗口（从最小化/最大化状态恢复）
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def is_window_visible(self, window_handle: Any) -> bool:
        """
        检查窗口是否可见
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口可见返回 True，否则返回 False
        """
        pass
    
    @abstractmethod
    def is_window_minimized(self, window_handle: Any) -> bool:
        """
        检查窗口是否最小化
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口最小化返回 True，否则返回 False
        """
        pass
    
    @abstractmethod
    def is_window_maximized(self, window_handle: Any) -> bool:
        """
        检查窗口是否最大化
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口最大化返回 True，否则返回 False
        """
        pass
    
    @abstractmethod
    def enter_fullscreen(self, window_handle: Any):
        """
        进入全屏模式
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def exit_fullscreen(self, window_handle: Any):
        """
        退出全屏模式
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def is_fullscreen(self, window_handle: Any) -> bool:
        """
        检查窗口是否处于全屏模式
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口全屏返回 True，否则返回 False
        """
        pass
    
    # === 窗口透明度控制 ===
    @abstractmethod
    def set_window_opacity(self, window_handle: Any, opacity: float) -> bool:
        """
        设置窗口透明度
        
        Args:
            window_handle: 窗口句柄
            opacity: 透明度值 (0.0-1.0)，0.0完全透明，1.0完全不透明
            
        Returns:
            设置成功返回 True，失败返回 False
        """
        pass
    
    @abstractmethod
    def get_window_opacity(self, window_handle: Any) -> float:
        """
        获取窗口透明度
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            透明度值 (0.0-1.0)
        """
        pass
    
    # === 窗口置顶控制 ===
    @abstractmethod
    def set_window_topmost(self, window_handle: Any, topmost: bool = True):
        """
        设置窗口置顶
        
        Args:
            window_handle: 窗口句柄
            topmost: True 置顶，False 取消置顶
        """
        pass
    
    @abstractmethod
    def is_window_topmost(self, window_handle: Any) -> bool:
        """
        检查窗口是否置顶
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口置顶返回 True，否则返回 False
        """
        pass
    
    # === 窗口关闭处理 ===
    @abstractmethod
    def set_close_handler(self, window_handle: Any, handler: Callable[[], bool]):
        """
        设置窗口关闭处理器
        
        Args:
            window_handle: 窗口句柄
            handler: 关闭处理函数，返回 True 允许关闭，False 阻止关闭
        """
        pass
    
    @abstractmethod
    def remove_close_handler(self, window_handle: Any):
        """
        移除窗口关闭处理器
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    # === 窗口大小约束 ===
    @abstractmethod
    def set_window_size_constraints(self, window_handle: Any,
                                   min_width: int = 0, min_height: int = 0,
                                   max_width: int = 0, max_height: int = 0):
        """
        设置窗口大小约束
        
        Args:
            window_handle: 窗口句柄
            min_width: 最小宽度（0表示无限制）
            min_height: 最小高度（0表示无限制）
            max_width: 最大宽度（0表示无限制）
            max_height: 最大高度（0表示无限制）
        """
        pass
    
    @abstractmethod
    def clear_window_size_constraints(self, window_handle: Any):
        """
        清除窗口大小约束
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    # === 窗口焦点管理 ===
    @abstractmethod
    def focus_window(self, window_handle: Any):
        """
        将焦点设置到窗口
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def has_focus(self, window_handle: Any) -> bool:
        """
        检查窗口是否有焦点
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            如果窗口有焦点返回 True，否则返回 False
        """
        pass
    
    # === 窗口图标设置 ===
    @abstractmethod
    def set_icon(self, window_handle: Any, icon, width: int = 0, height: int = 0) -> bool:
        """
        设置窗口图标（统一接口，内部自动判断类型）

        支持多种输入类型：
        - str: 图标文件路径（.ico格式）
        - bytes/bytearray: BGRA 格式像素数据（需指定 width/height）
        - 平台原生句柄: Windows HICON 等

        Args:
            window_handle: 窗口句柄
            icon: 图标来源（路径字符串 / BGRA 字节数据 / 平台句柄）
            width: 图标宽度（仅 bytes 类型需要）
            height: 图标高度（仅 bytes 类型需要）

        Returns:
            设置成功返回 True，失败返回 False
        """
        pass
    
    # === 窗口位置和大小查询 ===
    @abstractmethod
    def get_window_position(self, window_handle: Any) -> tuple:
        """
        获取窗口位置
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            (x, y) 元组，表示窗口左上角坐标
        """
        pass
    
    @abstractmethod
    def get_window_size(self, window_handle: Any) -> tuple:
        """
        获取窗口大小
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            (width, height) 元组，表示窗口宽度和高度
        """
        pass
    
    # === 窗口边界批量设置 ===
    @abstractmethod
    def set_window_bounds(self, window_handle: Any, x: int, y: int,
                         width: int, height: int):
        """
        同时设置窗口位置和大小
        
        Args:
            window_handle: 窗口句柄
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
        """
        pass
    
    # === 鼠标捕获控制 ===
    @abstractmethod
    def capture_mouse(self, window_handle: Any):
        """
        捕获鼠标输入
        
        当组件需要跟踪鼠标拖拽等操作时，即使鼠标移出组件范围也能接收事件。
        
        Args:
            window_handle: 窗口句柄
        """
        pass
    
    @abstractmethod
    def release_mouse_capture(self):
        """
        释放鼠标捕获
        
        恢复正常的鼠标事件分发。
        """
        pass
    
    @abstractmethod
    def set_cursor(self, window_handle: Any, cursor_type: 'CursorType'):
        """
        设置鼠标光标形状
        
        Args:
            window_handle: 窗口句柄
            cursor_type: 光标类型（CursorType 枚举）
        """
        pass
    
    @abstractmethod
    def get_cursor_position(self) -> tuple:
        """
        获取鼠标光标的全局屏幕坐标
        
        Returns:
            (x, y) 元组，表示光标在屏幕上的坐标
        """
        pass
    
    @abstractmethod
    def is_mouse_button_pressed(self, button: str = 'left') -> bool:
        """
        检查鼠标按键是否处于按下状态（全局检测，不限于本窗口）
        
        Args:
            button: 按键名称，支持 'left', 'right', 'middle'
            
        Returns:
            True 表示按键当前按下中
        """
        pass
    
    # === 显示器信息查询 ===
    @abstractmethod
    def get_refresh_rate(self, window_handle: Any = None) -> int:
        """
        获取屏幕刷新率
        
        Args:
            window_handle: 窗口句柄（可选），用于获取该窗口所在显示器的刷新率
                          如果为 None，则返回主显示器的刷新率
        
        Returns:
            刷新率（Hz），例如 60、120、144 等。失败时返回默认值 60
        
        Example:
            >>> wm = PlatformWindowManager()
            >>> refresh_rate = wm.get_refresh_rate()  # 获取主显示器刷新率
            >>> print(f"刷新率: {refresh_rate} Hz")
            
            >>> hwnd = wm.create_window("Test", 800, 600)
            >>> refresh_rate = wm.get_refresh_rate(hwnd)  # 获取窗口所在显示器刷新率
        """
        pass
    
    # === 缩放管理 ===
    @abstractmethod
    def set_scale_factor(self, window_handle: Any, scale: float):
        """
        设置自定义缩放因子
        
        Args:
            window_handle: 窗口句柄
            scale: 缩放比例，1.0 为原始大小，>1.0 放大，<1.0 缩小
            
        Note:
            - 此方法由 Window 调用，用于通知平台层缩放比例变化
            - 平台层应使用此缩放比例进行 物理像素→逻辑像素 的转换
        """
        pass
    
    @abstractmethod
    def get_scale_factor(self, window_handle: Any) -> float:
        """
        获取自定义缩放因子
        
        Args:
            window_handle: 窗口句柄
            
        Returns:
            缩放比例，默认 1.0
        """
        pass

    # === 文件对话框 ===

    @abstractmethod
    def open_file_dialog(self, title: str = "打开文件",
                         filters: list = None,
                         initial_dir: str = "",
                         multi_select: bool = False):
        """
        打开文件选择对话框

        Args:
            title: 对话框标题
            filters: 文件过滤器列表，如 [("文本文件", "*.txt"), ("所有文件", "*.*")]
            initial_dir: 初始目录
            multi_select: 是否允许多选，默认 False

        Returns:
            单选时返回文件路径 str，多选时返回路径列表 List[str]，取消返回 None
        """
        pass

    @abstractmethod
    def save_file_dialog(self, title: str = "保存文件",
                         filters: list = None,
                         initial_dir: str = "",
                         default_extension: str = "",
                         default_filename: str = "") -> Optional[str]:
        """
        打开保存文件对话框

        Args:
            title: 对话框标题
            filters: 文件过滤器列表
            initial_dir: 初始目录
            default_extension: 默认扩展名（不含点），如 "txt"
            default_filename: 默认文件名

        Returns:
            保存路径，取消返回 None
        """
        pass

    # === 标题栏控制 ===
    @abstractmethod
    def set_title_bar_visible(self, window_handle: Any, visible: bool):
        """
        设置窗口标题栏是否可见

        Args:
            window_handle: 窗口句柄
            visible: True 显示标题栏，False 隐藏标题栏
        """
        pass

    @abstractmethod
    def is_title_bar_visible(self, window_handle: Any) -> bool:
        """
        检查窗口标题栏是否可见

        Args:
            window_handle: 窗口句柄

        Returns:
            如果标题栏可见返回 True，否则返回 False
        """
        pass

    @abstractmethod
    def open_folder_dialog(self, title: str = "选择文件夹",
                           initial_dir: str = "") -> Optional[str]:
        """
        打开文件夹选择对话框

        Args:
            title: 对话框标题
            initial_dir: 初始目录

        Returns:
            选中文件夹的完整路径，取消返回 None
        """
        pass
