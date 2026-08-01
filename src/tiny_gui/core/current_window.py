"""
单窗口架构：当前窗口全局引用

单窗口架构下，核心层代码（如 ``run_in_background`` 需要获取默认 event_loop）
需要访问当前 Window 实例。为保持 "core < theme < platform < ui" 的依赖方向，
注册表放在核心层，由 ``Window.__init__`` 通过 ``set_current_window()`` 注册自身。

```python
from ..core.current_window import set_current_window, get_current_window
```

注意：``Window`` 是 UI 层类型，此处仅做类型注解（TYPE_CHECKING 守卫），
运行时不导入，避免核心层反向依赖 UI 层。
"""

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from ..ui.window import Window

_current_window: "Optional[Window]" = None


def set_current_window(window: "Optional[Window]") -> None:
    """注册当前窗口实例（由 ``Window.__init__`` 调用，测试结束后置 None）。"""
    global _current_window
    _current_window = window


def get_current_window() -> "Optional[Window]":
    """获取当前窗口实例（单窗口架构下 O(1)）。"""
    return _current_window


__all__ = ["set_current_window", "get_current_window"]
