"""
键盘快捷键绑定系统 — Flutter 风格 Shortcuts + Actions 模式

Shortcut  — 描述一个按键组合（如 Ctrl+S）
Shortcuts — 组件，拦截 KEY_DOWN 事件，匹配快捷键后查找对应 Action
Actions   — 组件，提供 action 名称到回调的映射，支持沿组件树向上查找

用法：
    Shortcuts(
        shortcuts={
            Shortcut(ctrl=True, key="S"): "save",
            Shortcut(ctrl=True, key="O"): "open",
        },
        child=Actions(
            actions={
                "save": lambda: print("保存"),
                "open": lambda: print("打开"),
            },
            child=MyPage(),
        ),
    )
"""

from typing import Dict, Optional, Callable, Union
from ..platform.events import EventType, KeyEventType
from .core import Component, BoxConstraints


class Shortcut:
    """
    快捷键定义

    支持两种构造方式：
        Shortcut(ctrl=True, key="S")           # 结构化
        Shortcut(key="ctrl+s")                 # 字符串形式

    修饰键：ctrl, shift, alt
    按键名：字母 'A'-'Z'，数字 '0'-'9'，功能键 'F1'-'F12'，
            'Enter', 'Escape', 'Tab', 'Space', 'Backspace', 'Delete',
            'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight',
            'Home', 'End', 'PageUp', 'PageDown'
    """

    def __init__(self, ctrl: bool = False, shift: bool = False,
                 alt: bool = False, key: str = ""):
        """初始化快捷键定义。

        Args:
            ctrl: 是否按住 Ctrl 键
            shift: 是否按住 Shift 键
            alt: 是否按住 Alt 键
            key: 按键名。若未提供修饰键参数，则自动解析字符串形式（如 "ctrl+s"）
        """
        if key and key != "" and not ctrl and not shift and not alt:
            parsed = self._parse_key_string(key)
            if parsed:
                self.ctrl = parsed[0]
                self.shift = parsed[1]
                self.alt = parsed[2]
                self.key = parsed[3]
                return

        self.ctrl = ctrl
        self.shift = shift
        self.alt = alt
        self.key = key.upper() if len(key) == 1 and key.isalpha() else key

    @staticmethod
    def _parse_key_string(key_str: str):
        parts = key_str.lower().split("+")
        ctrl = "ctrl" in parts
        shift = "shift" in parts
        alt = "alt" in parts
        key_parts = [p for p in parts if p not in ("ctrl", "shift", "alt")]
        if not key_parts:
            return None
        key = key_parts[-1]
        if len(key) == 1 and key.isalpha():
            key = key.upper()
        elif key in ("enter", "escape", "tab", "space", "backspace", "delete",
                      "home", "end", "pageup", "pagedown", "insert"):
            key = key.capitalize()
        elif key.startswith("arrow"):
            mapping = {"arrowup": "ArrowUp", "arrowdown": "ArrowDown",
                       "arrowleft": "ArrowLeft", "arrowright": "ArrowRight"}
            key = mapping.get(key, key)
        elif key.startswith("f") and len(key) <= 3:
            key = key.upper()
        return (ctrl, shift, alt, key)

    def matches(self, key_event) -> bool:
        if not hasattr(key_event, 'key') or not key_event.key:
            return False
        kd = key_event.key
        event_ctrl = getattr(kd, 'ctrl', False)
        event_shift = getattr(kd, 'shift', False)
        event_alt = getattr(kd, 'alt', False)
        event_key = getattr(kd, 'key_name', '')
        return (self.ctrl == event_ctrl and
                self.shift == event_shift and
                self.alt == event_alt and
                self.key.upper() == event_key.upper())

    def __hash__(self):
        return hash((self.ctrl, self.shift, self.alt, self.key))

    def __eq__(self, other):
        if not isinstance(other, Shortcut):
            return False
        return (self.ctrl == other.ctrl and self.shift == other.shift and
                self.alt == other.alt and self.key == other.key)

    def __repr__(self):
        parts = []
        if self.ctrl:
            parts.append("Ctrl")
        if self.shift:
            parts.append("Shift")
        if self.alt:
            parts.append("Alt")
        parts.append(self.key)
        return "+".join(parts)


class Shortcuts(Component):
    """
    快捷键绑定组件

    拦截 KEY_DOWN 事件，匹配注册的快捷键，找到对应 action 后
    沿组件树向上查找 Actions 组件并执行回调。

    """

    @property
    def shortcuts(self):
        return self._shortcuts

    @shortcuts.setter
    def shortcuts(self, value):
        self._shortcuts = value or {}

    def __init__(self, shortcuts: Dict[Shortcut, str] = None,
                 child: Component = None, key=None):
        """初始化快捷键绑定组件。

        Args:
            shortcuts: 快捷键到 action 名称的映射字典
            child: 子组件
            key: 组件标识键
        """
        super().__init__(key=key)
        self.shortcuts = shortcuts
        self._child = child
        if self._child:
            self._child.parent = self
            self._children.append(self._child)
        self.on(EventType.KEY_DOWN, self._handle_key_down)

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        if self._child:
            child_w, child_h = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self._intrinsic_size = (child_w, child_h)
            self.width, self.height = child_w, child_h
            return (child_w, child_h)
        self._intrinsic_size = (0, 0)
        self.width, self.height = 0, 0
        return (0, 0)

    def render(self, ctx):
        if self._child and self._child.visible:
            self._child.render(ctx)

    def _handle_key_down(self, event):
        if not hasattr(event, 'key') or not event.key:
            return
        for shortcut, action_name in self._shortcuts.items():
            if shortcut.matches(event):
                actions = self._find_actions()
                if actions and action_name in actions:
                    try:
                        actions[action_name]()
                    except Exception as e:
                        print(f"Error in action '{action_name}': {e}")
                    event.stop_propagation()
                return

    def _find_actions(self) -> Optional[Dict[str, Callable]]:
        current = self.parent
        while current:
            if isinstance(current, Actions):
                return current._actions
            current = current.parent
        return None


class Actions(Component):
    """
    Action 映射组件

    提供 action 名称到回调函数的映射。Shortcuts 组件沿组件树向上
    查找最近的 Actions 组件来执行对应的回调。

    """

    @property
    def actions(self):
        return self._actions

    @actions.setter
    def actions(self, value):
        self._actions = value or {}

    def __init__(self, actions: Dict[str, Callable] = None,
                 child: Component = None, key=None):
        """初始化 Action 映射组件。

        Args:
            actions: action 名称到回调函数的映射字典
            child: 子组件
            key: 组件标识键
        """
        super().__init__(key=key)
        self.actions = actions
        self._child = child
        if self._child:
            self._child.parent = self
            self._children.append(self._child)

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        if self._child:
            child_w, child_h = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self._intrinsic_size = (child_w, child_h)
            self.width, self.height = child_w, child_h
            return (child_w, child_h)
        self._intrinsic_size = (0, 0)
        self.width, self.height = 0, 0
        return (0, 0)

    def render(self, ctx):
        if self._child and self._child.visible:
            self._child.render(ctx)