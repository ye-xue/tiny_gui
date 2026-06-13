"""
事件系统抽象接口
定义平台无关的事件数据结构，各平台实现具体细节

注意：本模块仅提供事件数据结构和类型定义。
事件处理通过组件的 handle_event() 方法实现冒泡机制，
由 WindowsWindowManager 负责消息转换和事件分发。
"""

from abc import ABC, abstractmethod
from typing import Optional, Any, Literal, final
from enum import Enum, auto


class EventType(Enum):
    """事件类型枚举"""
    # 鼠标事件
    MOUSE_DOWN = auto()
    MOUSE_UP = auto()
    MOUSE_CLICK = auto()
    MOUSE_DOUBLE_CLICK = auto()
    MOUSE_TRIPLE_CLICK = auto()
    MOUSE_MOVE = auto()
    MOUSE_ENTER = auto()
    MOUSE_LEAVE = auto()
    MOUSE_WHEEL = auto()
    CONTEXT_MENU = auto()
    
    # 键盘事件
    KEY_DOWN = auto()
    KEY_UP = auto()
    KEY_PRESS = auto()
    CHAR_INPUT = auto()
    IME_COMPOSITION_START = auto()
    IME_PREEDIT = auto()
    IME_COMPOSITION_END = auto()
    
    # 焦点事件
    FOCUS_IN = auto()
    FOCUS_OUT = auto()
    
    # 滚动事件
    SCROLL = auto()
    
    # 窗口事件
    WINDOW_CLOSE = auto()
    WINDOW_DESTROY = auto()
    WINDOW_RESIZE = auto()
    WINDOW_MOVE = auto()
    WINDOW_FOCUS = auto()
    WINDOW_BLUR = auto()
    WINDOW_MINIMIZE = auto()
    WINDOW_MAXIMIZE = auto()
    WINDOW_RESTORE = auto()
    
    # 绘制事件
    PAINT = auto()
    
    # 自定义事件
    CUSTOM = auto()


@final
class MouseEvent:
    """鼠标事件数据（不可变）
    
    注意：此类是冻结的（frozen），创建后不能修改任何字段。
    这确保了事件数据的完整性，防止在事件处理过程中意外修改坐标等核心数据。
    """
    __final__ = True

    __slots__ = ('x', 'y', 'button', 'click_count', 'wheel_delta',
                 'wheel_delta_horizontal', 'shift', 'ctrl')

    def __init__(self, x: int, y: int, button: Literal["left", "right", "middle"] = "left",
                 click_count: int = 1, wheel_delta: int = 0,
                 wheel_delta_horizontal: int = 0,
                 shift: bool = False, ctrl: bool = False):
        object.__setattr__(self, 'x', x)
        object.__setattr__(self, 'y', y)
        object.__setattr__(self, 'button', button)
        object.__setattr__(self, 'click_count', click_count)
        object.__setattr__(self, 'wheel_delta', wheel_delta)
        object.__setattr__(self, 'wheel_delta_horizontal', wheel_delta_horizontal)
        object.__setattr__(self, 'shift', shift)
        object.__setattr__(self, 'ctrl', ctrl)

    def __setattr__(self, name, value):
        raise AttributeError("MouseEvent is immutable")

    def __delattr__(self, name):
        raise AttributeError("MouseEvent is immutable")
    
    @property
    def is_left_button(self) -> bool:
        return self.button == "left"
    
    @property
    def is_right_button(self) -> bool:
        return self.button == "right"
    
    def copy_with(self, **kwargs):
        """创建一个新实例，带有指定的字段更新"""
        return MouseEvent(
            x=kwargs.get('x', self.x),
            y=kwargs.get('y', self.y),
            button=kwargs.get('button', self.button),
            click_count=kwargs.get('click_count', self.click_count),
            wheel_delta=kwargs.get('wheel_delta', self.wheel_delta),
            wheel_delta_horizontal=kwargs.get('wheel_delta_horizontal', self.wheel_delta_horizontal),
            shift=kwargs.get('shift', self.shift),
            ctrl=kwargs.get('ctrl', self.ctrl),
        )


