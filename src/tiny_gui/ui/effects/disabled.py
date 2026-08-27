"""
Disabled 禁用包装组件

将子组件包裹在禁用状态中：
- 禁用时鼠标移入显示禁止光标
- 禁用时在子组件上方绘制灰色半透明遮罩
- 禁用时阻止子组件的鼠标事件
- 支持响应式数据控制启用/禁用状态

用法：
    # 静态禁用
    Disabled(disabled=True, child=Button(text="不可点击"))

    # 响应式禁用（传入 Signal getter，基类自动绑定）
    is_disabled, set_disabled = create_signal(True)
    Disabled(disabled=is_disabled, child=Button(text="按钮"))
"""

from typing import List, Optional

from ...core import Color, Rect
from ...core.events import EventType
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component


class Disabled(Component):
    """
    禁用包装组件

    将子组件包裹在禁用状态中，禁用时：
    1. 鼠标移入显示禁止光标（CursorType.NO）
    2. 在子组件上方绘制灰色半透明遮罩
    3. 阻止子组件接收鼠标事件

    支持响应式数据控制启用/禁用状态。
    disabled 是 property，传入 Signal getter 时基类自动绑定响应式。

    与直接设置组件 enabled 属性的区别：
    - Disabled 是独立的包装组件，可以包裹任何组件
    - 提供灰色半透明遮罩的视觉效果
    - disabled property 支持响应式自动绑定

    """

    def __init__(
        self,
        disabled: bool = True,
        child: Optional[Component] = None,
        children: Optional[List[Component]] = None,
        mask_color: Optional[Color] = None,
        mask_opacity: float = 0.05,
        key=None,
    ):
        """
        Args:
            disabled: 是否禁用（布尔值或 Signal/Computed getter）
            child: 单个子组件
            children: 多个子组件列表
            mask_color: 遮罩颜色（None 时使用主题 fill_quaternary，主题切换自动跟随）
            mask_opacity: 遮罩透明度（0.0 ~ 1.0）
            key: 组件标识键
        """
        # setter 依赖的前置字段：disabled/mask_color/mask_opacity setter 有 `if self._xxx == value` 判断，需前置初始化默认值
        self._disabled = True
        self._mask_color = None
        self._mask_opacity = 0.05

        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._hovered = False
        self.padding = 0
        self.spacing = 0

        if child:
            self._children.append(child)
        if children:
            self._children.extend(children)

        # property 参数走 setter，触发响应式绑定和子组件状态更新
        # Color 实例直接持有，渲染层无需再做 Color.from_hex 转换
        self.mask_color = mask_color
        # mask_opacity setter 有 max/min 钳制，必须走 setter
        self.mask_opacity = mask_opacity
        self.disabled = disabled

        # ✅ 在捕获阶段拦截鼠标事件：禁用时阻止事件传播到子组件，并统一管理光标
        # 这样子组件无需任何特殊处理，也不会因 MOUSE_LEAVE 重置光标导致抖动
        self.on(
            [
                EventType.MOUSE_ENTER,
                EventType.MOUSE_LEAVE,
                EventType.MOUSE_MOVE,
                EventType.MOUSE_DOWN,
                EventType.MOUSE_UP,
                EventType.MOUSE_CLICK,
                EventType.MOUSE_DOUBLE_CLICK,
                EventType.MOUSE_TRIPLE_CLICK,
                EventType.MOUSE_WHEEL,
                EventType.CONTEXT_MENU,
            ],
            self._capture_mouse_event,
            capture=True,
        )

    @property
    def disabled(self) -> bool:
        return self._disabled

    @disabled.setter
    def disabled(self, value: bool):
        if self._disabled == value:
            return
        self._disabled = value
        self._update_children_enabled()
        self.request_repaint()

    @property
    def mask_color(self) -> Optional[Color]:
        return self._mask_color

    @mask_color.setter
    def mask_color(self, value: Optional[Color]):
        if self._mask_color == value:
            return
        self._mask_color = value
        self.request_repaint()

    _mask_color: Optional[Color]

    @property
    def effective_mask_color(self) -> Color:
        """最终生效的遮罩颜色（未指定时使用主题 fill_quaternary）。"""
        if self._mask_color is not None:
            return self._mask_color
        return theme_manager.current_theme.fill_quaternary

    @property
    def mask_opacity(self) -> float:
        return self._mask_opacity

    @mask_opacity.setter
    def mask_opacity(self, value: float):
        if self._mask_opacity == value:
            return
        self._mask_opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    def _update_children_enabled(self):
        enabled = not self._disabled
        for child in self._children:
            child.enabled = enabled
            self._propagate_enabled(child, enabled)

    def _propagate_enabled(self, component: Component, enabled: bool):
        for child in component._children:
            child.enabled = enabled
            self._propagate_enabled(child, enabled)

    def _capture_mouse_event(self, event):
        """捕获阶段拦截鼠标事件

        禁用时：
        1. 阻止事件继续传播到子组件（子组件不会收到任何鼠标事件）
        2. 根据事件类型统一管理光标，避免子组件 MOUSE_LEAVE 重置光标导致抖动
        """
        if not self._disabled:
            return

        # 阻止事件继续向下传播到子组件
        event.stop_propagation()

        # 统一管理光标
        if event.type in (EventType.MOUSE_ENTER, EventType.MOUSE_MOVE):
            self._hovered = True
            self.set_cursor(CursorType.NO)
        elif event.type == EventType.MOUSE_LEAVE:
            # 仅当鼠标真正离开 Disabled 范围时才重置光标
            # 鼠标在子组件间移动时也会触发子组件的 MOUSE_LEAVE，此时鼠标仍在 Disabled 内
            mouse = event.get_data() if hasattr(event, "get_data") else None
            if mouse and not self.hit_test(mouse.x, mouse.y):
                self._hovered = False
                self.set_cursor(CursorType.ARROW)

    def mount(self):
        for child in self._children:
            child.parent = self
            if hasattr(child, "mount"):
                child.mount()

        # mount 时确保子组件状态与当前 disabled 一致
        self._update_children_enabled()

    def unmount(self):
        for child in self._children:
            if hasattr(child, "unmount"):
                child.unmount()
        super().unmount()

    def layout(self, constraints):
        visible_children = [child for child in self._children if child.visible]

        if not visible_children:
            return constraints.constrain(0, 0)

        child_sizes = []
        total_children_height = 0.0
        max_child_width = 0.0

        for child in visible_children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=constraints.max_width - 2 * self.padding, min_height=0, max_height=float("inf")
            )
            child_width, child_height = child.layout(child_constraints)

            if child_width == float("inf"):
                child_width = (
                    int(constraints.max_width - 2 * self.padding) if constraints.max_width != float("inf") else 100
                )
            if child_height == float("inf"):
                child_height = 100

            child_sizes.append((child_width, child_height))
            total_children_height += child_height
            max_child_width = max(max_child_width, child_width)

        total_height = total_children_height + self.spacing * (len(visible_children) - 1) + 2 * self.padding

        current_y = float(self.padding)
        for i, child in enumerate(visible_children):
            child_width, child_height = child_sizes[i]
            child_x = float(self.padding)

            child.set_bounds_internal(child_x, current_y, child_width, child_height)
            current_y += child_height + self.spacing

        return constraints.constrain(max_child_width + 2 * self.padding, total_height)

    def render(self, context):
        # 渲染子组件
        for child in self._children:
            child.paint(context)

        # 禁用时绘制半透明遮罩（局部坐标，原点即组件左上角）
        if self._disabled and self.width > 0 and self.height > 0:
            overlay_rect = Rect(0, 0, self.width, self.height)
            # ✅ effective_mask_color 已是 Color 实例，用 with_alpha 生成带透明度的遮罩
            overlay_color = self.effective_mask_color.with_alpha(int(self.mask_opacity * 255))
            context.draw_rectangle(
                overlay_rect,
                fill_color=overlay_color,
                border_color=None,
                border_width=0,
                radius=0,
            )
