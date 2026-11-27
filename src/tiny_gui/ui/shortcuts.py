"""
键盘/鼠标快捷键绑定系统 — Flutter 风格 Shortcuts + Actions 模式

Shortcut  — 描述一个按键组合（如 Ctrl+S）或鼠标操作（如 Ctrl+左键点击）
Shortcuts — 组件，拦截 KEY_DOWN / MOUSE_CLICK / MOUSE_DOUBLE_CLICK 事件，
            匹配快捷键后查找对应 Action
Actions   — 组件，提供 action 名称到回调的映射，支持沿组件树向上查找

用法：
    Shortcuts(
        shortcuts={
            Shortcut(ctrl=True, key="S"): "save",
            Shortcut(ctrl=True, key="O"): "open",
            Shortcut(mouse="middle"): "paste",
            Shortcut(ctrl=True, mouse="left"): "open_link",
            Shortcut(mouse="double_left"): "rename",
        },
        child=Actions(
            actions={
                "save": lambda: print("保存"),
                "open": lambda: print("打开"),
                "paste": lambda: print("粘贴"),
                "open_link": lambda: print("打开链接"),
                "rename": lambda: print("重命名"),
            },
            child=MyPage(),
        ),
    )
"""

from typing import Callable, Dict, Optional

from ..core.events import EventType, KeyInputEvent, MouseInputEvent
from ..core.logger import logger
from ._single_child import SingleChildPropertyMixin
from .command import CommandSet
from .core import BoxConstraints, Component

# 支持的鼠标按钮
_MOUSE_BUTTONS = {"left", "right", "middle", "back", "forward"}
# 双击按钮（自动映射到 MOUSE_DOUBLE_CLICK 事件）
_DOUBLE_CLICK_BUTTONS = {"double_left", "double_right", "double_middle"}
# 滚轮方向（自动映射到 MOUSE_WHEEL 事件）
_WHEEL_DIRECTIONS = {"wheel_up", "wheel_down"}