@final
class KeyEvent:
    """键盘事件数据（不可变）
    
    注意：此类是冻结的（frozen），创建后不能修改任何字段。
    这确保了按键信息的完整性，防止在事件处理过程中被篡改。
    """
    __final__ = True

    __slots__ = ('key_code', 'char', 'ctrl', 'shift', 'alt')

    def __init__(self, key_code: int, char: Optional[str] = None,
                 ctrl: bool = False, shift: bool = False, alt: bool = False):
        object.__setattr__(self, 'key_code', key_code)
        object.__setattr__(self, 'char', char)
        object.__setattr__(self, 'ctrl', ctrl)
        object.__setattr__(self, 'shift', shift)
        object.__setattr__(self, 'alt', alt)

    def __setattr__(self, name, value):
        raise AttributeError("KeyEvent is immutable")

    def __delattr__(self, name):
        raise AttributeError("KeyEvent is immutable")
    
    @property
    def is_ctrl_pressed(self) -> bool:
        return self.ctrl
    
    @property
    def is_shift_pressed(self) -> bool:
        return self.shift
    
    @property
    def key_name(self) -> str:
        """获取按键名称（如 'A', 'Enter', 'Backspace' 等）"""
        # 常见虚拟键码映射
        key_names = {
            8: 'Backspace',
            9: 'Tab',
            13: 'Enter',
            16: 'Shift',
            17: 'Ctrl',
            18: 'Alt',
            20: 'CapsLock',
            27: 'Escape',
            32: 'Space',
            33: 'PageUp',
            34: 'PageDown',
            35: 'End',
            36: 'Home',
            37: 'ArrowLeft',
            38: 'ArrowUp',
            39: 'ArrowRight',
            40: 'ArrowDown',
            45: 'Insert',
            46: 'Delete',
            91: 'Meta',  # Windows键
            # 小键盘
            96: 'Numpad0',
            97: 'Numpad1',
            98: 'Numpad2',
            99: 'Numpad3',
            100: 'Numpad4',
            101: 'Numpad5',
            102: 'Numpad6',
            103: 'Numpad7',
            104: 'Numpad8',
            105: 'Numpad9',
            106: 'NumpadMultiply',  # *
            107: 'NumpadAdd',       # +
            109: 'NumpadSubtract',  # -
            110: 'NumpadDecimal',   # .
            111: 'NumpadDivide',    # /
            # OEM 符号键
            186: ';',     # VK_OEM_1
            187: '=',     # VK_OEM_PLUS
            188: ',',     # VK_OEM_COMMA
            189: '-',     # VK_OEM_MINUS
            190: '.',     # VK_OEM_PERIOD
            191: '/',     # VK_OEM_2
            192: '`',     # VK_OEM_3
            219: '[',     # VK_OEM_4
            220: '\\',    # VK_OEM_5
            221: ']',     # VK_OEM_6
            222: "'",     # VK_OEM_7
            112: 'F1',
            113: 'F2',
            114: 'F3',
            115: 'F4',
            116: 'F5',
            117: 'F6',
            118: 'F7',
            119: 'F8',
            120: 'F9',
            121: 'F10',
            122: 'F11',
            123: 'F12',
        }
        
        if self.key_code in key_names:
            return key_names[self.key_code]
        
        # 对于字母和数字键，直接返回对应字符
        if 65 <= self.key_code <= 90:  # A-Z
            return chr(self.key_code)
        elif 48 <= self.key_code <= 57:  # 0-9
            return chr(self.key_code)
        
        # 其他情况返回未知
        return f'Key_{self.key_code}'
    
    @property
    def character(self) -> Optional[str]:
        """获取实际输入的字符（考虑修饰键）"""
        if self.char:
            return self.char
        
        # 只有标准的可打印ASCII字符才返回character
        # 排除功能键、方向键等特殊键
        # 字母 A-Z (65-90), 数字 0-9 (48-57), 常见符号 (32-47, 58-64, 91-96, 123-126)
        # 但要排除方向键(37-40)、Insert(45)、Delete(46)等
        if (65 <= self.key_code <= 90 or  # A-Z
            48 <= self.key_code <= 57 or  # 0-9
            (32 <= self.key_code <= 47 and self.key_code not in [37, 38, 39, 40]) or  # 空格和符号，排除方向键
            58 <= self.key_code <= 64 or  # 符号
            91 <= self.key_code <= 96 or  # 符号
            123 <= self.key_code <= 126): # 符号
            char = chr(self.key_code)
            # 如果按下Shift，转换为大写（针对字母）
            if self.shift and 97 <= self.key_code <= 122:  # a-z
                return char.upper()
            return char
        
        return None


