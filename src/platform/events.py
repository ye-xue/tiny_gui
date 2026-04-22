"""
事件系统抽象接口
定义平台无关的事件数据结构，各平台实现具体细节

注意：本模块仅提供事件数据结构和类型定义。
事件处理通过组件的 handle_event() 方法实现冒泡机制，
由 WindowsWindowManager 负责消息转换和事件分发。
"""

from abc import ABC, abstractmethod
from typing import Optional, Any
from enum import Enum, auto
from dataclasses import dataclass


class EventType(Enum):
    """事件类型枚举"""
    # 鼠标事件
    MOUSE_CLICK = auto()
    MOUSE_DOUBLE_CLICK = auto()
    MOUSE_DOWN = auto()
    MOUSE_UP = auto()
    MOUSE_MOVE = auto()
    MOUSE_ENTER = auto()
    MOUSE_LEAVE = auto()
    MOUSE_WHEEL = auto()
    
    # 键盘事件
    KEY_DOWN = auto()
    KEY_UP = auto()
    KEY_PRESS = auto()
    
    # 窗口事件
    WINDOW_CLOSE = auto()
    WINDOW_RESIZE = auto()
    WINDOW_MOVE = auto()
    WINDOW_FOCUS = auto()
    WINDOW_BLUR = auto()
    
    # 绘制事件
    PAINT = auto()
    
    # 自定义事件
    CUSTOM = auto()


@dataclass
class MouseEvent:
    """鼠标事件数据"""
    x: int
    y: int
    button: str = "left"  # left, right, middle
    click_count: int = 1
    wheel_delta: int = 0
    shift: bool = False  # Shift 键状态
    ctrl: bool = False   # Ctrl 键状态
    
    @property
    def is_left_button(self) -> bool:
        return self.button == "left"
    
    @property
    def is_right_button(self) -> bool:
        return self.button == "right"


@dataclass
class KeyEvent:
    """键盘事件数据"""
    key_code: int
    char: Optional[str] = None
    ctrl: bool = False
    shift: bool = False
    alt: bool = False
    
    @property
    def is_ctrl_pressed(self) -> bool:
        return self.ctrl
    
    @property
    def is_shift_pressed(self) -> bool:
        return self.shift


@dataclass
class WindowEvent:
    """窗口事件数据"""
    width: Optional[int] = None
    height: Optional[int] = None
    x: Optional[int] = None
    y: Optional[int] = None


class Event(ABC):
    """事件基类"""
    
    def __init__(self, event_type: EventType, source=None, target=None):
        self.type = event_type
        self.source = source  # 事件来源（窗口句柄）
        self.target = target  # 事件目标组件（最初触发事件的组件）
        self._current_target = None  # 当前正在处理事件的组件（冒泡过程中变化）
        self._handled = False
        self._stopped = False
    
    @abstractmethod
    def get_data(self) -> Any:
        """获取事件数据"""
        pass
    
    def stop_propagation(self):
        """停止事件传播（阻止冒泡）"""
        self._stopped = True
    
    def prevent_default(self):
        """阻止默认行为"""
        self._handled = True
    
    @property
    def current_target(self):
        """当前正在处理事件的组件"""
        return self._current_target
    
    @current_target.setter
    def current_target(self, component):
        self._current_target = component
    
    @property
    def is_handled(self) -> bool:
        return self._handled
    
    @property
    def is_stopped(self) -> bool:
        return self._stopped


class MouseEventType(Event):
    """鼠标事件"""
    
    def __init__(self, event_type: EventType, mouse_data: MouseEvent, source=None):
        super().__init__(event_type, source)
        self.mouse = mouse_data
    
    def get_data(self) -> MouseEvent:
        return self.mouse


class KeyEventType(Event):
    """键盘事件"""
    
    def __init__(self, event_type: EventType, key_data: KeyEvent, source=None):
        super().__init__(event_type, source)
        self.key = key_data
    
    def get_data(self) -> KeyEvent:
        return self.key


class WindowEventType(Event):
    """窗口事件"""
    
    def __init__(self, event_type: EventType, window_data: WindowEvent, source=None):
        super().__init__(event_type, source)
        self.window = window_data
    
    def get_data(self) -> WindowEvent:
        return self.window


class PaintEvent(Event):
    """绘制事件"""
    
    def __init__(self, source=None):
        super().__init__(EventType.PAINT, source)
    
    def get_data(self) -> None:
        return None


class CustomEvent(Event):
    """自定义事件"""
    
    def __init__(self, name: str, data: Any = None, source=None):
        super().__init__(EventType.CUSTOM, source)
        self.name = name
        self.custom_data = data
    
    def get_data(self) -> Any:
        return self.custom_data