class Shortcut:
    """
    快捷键定义

    支持两种构造方式：
        Shortcut(ctrl=True, key="S")           # 结构化
        Shortcut(key="ctrl+s")                 # 字符串形式

    键盘快捷键：
        修饰键：ctrl, shift, alt
        按键名：字母 'A'-'Z'，数字 '0'-'9'，功能键 'F1'-'F12'，
                'Enter', 'Escape', 'Tab', 'Space', 'Backspace', 'Delete',
                'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight',
                'Home', 'End', 'PageUp', 'PageDown'

    鼠标快捷键：
        Shortcut(mouse="middle")               # 中键点击
        Shortcut(ctrl=True, mouse="left")      # Ctrl + 左键点击
        Shortcut(mouse="double_left")           # 左键双击
        Shortcut(mouse="double_right")          # 右键双击
        Shortcut(mouse="wheel_up")              # 滚轮向上
        Shortcut(ctrl=True, mouse="wheel_down") # Ctrl + 滚轮向下

        字符串形式：
        Shortcut(key="middle")                 # 中键点击
        Shortcut(key="ctrl+left")              # Ctrl + 左键点击
        Shortcut(key="double_left")            # 左键双击
        Shortcut(key="wheel_up")               # 滚轮向上
        Shortcut(key="ctrl+wheel_down")        # Ctrl + 滚轮向下
    """

    def __init__(self, ctrl: bool = False, shift: bool = False, alt: bool = False, key: str = "", mouse: str = ""):
        """初始化快捷键定义。

        Args:
            ctrl: 是否按住 Ctrl 键
            shift: 是否按住 Shift 键
            alt: 是否按住 Alt 键
            key: 按键名。若未提供修饰键参数，则自动解析字符串形式（如 "ctrl+s"）
            mouse: 鼠标按钮名。如 "left", "right", "middle", "back", "forward",
                   "double_left", "double_right", "double_middle",
                   "wheel_up", "wheel_down"
        """
        self.mouse = mouse.lower() if mouse else ""

        # 如果指定了 mouse 参数，则为鼠标快捷键
        if self.mouse:
            self.ctrl = ctrl
            self.shift = shift
            self.alt = alt
            self.key = ""
            return

        # 键盘快捷键
        if key and key != "" and not ctrl and not shift and not alt:
            parsed = self._parse_key_string(key)
            if parsed:
                self.ctrl = parsed[0]
                self.shift = parsed[1]
                self.alt = parsed[2]
                parsed_key = parsed[3]
                # 字符串形式解析出鼠标按钮时，存入 mouse 而非 key
                if (
                    parsed_key in _MOUSE_BUTTONS
                    or parsed_key in _DOUBLE_CLICK_BUTTONS
                    or parsed_key in _WHEEL_DIRECTIONS
                ):
                    self.mouse = parsed_key
                    self.key = ""
                else:
                    self.key = parsed_key
                    self.mouse = ""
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

        # 检查是否为鼠标按钮
        if key in _MOUSE_BUTTONS or key in _DOUBLE_CLICK_BUTTONS or key in _WHEEL_DIRECTIONS:
            return (ctrl, shift, alt, key)

        if len(key) == 1 and key.isalpha():
            key = key.upper()
        elif key in (
            "enter",
            "escape",
            "tab",
            "space",
            "backspace",
            "delete",
            "home",
            "end",
            "pageup",
            "pagedown",
            "insert",
        ):
            key = key.capitalize()
        elif key.startswith("arrow"):
            mapping = {
                "arrowup": "ArrowUp",
                "arrowdown": "ArrowDown",
                "arrowleft": "ArrowLeft",
                "arrowright": "ArrowRight",
            }
            key = mapping.get(key, key)
        elif key.startswith("f") and len(key) <= 3:
            key = key.upper()
        return (ctrl, shift, alt, key)

    @property
    def is_mouse_shortcut(self) -> bool:
        """是否为鼠标快捷键"""
        return bool(self.mouse)

    @property
    def is_double_click(self) -> bool:
        """是否为双击快捷键"""
        return self.mouse in _DOUBLE_CLICK_BUTTONS

    @property
    def is_wheel(self) -> bool:
        """是否为滚轮快捷键"""
        return self.mouse in _WHEEL_DIRECTIONS

    @property
    def mouse_button(self) -> str:
        """获取实际鼠标按钮名（去除 double_ 前缀）"""
        if self.mouse.startswith("double_"):
            return self.mouse[7:]  # 去掉 "double_"
        return self.mouse

    def matches(self, event) -> bool:
        """匹配事件

        自动区分键盘事件和鼠标事件：
        - 键盘快捷键匹配 KeyInputEvent
        - 鼠标快捷键匹配 MouseInputEvent
        """
        if self.is_mouse_shortcut:
            return self._matches_mouse(event)
        else:
            return self._matches_key(event)

    def _matches_key(self, event) -> bool:
        """匹配键盘事件"""
        if not isinstance(event, KeyInputEvent):
            return False
        if not hasattr(event, "key") or not event.key:
            return False
        kd = event.key
        event_ctrl = kd.ctrl
        event_shift = kd.shift
        event_alt = kd.alt
        event_key = kd.key_name
        return (
            self.ctrl == event_ctrl
            and self.shift == event_shift
            and self.alt == event_alt
            and self.key.upper() == event_key.upper()
        )

    def _matches_mouse(self, event) -> bool:
        """匹配鼠标事件"""
        if not isinstance(event, MouseInputEvent):
            return False
        if not hasattr(event, "mouse") or not event.mouse:
            return False
        md = event.mouse

        # 滚轮快捷键匹配 MOUSE_WHEEL 事件
        if self.is_wheel:
            if event.type != EventType.MOUSE_WHEEL:
                return False
            if self.mouse == "wheel_up" and md.wheel_delta <= 0:
                return False
            if self.mouse == "wheel_down" and md.wheel_delta >= 0:
                return False
            return self.ctrl == md.ctrl and self.shift == md.shift

        # 双击快捷键只匹配 MOUSE_DOUBLE_CLICK 事件
        if self.is_double_click:
            if event.type != EventType.MOUSE_DOUBLE_CLICK:
                return False
            return self.mouse_button == md.button and self.ctrl == md.ctrl and self.shift == md.shift

        # 单击快捷键匹配 MOUSE_CLICK 事件
        if event.type != EventType.MOUSE_CLICK:
            return False
        return self.mouse == md.button and self.ctrl == md.ctrl and self.shift == md.shift

    def __hash__(self):
        return hash((self.ctrl, self.shift, self.alt, self.key, self.mouse))

    def __eq__(self, other):
        if not isinstance(other, Shortcut):
            return False
        return (
            self.ctrl == other.ctrl
            and self.shift == other.shift
            and self.alt == other.alt
            and self.key == other.key
            and self.mouse == other.mouse
        )

    def __repr__(self):
        parts = []
        if self.ctrl:
            parts.append("Ctrl")
        if self.shift:
            parts.append("Shift")
        if self.alt:
            parts.append("Alt")
        if self.is_mouse_shortcut:
            parts.append(self.mouse)
        else:
            parts.append(self.key)
        return "+".join(parts)


