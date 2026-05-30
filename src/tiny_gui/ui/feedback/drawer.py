"""
Drawer 抽屉面板组件
从屏幕边缘滑出的面板
"""

from typing import Optional, Callable, Tuple, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import DrawerDirection


class Drawer(Component):
    """
    抽屉面板组件

    特性：
    - 支持四个方向滑出
    - 支持遮罩层
    - 支持标题
    - 支持自定义宽度/高度
    - 点击遮罩关闭

    用法：
        Drawer(
            title="设置",
            child=Text(text="内容"),
            direction=DrawerDirection.RIGHT,
            on_close=lambda: print("closed")
        )
    """

    @property
    def visible(self) -> bool:
        return self._drawer_visible

    @visible.setter
    def visible(self, value: bool):
        if hasattr(self, '_drawer_visible') and self._drawer_visible != value:
            self._drawer_visible = value
            if hasattr(self, '_root_window'):
                self.request_repaint()
        elif not hasattr(self, '_drawer_visible'):
            self._drawer_visible = value

    @property
    def drawer_visible(self) -> bool:
        return self._drawer_visible

    @drawer_visible.setter
    def drawer_visible(self, value: bool):
        if self._drawer_visible != value:
            self._drawer_visible = value
            self.request_repaint()

    @property
    def direction(self) -> DrawerDirection:
        return self._direction

    @direction.setter
    def direction(self, value):
        self._direction = self.convert_enum(value, DrawerDirection)
        self.request_layout()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self.request_repaint()

    def __init__(
        self,
        title: str = "",
        child: Component = None,
        direction: Union[DrawerDirection, str] = DrawerDirection.RIGHT,
        width: float = 300,
        height: float = 300,
        show_mask: bool = True,
        close_on_mask: bool = True,
        on_close: Callable = None,
        on_open: Callable = None,
        **kwargs
    ):
        self._drawer_visible = False
        self._child = child
        self._drawer_width = width
        self._drawer_height = height
        self._show_mask = show_mask
        self._close_on_mask = close_on_mask
        self._on_close = on_close
        self._on_open = on_open

        super().__init__(**kwargs)

        self.title = title
        self.direction = direction
        self.visible = False

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def show(self):
        self._drawer_visible = True
        if self._on_open:
            self._on_open()
        self.request_repaint()

    def hide(self):
        self._drawer_visible = False
        if self._on_close:
            self._on_close()
        self.request_repaint()

    def close(self):
        self.hide()

    def is_open(self) -> bool:
        return self._drawer_visible

    def _handle_mouse_down(self, event):
        if not self._drawer_visible or not hasattr(event, 'mouse') or not event.mouse:
            return
        abs_x, abs_y = self.get_absolute_position()
        local_x = event.mouse.x - abs_x
        local_y = event.mouse.y - abs_y

        if self._direction == DrawerDirection.RIGHT:
            drawer_x = self.width - self._drawer_width
            if local_x < drawer_x and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.LEFT:
            if local_x > self._drawer_width and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.BOTTOM:
            drawer_y = self.height - self._drawer_height
            if local_y < drawer_y and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.TOP:
            if local_y > self._drawer_height and self._close_on_mask:
                self.hide()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float('inf') else 800
        self.height = constraints.max_height if constraints.max_height != float('inf') else 600

        if self._child and self._drawer_visible:
            content_pad_h = 12
            title_area_h = 48

            if self._direction in (DrawerDirection.LEFT, DrawerDirection.RIGHT):
                panel_w = self._drawer_width
                panel_h = self.height
                child_constraints = BoxConstraints(
                    min_width=0, max_width=panel_w - content_pad_h * 2,
                    min_height=0, max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_x = 0 if self._direction == DrawerDirection.LEFT else self.width - panel_w
                self._child.set_bounds_internal(
                    panel_x + content_pad_h, title_area_h, child_w, child_h
                )
            else:
                panel_w = self.width
                panel_h = self._drawer_height
                child_constraints = BoxConstraints(
                    min_width=0, max_width=panel_w - content_pad_h * 2,
                    min_height=0, max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_y = 0 if self._direction == DrawerDirection.TOP else self.height - panel_h
                self._child.set_bounds_internal(
                    content_pad_h, panel_y + title_area_h, child_w, child_h
                )

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._drawer_visible:
            return

        if self._show_mask:
            mask_rect = Rect(self.x, self.y, self.width, self.height)
            context.draw_rectangle(mask_rect, fill_color=Color.from_rgba(0, 0, 0, 80))

        if self._direction == DrawerDirection.RIGHT:
            dx = self.x + self.width - self._drawer_width
            dy = self.y
            dw = self._drawer_width
            dh = self.height
        elif self._direction == DrawerDirection.LEFT:
            dx = self.x
            dy = self.y
            dw = self._drawer_width
            dh = self.height
        elif self._direction == DrawerDirection.BOTTOM:
            dx = self.x
            dy = self.y + self.height - self._drawer_height
            dw = self.width
            dh = self._drawer_height
        else:
            dx = self.x
            dy = self.y
            dw = self.width
            dh = self._drawer_height

        bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white)
        drawer_rect = Rect(dx, dy, dw, dh)
        context.draw_rectangle(
            drawer_rect,
            fill_color=Color.from_tuple(bg_rgb),
            border_color=None,
            radius=0,
        )

        if self._title:
            font = Font(size=DesignTokens.typography.FONT_SIZE_MD, weight=700)
            text_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.text_primary)
            title_rect = Rect(dx + 16, dy + 14, dw - 32, DesignTokens.typography.FONT_SIZE_MD)
            context.draw_text(self._title, title_rect, font, Color.from_tuple(text_rgb))

            divider_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.border_lighter)
            context.draw_line(dx, dy + 44, dx + dw, dy + 44, Color.from_tuple(divider_rgb), 1)

        if self._child and self._child.visible:
            orig_x, orig_y = self._child.x, self._child.y
            self._child._absolute_x = self._absolute_x + orig_x
            self._child._absolute_y = self._absolute_y + orig_y
            self._child._absolute_dirty = False
            self._child.x = self._child._absolute_x
            self._child.y = self._child._absolute_y
            self._child.render(context)
            self._child.x, self._child.y = orig_x, orig_y

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._drawer_visible:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
