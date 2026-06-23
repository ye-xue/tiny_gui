"""Loading 类组件共享的事件拦截 mixin。

Spinner / SimpleLoading / DotLoading 都遵循相同的事件拦截约定：
- loading 状态激活且有 child 时，自身拦截所有事件（阻止穿透到被遮罩的 child）
- 否则按正常 hit-testing 流程委托给 child
- 鼠标光标在 loading 时显示为等待样式

提取此 mixin 以消除三个组件中逐字重复的 ``find_component_at`` / ``_handle_cursor``。
"""

from ...platform.cursor import CursorType
from ...platform.events import EventType


class _LoadingHitTestMixin:
    """Loading 类组件的事件拦截 mixin。

    要求宿主类提供以下实例属性：
    - ``_loading``: 是否处于加载状态
    - ``_child``: 包装的子组件（可能为 None）
    - ``_animation_active``: 指示器动画是否激活
    """

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None

        if self._loading and self._child:
            return self

        if self._child:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def _handle_cursor(self, event):
        if event.type == EventType.MOUSE_LEAVE:
            self.set_cursor(CursorType.ARROW)
        elif self._loading or (not self._child and self._animation_active):
            self.set_cursor(CursorType.WAIT)