class Shortcuts(SingleChildPropertyMixin, Component):
    """
    快捷键绑定组件

    拦截 KEY_DOWN / MOUSE_CLICK / MOUSE_DOUBLE_CLICK 事件，
    匹配注册的快捷键，找到对应 action 后
    沿组件树向上查找 Actions 组件并执行回调。

    支持键盘快捷键和鼠标快捷键：
    - 键盘：Shortcut(ctrl=True, key="S") 或 Shortcut(key="ctrl+s")
    - 鼠标：Shortcut(mouse="middle") 或 Shortcut(key="ctrl+left")
    - 双击：Shortcut(mouse="double_left") 或 Shortcut(key="double_left")
    """

    @property
    def shortcuts(self):
        return self._shortcuts

    @shortcuts.setter
    def shortcuts(self, value):
        if value is None:
            self._shortcuts = {}
            return
        if not isinstance(value, dict):
            raise ValueError(
                f"Shortcuts.shortcuts 必须是 {{Shortcut: action_name}} 字典，收到 {type(value).__name__}"
            )
        normalized = {}
        for shortcut, action_name in value.items():
            if not isinstance(shortcut, Shortcut):
                raise ValueError(f"Shortcuts.shortcuts 的键必须是 Shortcut，收到 {type(shortcut).__name__}")
            if not isinstance(action_name, str) or not action_name:
                raise ValueError(f"Shortcuts.shortcuts[{shortcut!r}] 的 action 名必须是非空字符串")
            normalized[shortcut] = action_name
        self._shortcuts = normalized

    def __init__(self, shortcuts: Optional[Dict[Shortcut, str]] = None, child: Optional[Component] = None, key=None):
        """初始化快捷键绑定组件。

        Args:
            shortcuts: 快捷键到 action 名称的映射字典
            child: 子组件
            key: 组件标识键
        """
        super().__init__(key=key)
        self.shortcuts = shortcuts
        # 走 child property（add_child）而不是直接改 _children：保证挂载传播、
        # parent 校验与运行期替换语义一致
        self._child = None
        self.child = child
        self.on(EventType.KEY_DOWN, self._handle_event)
        self.on(EventType.MOUSE_CLICK, self._handle_event)
        self.on(EventType.MOUSE_DOUBLE_CLICK, self._handle_event)
        # 滚轮事件在捕获阶段处理，以便在 ListView 等滚动组件消费事件前拦截
        # （如 Ctrl+滚轮缩放 vs 普通滚轮滚动）
        self.on(EventType.MOUSE_WHEEL, self._handle_event, capture=True)

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        if self._child:
            child_w, child_h = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width, self.height = constraints.constrain(child_w, child_h)
            return (self.width, self.height)
        self.width, self.height = constraints.constrain(0, 0)
        return (self.width, self.height)

    def render(self, ctx):
        if self._child:
            self._child.paint(ctx)

    def _handle_event(self, event):
        """统一处理键盘和鼠标事件"""
        if self.disabled:
            # disabled 只禁交互：禁用后不再执行快捷键回调
            return
        for shortcut, action_name in self._shortcuts.items():
            if shortcut.matches(event):
                actions = self._find_actions(event)
                if actions and action_name in actions:
                    try:
                        actions[action_name]()
                    except Exception as e:
                        logger.error("Action %r 执行异常: %s", action_name, e, exc_info=True)
                    event.stop_propagation()
                return

    def _find_actions(self, event=None) -> Optional[Dict[str, Callable]]:
        # 1) 事件路径（target → 根）：覆盖 Shortcuts 包裹 Actions 的声明式用法
        node = getattr(event, "target", None) if event is not None else None
        while node is not None:
            if isinstance(node, Actions):
                return node._actions
            node = node.logical_parent
        # 2) 自身祖先链（手动调用 / 事件无 target 的场景）
        node = self.logical_parent
        while node is not None:
            if isinstance(node, Actions):
                return node._actions
            node = node.logical_parent
        return None


class Actions(SingleChildPropertyMixin, Component):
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
        if value is None:
            self._actions = {}
            return
        if not isinstance(value, dict):
            raise ValueError(
                f"Actions.actions 必须是 {{action_name: callback}} 字典，收到 {type(value).__name__}"
            )
        normalized = {}
        for name, callback in value.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Actions.actions 的键必须是非空字符串 action 名")
            if not callable(callback):
                raise ValueError(f"Actions.actions[{name!r}] 必须是可调用对象，收到 {type(callback).__name__}")
            normalized[name] = callback
        self._actions = normalized

    def __init__(self, actions: Optional[Dict[str, Callable]] = None, child: Optional[Component] = None, key=None):
        """初始化 Action 映射组件。

        Args:
            actions: action 名称到回调函数的映射字典
            child: 子组件
            key: 组件标识键
        """
        super().__init__(key=key)
        self.actions = actions
        # 同 Shortcuts：走 child property（add_child）保证树语义
        self._child = None
        self.child = child

    @classmethod
    def from_commands(cls, commands: CommandSet) -> "Actions":
        """由命令集构建 action 映射（禁用命令执行时静默跳过）。"""
        return cls(actions={command.key: command.run for command in commands})

    def get_preferred_size(self):
        if self._child:
            return self._child.get_preferred_size()
        return (0, 0)

    def layout(self, constraints: BoxConstraints):
        if self._child:
            child_w, child_h = self._child.layout(constraints)
            self._child.set_bounds_internal(0, 0, child_w, child_h)
            self.width, self.height = constraints.constrain(child_w, child_h)
            return (self.width, self.height)
        self.width, self.height = constraints.constrain(0, 0)
        return (self.width, self.height)

    def render(self, ctx):
        if self._child:
            self._child.paint(ctx)