class WindowEvent:
    """窗口事件数据（不可变）
    
    注意：此类是冻结的（frozen），创建后不能修改任何字段。
    """

    __slots__ = ('width', 'height', 'x', 'y')

    def __init__(self, width: Optional[int] = None, height: Optional[int] = None,
                 x: Optional[int] = None, y: Optional[int] = None):
        object.__setattr__(self, 'width', width)
        object.__setattr__(self, 'height', height)
        object.__setattr__(self, 'x', x)
        object.__setattr__(self, 'y', y)

    def __setattr__(self, name, value):
        raise AttributeError("WindowEvent is immutable")

    def __delattr__(self, name):
        raise AttributeError("WindowEvent is immutable")


class FocusEvent:
    """焦点事件数据（不可变）

    当组件获得或失去焦点时携带的数据。
    """

    __slots__ = ('component', 'related_target')

    def __init__(self, component: Any = None, related_target: Any = None):
        object.__setattr__(self, 'component', component)
        object.__setattr__(self, 'related_target', related_target)

    def __setattr__(self, name, value):
        raise AttributeError("FocusEvent is immutable")

    def __delattr__(self, name):
        raise AttributeError("FocusEvent is immutable")


class ScrollEvent:
    """滚动事件数据（不可变）

    当可滚动组件的内容发生滚动时携带的数据。
    """

    __slots__ = ('scroll_offset', 'max_scroll', 'viewport_size', 'content_size', 'direction')

    def __init__(self, scroll_offset: float = 0.0, max_scroll: float = 0.0,
                 viewport_size: float = 0.0, content_size: float = 0.0,
                 direction: str = "vertical"):
        object.__setattr__(self, 'scroll_offset', scroll_offset)
        object.__setattr__(self, 'max_scroll', max_scroll)
        object.__setattr__(self, 'viewport_size', viewport_size)
        object.__setattr__(self, 'content_size', content_size)
        object.__setattr__(self, 'direction', direction)

    def __setattr__(self, name, value):
        raise AttributeError("ScrollEvent is immutable")

    def __delattr__(self, name):
        raise AttributeError("ScrollEvent is immutable")


class Event(ABC):
    """事件基类"""
    
    CAPTURING_PHASE = 1
    AT_TARGET = 2
    BUBBLING_PHASE = 3
    
    def __init__(self, event_type: EventType, source=None, target=None):
        self.type = event_type
        self.source = source
        self.target = target
        self._current_target = None
        self._event_phase = Event.AT_TARGET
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
        return self._current_target
    
    @current_target.setter
    def current_target(self, component):
        self._current_target = component
    
    @property
    def event_phase(self) -> int:
        return self._event_phase
    
    @event_phase.setter
    def event_phase(self, value: int):
        self._event_phase = value
    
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


class FocusEventType(Event):
    """焦点事件"""
    
    def __init__(self, event_type: EventType, focus_data: FocusEvent, source=None):
        super().__init__(event_type, source)
        self.focus = focus_data
    
    def get_data(self) -> FocusEvent:
        return self.focus


class ScrollEventType(Event):
    """滚动事件"""
    
    def __init__(self, event_type: EventType, scroll_data: ScrollEvent, source=None):
        super().__init__(event_type, source)
        self.scroll = scroll_data
    
    def get_data(self) -> ScrollEvent:
        return self.scroll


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


class ImePurpose(Enum):
    """IME 输入目的枚举，与 winit 的 ImePurpose 保持一致"""
    NORMAL = 'normal'
    PASSWORD = 'password'
    TERMINAL = 'terminal'

