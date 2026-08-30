"""
Drawer 抽屉面板组件
从屏幕边缘滑出的面板
"""

from typing import Callable, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve, Tween
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import DrawerDirection
from ._overlay_base import _OverlayComponentBase


class Drawer(_OverlayComponentBase):
    """
    抽屉面板组件

    特性：
    - 支持四个方向滑出
    - 支持遮罩层
    - 支持标题
    - 点击遮罩关闭
    - 滑入/滑出过渡动画（无动画环境时直接跳变）

    面板尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=300, child=Drawer(direction=DrawerDirection.RIGHT, child=...))

    用法：
        Drawer(
            title="设置",
            child=Text(text="内容"),
            direction=DrawerDirection.RIGHT,
            on_close=lambda: print("closed")
        )

    """

    # Drawer 作为普通子组件渲染（不注册到 OverlayStack）
    _overlay_layer_name = None


    @property
    def visible(self) -> bool:
        """动画滑出期间仍视为可见（保证动画帧渲染与事件拦截）。"""
        if self._visible:
            return True
        return self._anim_ctrl.is_animation_active()

    @visible.setter
    def visible(self, value: bool):
        if self._visible == value:
            return
        self._visible = value
        self.request_layout()

    def show(self):
        """显示抽屉（滑入动画；无动画环境时直接显示）。"""
        if self._visible:
            return
        self._visible = True
        self.request_layout()
        self._on_show()
        self._start_anim(forward=True)

    def hide(self):
        """隐藏抽屉（滑出动画；无动画环境时直接隐藏）。"""
        if not self._visible:
            return
        self._visible = False
        self.request_layout()
        self._on_hide()
        self._start_anim(forward=False)

    def _start_anim(self, forward: bool):
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            # 无动画环境（测试/未挂载）：直接跳变到目标进度
            self._anim_ctrl._active = False
            self._anim_ctrl._completed = True
            self._anim_ctrl._elapsed = self._anim_ctrl._duration if forward else 0.0
            return
        if forward:
            self._anim_ctrl.reset()
            self._anim_ctrl.forward()
        else:
            self._anim_ctrl.reverse()
        am.register(self._anim_ctrl)

    def _on_anim_changed(self):
        # 帧循环已驱动持续重绘，无需 request_repaint
        pass

    def on_unmount(self):
        self._anim_ctrl.stop()
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(self._anim_ctrl)
        super().on_unmount()

    @property
    def _panel_width(self) -> float:
        if self._direction in (DrawerDirection.LEFT, DrawerDirection.RIGHT):
            return min(self.width, theme_manager.current_theme.drawer_width)
        return self.width

    @property
    def _panel_height(self) -> float:
        if self._direction in (DrawerDirection.TOP, DrawerDirection.BOTTOM):
            return min(self.height, theme_manager.current_theme.drawer_width)
        return self.height

    @property
    def direction(self) -> DrawerDirection:
        return self._direction

    @direction.setter
    def direction(self, value):
        self._direction = self.convert_enum(value, DrawerDirection)
        self.request_layout()

    @property
    def show_mask(self) -> bool:
        return self._show_mask

    @show_mask.setter
    def show_mask(self, value: bool):
        self._show_mask = value

    @property
    def close_on_mask(self) -> bool:
        return self._close_on_mask

    @close_on_mask.setter
    def close_on_mask(self, value: bool):
        self._close_on_mask = value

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
        child: Optional[Component] = None,
        direction: Union[DrawerDirection, str] = DrawerDirection.RIGHT,
        show_mask: bool = True,
        close_on_mask: bool = True,
        on_close: Optional[Callable] = None,
        on_open: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            title: 标题文字
            child: 子组件
            direction: 抽屉滑出方向，可选值 LEFT/RIGHT/TOP/BOTTOM
            show_mask: 是否显示遮罩层
            close_on_mask: 点击遮罩是否关闭
            on_close: 关闭回调
            on_open: 打开回调
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._child = child
        self._on_close = on_close
        self._on_open = on_open

        # 滑入/滑出动画（单 controller，进度 0→1）
        self._anim_ctrl = AnimationController(duration=0.3)
        self._anim_curved = CurvedAnimation(self._anim_ctrl, EaseOutCurve())
        self._anim_tween = Tween(0.0, 1.0).animate(self._anim_curved)
        # 初始置为已完成（进度 1），避免首帧误触发动画
        self._anim_ctrl._elapsed = self._anim_ctrl._duration
        self._anim_ctrl.add_listener(self._on_anim_changed)

        # property 参数走 setter
        # Drawer 默认不可见（覆盖基类 _visible = True）
        self.visible = False
        self.title = title
        self.direction = self.convert_enum(direction, DrawerDirection)
        self.show_mask = show_mask
        self.close_on_mask = close_on_mask

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _on_show(self):
        if self._on_open is not None:
            self._on_open()

    def _on_hide(self):
        if self._on_close is not None:
            self._on_close()

    def _handle_mouse_down(self, event):
        if not self.visible or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        if self._direction == DrawerDirection.RIGHT:
            drawer_x = self.width - self._panel_width
            if local_x < drawer_x and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.LEFT:
            if local_x > self._panel_width and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.BOTTOM:
            drawer_y = self.height - self._panel_height
            if local_y < drawer_y and self._close_on_mask:
                self.hide()
        elif self._direction == DrawerDirection.TOP:
            if local_y > self._panel_height and self._close_on_mask:
                self.hide()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else 800
        self.height = constraints.max_height if constraints.max_height != float("inf") else 600

        if self._child and self.visible:
            content_pad_h = 12
            title_area_h = 48

            if self._direction in (DrawerDirection.LEFT, DrawerDirection.RIGHT):
                panel_w = self._panel_width
                panel_h = self.height
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=panel_w - content_pad_h * 2,
                    min_height=0,
                    max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_x = 0 if self._direction == DrawerDirection.LEFT else self.width - panel_w
                self._child.set_bounds_internal(panel_x + content_pad_h, title_area_h, child_w, child_h)
            else:
                panel_w = self.width
                panel_h = self._panel_height
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=panel_w - content_pad_h * 2,
                    min_height=0,
                    max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_y = 0 if self._direction == DrawerDirection.TOP else self.height - panel_h
                self._child.set_bounds_internal(content_pad_h, panel_y + title_area_h, child_w, child_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return

        progress = self._anim_tween.value
        if progress <= 0:
            return

        # 动画偏移：面板从屏幕外滑入/滑出
        if self._direction == DrawerDirection.RIGHT:
            anim_dx = self._panel_width * (1 - progress)
            anim_dy = 0.0
        elif self._direction == DrawerDirection.LEFT:
            anim_dx = -self._panel_width * (1 - progress)
            anim_dy = 0.0
        elif self._direction == DrawerDirection.BOTTOM:
            anim_dx = 0.0
            anim_dy = self._panel_height * (1 - progress)
        else:
            anim_dx = 0.0
            anim_dy = -self._panel_height * (1 - progress)

        if self._show_mask:
            mask_rect = Rect(0, 0, self.width, self.height)
            # ✅ antd 语义：遮罩用 colorBgMask（自带 0.45 alpha）
            mask_color = theme_manager.current_theme.bg_mask
            context.draw_rectangle(mask_rect, fill_color=mask_color.with_alpha(int(mask_color.a * progress)))

        if self._direction == DrawerDirection.RIGHT:
            dx: float = self.width - self._panel_width
            dy: float = 0
            dw = self._panel_width
            dh = self.height
        elif self._direction == DrawerDirection.LEFT:
            dx = 0
            dy = 0
            dw = self._panel_width
            dh = self.height
        elif self._direction == DrawerDirection.BOTTOM:
            dx = 0
            dy = self.height - self._panel_height
            dw = self.width
            dh = self._panel_height
        else:
            dx = 0
            dy = 0
            dw = self.width
            dh = self._panel_height

        dx += anim_dx
        dy += anim_dy

        drawer_rect = Rect(dx, dy, dw, dh)
        context.draw_rectangle(
            drawer_rect,
            fill_color=theme_manager.current_theme.bg_elevated,
            border_color=None,
            radius=0,
        )

        if self._title:
            font = Font(size=theme_manager.current_theme.font_size_lg, weight=700)
            title_rect = Rect(dx + 16, dy + 14, dw - 32, theme_manager.current_theme.font_size_lg)
            context.draw_text(self._title, title_rect, font, theme_manager.current_theme.text)

            context.draw_line(dx, dy + 44, dx + dw, dy + 44, theme_manager.current_theme.border_secondary, 1)

        if self._child:
            if anim_dx != 0 or anim_dy != 0:
                context.save()
                context.translate(anim_dx, anim_dy)
            self._child.paint(context)
            if anim_dx != 0 or anim_dy != 0:
                context.restore()

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.visible:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
