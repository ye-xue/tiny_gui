"""
Modal 模态遮罩组件（组合式架构）
提供全屏半透明遮罩层，阻止用户与底层内容交互
作为 Dialog、Drawer 等覆盖层组件的基础
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...core import Rect, Color
from ...platform.events import Event, EventType
from ...theme import DesignTokens
from ...theme.tokens import ColorTokens


class Modal(Component):
    """
    模态遮罩组件

    组合式架构：
    Modal
    └── _child (用户传入的内容组件，居中放置)
    （遮罩层由 Modal 自绘，因需要全屏覆盖 + 动态透明度）

    全屏半透明遮罩层，阻止用户与底层内容交互。
    作为 Dialog、Drawer 等覆盖层组件的基础。

    特性：
    - 全屏覆盖，半透明黑色背景
    - 阻止事件穿透到下层组件
    - 支持点击遮罩关闭（可配置）
    - 支持自定义遮罩颜色和透明度
    - 支持 on_click_mask 回调，由调用方控制关闭行为
    - 注册到 Z_INDEX_MODAL 层级

    用法：
        modal = Modal(child=MyContent())
        modal.show()
        modal.hide()

    """

    def __init__(
        self,
        child: Component = None,
        close_on_click: bool = False,
        mask_color: str = ColorTokens.BLACK,
        mask_opacity: float = None,
        on_close: Callable = None,
        on_open: Callable = None,
        on_click_mask: Callable = None,
        **kwargs
    ):
        """
        Args:
            child: 子组件
            close_on_click: 点击遮罩是否关闭
            mask_color: 遮罩颜色
            mask_opacity: 遮罩透明度，None 使用默认值 0.5
            on_close: 关闭回调
            on_open: 打开回调
            on_click_mask: 点击遮罩回调，优先级高于 close_on_click
        """
        super().__init__(**kwargs)

        self._visible = False
        self._close_on_click = close_on_click
        self._mask_opacity = mask_opacity if mask_opacity is not None else 0.5
        self._child = child
        self.mask_color = mask_color
        self._on_close = on_close
        self._on_open = on_open
        self._on_click_mask = on_click_mask

        if child:
            self.add_child(child)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def on_mount(self):
        """挂载时注册到 Window 的 ZIndexManager。"""
        super().on_mount()
        if (root := self.get_root_window()) is not None:
            root.zindex_manager.register_component(self, layer_name='modal')

    def on_unmount(self):
        """卸载时从 Window 的 ZIndexManager 注销。"""
        if (root := self.get_root_window()) is not None:
            root.zindex_manager.unregister_component(self)
        super().on_unmount()

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool):
        self._visible = value
        self.request_layout()

    @property
    def close_on_click(self) -> bool:
        return self._close_on_click

    @close_on_click.setter
    def close_on_click(self, value: bool):
        self._close_on_click = value

    @property
    def mask_opacity(self) -> float:
        return self._mask_opacity

    @mask_opacity.setter
    def mask_opacity(self, value: float):
        self._mask_opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    @property
    def mask_color(self) -> str:
        return self._mask_color

    @mask_color.setter
    def mask_color(self, value: str):
        self._mask_color = value
        self.request_repaint()

    def show(self):
        self._visible = True
        if self._on_open:
            self._on_open()
        self.request_layout()

    def hide(self):
        self._visible = False
        if self._on_close:
            self._on_close()
        self.request_layout()

    def close(self):
        self.hide()

    def is_open(self) -> bool:
        return self._visible

    def toggle(self):
        if self._visible:
            self.hide()
        else:
            self.show()

    def _handle_mouse_down(self, event):
        if not self._close_on_click:
            event.stop_propagation()
            return

        if not hasattr(event, 'mouse') or not event.mouse:
            return

        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if self._child and self._child.contains_point(
            local_x - self._child.offset_x,
            local_y - self._child.offset_y
        ):
            event.stop_propagation()
            return

        if self._on_click_mask:
            self._on_click_mask()
        else:
            self.hide()
        event.stop_propagation()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._visible:
            self.width = 0
            self.height = 0
            return (0, 0)

        self.width = constraints.max_width
        self.height = constraints.max_height

        if self._child and self._child in self._children:
            child_constraints = BoxConstraints(
                min_width=0,
                max_width=constraints.max_width,
                min_height=0,
                max_height=constraints.max_height
            )
            child_w, child_h = self._child.layout(child_constraints)
            child_x = (self.width - child_w) / 2
            child_y = (self.height - child_h) / 2
            self._child.set_bounds_internal(child_x, child_y, child_w, child_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._visible:
            return

        mask_rgb = Color.from_hex(self._mask_color).to_rgb()
        mask_alpha = int(self._mask_opacity * 255)
        mask_rect = Rect(0, 0, self.width, self.height)
        mask_color = Color(mask_rgb[0], mask_rgb[1], mask_rgb[2], mask_alpha)
        context.draw_rectangle(mask_rect, fill_color=mask_color)

        if self._child and self._child in self._children and self._child.visible:
            self._child.render(context)

    def find_component_at(self, x: float, y: float):
        if not self._visible:
            return None

        if self._child and self._child in self._children:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._visible:
            return False
        return True
